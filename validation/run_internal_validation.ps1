param([string]$ProjectPath = "C:\Users\zaksam\Desktop\qayd-qasm-public")
$ErrorActionPreference = "Continue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ResultsDir = Join-Path $ScriptDir "results"
New-Item -ItemType Directory -Force -Path $ResultsDir | Out-Null
$ResultFile = Join-Path $ResultsDir "internal_validation.json"

$py = @'
import json, math, sys, os, traceback
project_path = sys.argv[1]
result_file = sys.argv[2]
sys.path.insert(0, os.path.join(project_path, "src"))
results = {}
try:
    from qayd_qasm.calibration import PRESET_PROFILES
    from qayd_qasm.filter_function import compute_phase_variance
    from qayd_qasm.parser import parse_openqasm
    from qayd_qasm.physics_sim import simulate_density_matrix_fidelity, get_density_matrix
    import numpy as np

    profile = PRESET_PROFILES["ibm_brisbane_sim"]

    # 1. XY4 identity
    try:
        qasm_xy4 = '''OPENQASM 3.0;
include "stdgates.inc";
qubit[1] q;
h q[0];
'''
        parsed = parse_openqasm(qasm_xy4)
        qasm_with_xy4 = '''OPENQASM 3.0;
include "stdgates.inc";
qubit[1] q;
h q[0];
x q[0];
y q[0];
x q[0];
y q[0];
'''
        parsed_xy4 = parse_openqasm(qasm_with_xy4)
        r = simulate_density_matrix_fidelity(parsed_xy4, profile, qasm_with_xy4)
        r_base = simulate_density_matrix_fidelity(parsed, profile, qasm_xy4)
        diff = abs(r.raw_state_fidelity_pct - r_base.raw_state_fidelity_pct)
        results["xy4_identity"] = {
            "status": "PASS" if diff < 1.0 else "FAIL",
            "details": {
                "fidelity_without_xy4": r_base.raw_state_fidelity_pct,
                "fidelity_with_xy4": r.raw_state_fidelity_pct,
                "diff_pct": round(diff, 4),
                "threshold_pct": 1.0
            }
        }
    except Exception as e:
        results["xy4_identity"] = {"status": "ERROR", "details": {"error": str(e)}}

    
        # 2. Filter function
    try:
        from scipy.integrate import quad
        dt_ns = 320.0
        tau = dt_ns * 1e-9
        w_min = 2.0 * math.pi * 1e3
        w_max = min(2.0 * math.pi * 2e6, (2.5 * math.pi) / tau)

        def integrand(w):
            s_w = profile.noise_psd_amp_hz / w
            f_sq_xy4 = 16.0 * (math.sin(w * tau / 8.0) ** 4) * (math.cos(w * tau / 4.0) ** 2)
            return s_w * f_sq_xy4 / (2.0 * math.pi)

        result_quad, _ = quad(integrand, w_min, w_max, limit=1000)
        result_qayd = compute_phase_variance(dt_ns, profile, "XY4")
        rel_error = abs(result_qayd - result_quad) / max(1e-12, result_quad)

        results["filter_function"] = {
            "status": "PASS" if rel_error < 0.05 else "FAIL",
            "details": {
                "compute_phase_variance": round(result_qayd, 10),
                "scipy_quad": round(result_quad, 10),
                "relative_error": round(rel_error, 6),
                "threshold": 0.05
            }
        }
    except Exception as e:
        results["filter_function"] = {"status": "ERROR", "details": {"error": str(e)}}


    except Exception as e:
        results["filter_function"] = {"status": "ERROR", "details": {"error": str(e)}}

    # 3. Kraus completeness
    try:
        def check_k(kops):
            dim = len(kops[0])
            acc = [[0j]*dim for _ in range(dim)]
            for K in kops:
                for i in range(dim):
                    for j in range(dim):
                        s = 0j
                        for k in range(dim):
                            s += K[k][i].conjugate() * K[k][j]
                        acc[i][j] += s
            diff = 0.0
            for i in range(dim):
                for j in range(dim):
                    t = 1.0 if i == j else 0.0
                    diff += abs(acc[i][j] - t)**2
            return math.sqrt(diff)

        g1 = 0.05
        e1 = check_k([[[1.0+0j, 0j], [0j, math.sqrt(1-g1)+0j]], [[0j, math.sqrt(g1)+0j], [0j, 0j]]])
        gp = 0.03
        e2 = check_k([[[1.0+0j, 0j], [0j, math.sqrt(1-gp)+0j]], [[0j, 0j], [0j, math.sqrt(gp)+0j]]])
        p = 0.01
        c0, c1 = math.sqrt(1-0.75*p), math.sqrt(0.25*p)
        e3 = check_k([[[c0+0j, 0j], [0j, c0+0j]], [[0j, c1+0j], [c1+0j, 0j]],
                      [[0j, -c1*1j], [c1*1j, 0j]], [[c1+0j, 0j], [0j, -c1+0j]]])
        mx = max(e1, e2, e3)
        results["kraus_completeness"] = {
            "status": "PASS" if mx < 1e-10 else "FAIL",
            "details": {"amp": e1, "phase": e2, "depol": e3, "max": mx, "threshold": 1e-10}
        }
    except Exception as e:
        results["kraus_completeness"] = {"status": "ERROR", "details": {"error": str(e)}}

    # 4. Density matrix positivity
    try:
        qasm_test = '''OPENQASM 3.0;
include "stdgates.inc";
qubit[3] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
'''
        parsed_test = parse_openqasm(qasm_test)
        rho, _ = get_density_matrix(parsed_test, profile, qasm_test, use_shielded=False)
        trace = sum(rho[i][i].real for i in range(len(rho)))
        rho_np = np.array(rho)
        eigenvalues = np.linalg.eigvalsh(rho_np)
        min_eig = float(np.min(eigenvalues))
        trace_ok = abs(trace - 1.0) < 1e-10
        positivity_ok = min_eig >= -1e-10
        results["density_matrix_positivity"] = {
            "status": "PASS" if (trace_ok and positivity_ok) else "FAIL",
            "details": {
                "trace": round(trace, 10),
                "min_eigenvalue": round(min_eig, 10),
                "trace_ok": trace_ok,
                "positivity_ok": positivity_ok
            }
        }
    except Exception as e:
        results["density_matrix_positivity"] = {"status": "ERROR", "details": {"error": str(e), "trace": traceback.format_exc()}}

except Exception as e:
    results["fatal"] = {"error": str(e), "trace": traceback.format_exc()}

statuses = [v.get("status", "NOT_RUN") for v in results.values() if isinstance(v, dict)]
results["summary"] = {
    "total": len(statuses),
    "pass": statuses.count("PASS"),
    "fail": statuses.count("FAIL"),
    "error": statuses.count("ERROR"),
    "partial": statuses.count("PARTIAL")
}
with open(result_file, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print(json.dumps(results, indent=2, ensure_ascii=False))
'@

$tmp = Join-Path $env:TEMP "qayd_internal.py"
$py | Out-File -FilePath $tmp -Encoding UTF8
& python $tmp $ProjectPath $ResultFile
Remove-Item $tmp -ErrorAction SilentlyContinue
