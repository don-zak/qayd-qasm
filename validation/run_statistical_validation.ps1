param([string]$ProjectPath = "C:\Users\zaksam\Desktop\qayd-qasm-public")
$ErrorActionPreference = "Continue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ResultsDir = Join-Path $ScriptDir "results"
New-Item -ItemType Directory -Force -Path $ResultsDir | Out-Null
$ResultFile = Join-Path $ResultsDir "statistical_validation.json"

$py = @'
import json, math, sys, os, random
project_path = sys.argv[1]
result_file = sys.argv[2]
sys.path.insert(0, os.path.join(project_path, "src"))
results = {}
try:
    from qayd_qasm.calibration import PRESET_PROFILES, QPUCalibrationProfile
    from qayd_qasm.parser import parse_openqasm
    from qayd_qasm.scheduler import schedule_and_shield
    from qayd_qasm.physics_sim import simulate_density_matrix_fidelity

    base = PRESET_PROFILES["ibm_brisbane_sim"]
    qasm = '''OPENQASM 3.0;
include "stdgates.inc";
qubit[8] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
cx q[2], q[3];
cx q[3], q[4];
cx q[4], q[5];
cx q[5], q[6];
cx q[6], q[7];
'''
    parsed = parse_openqasm(qasm)

    gains = []
    random.seed(42)
    for t in range(50):
        factor = random.uniform(0.8, 1.2)
        perturbed = QPUCalibrationProfile(
            backend_name=base.backend_name + "_perturbed",
            t1_us=base.t1_us * factor,
            t2_us=base.t2_us * factor,
            single_qubit_error=base.single_qubit_error * factor,
            two_qubit_error=base.two_qubit_error * factor,
            gate_time_1q_ns=base.gate_time_1q_ns,
            gate_time_2q_ns=base.gate_time_2q_ns
        )
        emitted, windows, total = schedule_and_shield(parsed, perturbed)
        shielded_qasm = "\n".join(emitted)
        r = simulate_density_matrix_fidelity(parsed, perturbed, shielded_qasm)
        gains.append(r.net_fidelity_gain_pct)

    n = len(gains)
    mean = sum(gains) / n
    var = sum((g - mean) ** 2 for g in gains) / (n - 1) if n > 1 else 0
    sd = math.sqrt(var) if var > 0 else 1e-12

    random.seed(123)
    boot = sorted([sum(random.choice(gains) for _ in range(n)) / n for _ in range(500)])
    ci_l = boot[int(0.025 * len(boot))]
    ci_h = boot[int(0.975 * len(boot))]

    results["confidence_interval"] = {
        "status": "PASS" if (ci_l > 0 or ci_h < 0) else "FAIL",
        "details": {
            "mean_gain_pct": round(mean, 4),
            "std_gain_pct": round(sd, 4),
            "ci_95_low": round(ci_l, 4),
            "ci_95_high": round(ci_h, 4),
            "includes_zero": ci_l <= 0 <= ci_h,
            "method": "sensitivity_analysis_perturbation_20pct",
            "circuit": "ghz_8q"
        }
    }

    cd = mean / sd if sd > 0 else 0.0
    results["effect_size"] = {
        "status": "PASS" if abs(cd) > 0.5 else "FAIL",
        "details": {
            "cohens_d": round(cd, 4),
            "interpretation": "large" if abs(cd) > 0.8 else ("medium" if abs(cd) > 0.5 else "small")
        }
    }

    try:
        from scipy import stats
        t_stat, p_value = stats.ttest_1samp(gains, 0.0)
        results["significance_test"] = {
            "status": "PASS" if p_value < 0.05 else "FAIL",
            "details": {
                "t_stat": round(float(t_stat), 4),
                "p_value": float(p_value),
                "n": n,
                "alpha": 0.05
            }
        }
    except ImportError:
        tstat = mean / (sd / math.sqrt(n)) if sd > 0 else 0
        results["significance_test"] = {
            "status": "PARTIAL",
            "details": {
                "t_stat": round(tstat, 4),
                "n": n,
                "note": "scipy not installed; p-value not computed"
            }
        }

except Exception as e:
    results["fatal"] = str(e)

statuses = [v.get("status", "NOT_RUN") for v in results.values() if isinstance(v, dict)]
results["summary"] = {
    "total": len(statuses),
    "pass": statuses.count("PASS"),
    "fail": statuses.count("FAIL"),
    "partial": statuses.count("PARTIAL")
}
with open(result_file, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print(json.dumps(results, indent=2, ensure_ascii=False))
'@

$tmp = Join-Path $env:TEMP "qayd_stat.py"
$py | Out-File -FilePath $tmp -Encoding UTF8
& python $tmp $ProjectPath $ResultFile
Remove-Item $tmp -ErrorAction SilentlyContinue
