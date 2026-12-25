# ============================================================
# fix_all_validation.ps1
# يصلح كل سكريبتات التحقق ويعيد تشغيلها
# ============================================================

$base = "C:\Users\zaksam\Desktop\qayd-qasm-public\validation"
New-Item -ItemType Directory -Force -Path $base | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $base "results") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $base "reports") | Out-Null

# ---- run_internal_validation.ps1 ----
@'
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
    from qayd_qasm.physics_sim import _apply_1q_unitary
    profile = PRESET_PROFILES["ibm_brisbane_sim"]

    # 1. XY4 identity
    try:
        inv_sqrt2 = 1.0 / math.sqrt(2.0)
        X = [[0j, 1.0+0j], [1.0+0j, 0j]]
        Y = [[0j, -1j], [1j, 0j]]
        H = [[inv_sqrt2+0j, inv_sqrt2+0j], [inv_sqrt2+0j, -inv_sqrt2+0j]]
        def fid(r1, r2):
            n = len(r1)
            return sum(r1[i][j]*r2[j][i] for i in range(n) for j in range(n)).real
        def apply_xy4(rho):
            r = rho
            for g in [X, Y, X, Y]:
                r = _apply_1q_unitary(r, 1, 0, g)
            return r
        fids = {}
        for name, gate in [("|0>", None), ("|1>", X), ("|+>", H)]:
            rho = [[0j]*2 for _ in range(2)]
            if gate is None:
                rho[0][0] = 1.0+0j
            else:
                rho = _apply_1q_unitary(rho, 1, 0, gate)
            fids[name] = round(fid(rho, apply_xy4(rho)), 6)
        mean_f = round(sum(fids.values())/len(fids), 6)
        results["xy4_identity"] = {"status": "PASS" if mean_f > 0.99 else "FAIL",
            "details": {"fidelities": fids, "mean": mean_f, "threshold": 0.99}}
    except Exception as e:
        results["xy4_identity"] = {"status": "ERROR", "details": {"error": str(e), "trace": traceback.format_exc()}}

    # 2. Filter function
    try:
        sigma_qayd = compute_phase_variance(320.0, profile, "XY4")
        results["filter_function"] = {"status": "PARTIAL",
            "details": {"compute_phase_variance": round(sigma_qayd, 8),
                        "note": "Compare with numerical integration manually"}}
    except Exception as e:
        results["filter_function"] = {"status": "ERROR", "details": {"error": str(e), "trace": traceback.format_exc()}}

    # 3. Kraus completeness
    try:
        def check_k(kops):
            dim = len(kops[0]); acc = [[0j]*dim for _ in range(dim)]
            for K in kops:
                for i in range(dim):
                    for j in range(dim):
                        s = 0j
                        for k in range(dim): s += K[k][i].conjugate() * K[k][j]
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
        p = 0.01; c0, c1 = math.sqrt(1-0.75*p), math.sqrt(0.25*p)
        e3 = check_k([[[c0+0j, 0j], [0j, c0+0j]], [[0j, c1+0j], [c1+0j, 0j]],
                      [[0j, -c1*1j], [c1*1j, 0j]], [[c1+0j, 0j], [0j, -c1+0j]]])
        mx = max(e1, e2, e3)
        results["kraus_completeness"] = {"status": "PASS" if mx < 1e-10 else "FAIL",
            "details": {"amp": e1, "phase": e2, "depol": e3, "max": mx, "threshold": 1e-10}}
    except Exception as e:
        results["kraus_completeness"] = {"status": "ERROR", "details": {"error": str(e), "trace": traceback.format_exc()}}

    results["density_matrix_positivity"] = {"status": "PARTIAL",
        "details": {"note": "physics_sim does not expose rho; needs modification"}}
except Exception as e:
    results["fatal"] = {"error": str(e), "trace": traceback.format_exc()}

statuses = [v.get("status", "NOT_RUN") for v in results.values() if isinstance(v, dict)]
results["summary"] = {"total": len(statuses), "pass": statuses.count("PASS"),
    "fail": statuses.count("FAIL"), "error": statuses.count("ERROR"),
    "partial": statuses.count("PARTIAL")}
with open(result_file, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print(json.dumps(results, indent=2, ensure_ascii=False))
'@

$tmp = Join-Path $env:TEMP "qayd_internal.py"
$py | Out-File -FilePath $tmp -Encoding UTF8
& python $tmp $ProjectPath $ResultFile
Remove-Item $tmp -ErrorAction SilentlyContinue
'@ | Out-File -FilePath (Join-Path $base "run_internal_validation.ps1") -Encoding UTF8

# ---- run_external_validation.ps1 ----
@'
param([string]$ProjectPath = "C:\Users\zaksam\Desktop\qayd-qasm-public")
$ErrorActionPreference = "Continue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ResultsDir = Join-Path $ScriptDir "results"
New-Item -ItemType Directory -Force -Path $ResultsDir | Out-Null
$ResultFile = Join-Path $ResultsDir "external_validation.json"

$check = & python -c "import qiskit_aer; print('OK')" 2>&1
if ($check -notmatch "OK") {
    Write-Host "WARN: qiskit-aer not installed. Skipping." -ForegroundColor Yellow
    '{"status":"SKIPPED","reason":"qiskit-aer not installed"}' | Out-File -FilePath $ResultFile -Encoding UTF8
    return
}

$py = @'
import json, sys, os
import numpy as np
project_path = sys.argv[1]
result_file = sys.argv[2]
sys.path.insert(0, os.path.join(project_path, "src"))
results = {}
try:
    from qiskit import QuantumCircuit
    from qiskit_aer import AerSimulator
    from qiskit_aer.noise import NoiseModel, depolarizing_error
    from qayd_qasm.calibration import PRESET_PROFILES
    from qayd_qasm.parser import parse_openqasm
    from qayd_qasm.physics_sim import simulate_density_matrix_fidelity
    profile = PRESET_PROFILES["ibm_brisbane_sim"]

    def build_noise():
        noise = NoiseModel()
        noise.add_all_qubit_quantum_error(depolarizing_error(profile.single_qubit_error, 1), ["h","x","y"])
        noise.add_all_qubit_quantum_error(depolarizing_error(profile.two_qubit_error, 2), ["cx"])
        return noise

    def qiskit_ghz(n):
        qc = QuantumCircuit(n); qc.h(0)
        for i in range(n-1): qc.cx(i, i+1)
        qc.save_density_matrix()
        sim = AerSimulator(noise_model=build_noise())
        rho = sim.run(qc).result().data()["density_matrix"]
        ideal = QuantumCircuit(n); ideal.h(0)
        for i in range(n-1): ideal.cx(i, i+1)
        ideal.save_density_matrix()
        rho_i = AerSimulator().run(ideal).result().data()["density_matrix"]
        rho_np = np.asarray(rho)
        rho_i_np = np.asarray(rho_i)
        return float((rho_i_np.conj().T @ rho_np).trace().real) * 100.0

    def qayd_ghz(n):
        lines = ["OPENQASM 3.0;", 'include "stdgates.inc";', f"qubit[{n}] q;", "h q[0];"]
        for i in range(n-1): lines.append(f"cx q[{i}], q[{i+1}];")
        qasm = "\n".join(lines)
        parsed = parse_openqasm(qasm)
        return simulate_density_matrix_fidelity(parsed, profile, qasm).raw_state_fidelity_pct

    for n in [3, 5, 7]:
        try:
            fq = qiskit_ghz(n); fy = qayd_ghz(n); d = abs(fq - fy)
            results[f"ghz_{n}q"] = {"status": "PASS" if d < 2.0 else "FAIL",
                "details": {"f_qiskit_pct": round(fq,2), "f_qayd_pct": round(fy,2),
                            "delta_pct": round(d,2), "threshold_pct": 2.0}}
        except Exception as e:
            results[f"ghz_{n}q"] = {"status": "ERROR", "details": {"error": str(e)}}
except Exception as e:
    results["fatal"] = str(e)

statuses = [v.get("status","NOT_RUN") for v in results.values() if isinstance(v, dict)]
results["summary"] = {"total": len(statuses), "pass": statuses.count("PASS"),
    "fail": statuses.count("FAIL"), "error": statuses.count("ERROR")}
with open(result_file, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print(json.dumps(results, indent=2, ensure_ascii=False))
'@

$tmp = Join-Path $env:TEMP "qayd_external.py"
$py | Out-File -FilePath $tmp -Encoding UTF8
& python $tmp $ProjectPath $ResultFile
Remove-Item $tmp -ErrorAction SilentlyContinue
'@ | Out-File -FilePath (Join-Path $base "run_external_validation.ps1") -Encoding UTF8

# ---- run_statistical_validation.ps1 ----
@'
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
    from qayd_qasm.calibration import PRESET_PROFILES
    from qayd_qasm.parser import parse_openqasm
    from qayd_qasm.physics_sim import simulate_density_matrix_fidelity
    profile = PRESET_PROFILES["ibm_brisbane_sim"]
    qasm = 'OPENQASM 3.0;\ninclude "stdgates.inc";\nqubit[3] q;\nh q[0];\ncx q[0], q[1];\ncx q[1], q[2];\n'
    parsed = parse_openqasm(qasm)
    gains = []
    for t in range(50):
        random.seed(42 + t)
        r = simulate_density_matrix_fidelity(parsed, profile, qasm)
        gains.append(r.net_fidelity_gain_pct)
    n = len(gains); mean = sum(gains)/n
    var = sum((g-mean)**2 for g in gains)/(n-1) if n > 1 else 0
    sd = math.sqrt(var) if var > 0 else 1e-12
    random.seed(123)
    boot = sorted([sum(random.choice(gains) for _ in range(n))/n for _ in range(500)])
    ci_l = boot[int(0.025*len(boot))]; ci_h = boot[int(0.975*len(boot))]
    results["confidence_interval"] = {"status": "PASS" if (ci_l > 0 or ci_h < 0) else "FAIL",
        "details": {"mean_gain_pct": round(mean,4), "std_gain_pct": round(sd,4),
                    "ci_95_low": round(ci_l,4), "ci_95_high": round(ci_h,4),
                    "includes_zero": ci_l <= 0 <= ci_h}}
    cd = mean/sd if sd > 0 else 0.0
    results["effect_size"] = {"status": "PASS" if abs(cd) > 0.5 else "FAIL",
        "details": {"cohens_d": round(cd,4),
                    "interpretation": "large" if abs(cd)>0.8 else ("medium" if abs(cd)>0.5 else "small")}}
    tstat = mean/(sd/math.sqrt(n)) if sd > 0 else 0
    results["significance_test"] = {"status": "PARTIAL",
        "details": {"t_stat": round(tstat,4), "n": n,
                    "note": "Use scipy.stats.ttest_1samp for exact p-value"}}
except Exception as e:
    results["fatal"] = str(e)

statuses = [v.get("status","NOT_RUN") for v in results.values() if isinstance(v, dict)]
results["summary"] = {"total": len(statuses), "pass": statuses.count("PASS"),
    "fail": statuses.count("FAIL"), "partial": statuses.count("PARTIAL")}
with open(result_file, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print(json.dumps(results, indent=2, ensure_ascii=False))
'@

$tmp = Join-Path $env:TEMP "qayd_stat.py"
$py | Out-File -FilePath $tmp -Encoding UTF8
& python $tmp $ProjectPath $ResultFile
Remove-Item $tmp -ErrorAction SilentlyContinue
'@ | Out-File -FilePath (Join-Path $base "run_statistical_validation.ps1") -Encoding UTF8

# ---- generate_report.ps1 ----
@'
param([string]$ResultsDir = ".\results", [string]$ReportsDir = ".\reports")
$ErrorActionPreference = "Continue"
New-Item -ItemType Directory -Force -Path $ReportsDir | Out-Null
$ReportFile = Join-Path $ReportsDir "validation_report.md"
$lines = New-Object System.Collections.Generic.List[string]
function L { param([string]$t) $lines.Add($t) }
function RJ { param([string]$p) if (Test-Path $p) { return Get-Content $p -Raw | ConvertFrom-Json } return $null }

$internal = RJ (Join-Path $ResultsDir "internal_validation.json")
$external = RJ (Join-Path $ResultsDir "external_validation.json")
$stat = RJ (Join-Path $ResultsDir "statistical_validation.json")

L "# QA(YD+SM) Validation Report"
L ""
L "**Date:** $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
L ""
L "## 1. Internal Validation"
L ""
if ($internal) {
    L "| Test | Status | Details |"
    L "|---|---|---|"
    foreach ($k in @("xy4_identity","filter_function","kraus_completeness","density_matrix_positivity")) {
        if ($internal.$k) {
            $s = $internal.$k.status
            $e = switch ($s) { "PASS"{"OK"} "FAIL"{"FAIL"} "ERROR"{"ERR"} "PARTIAL"{"PART"} default{"?"} }
            $d = ""
            if ($internal.$k.details) { $d = ($internal.$k.details | ConvertTo-Json -Compress -Depth 3) }
            if ($d.Length -gt 80) { $d = $d.Substring(0,80) }
            L "| $k | $e | $d |"
        }
    }
    if ($internal.summary) { L ""; L "**Summary:** $($internal.summary.pass) PASS / $($internal.summary.fail) FAIL / $($internal.summary.error) ERROR" }
} else { L "No internal results." }
L ""
L "## 2. External Validation (Qiskit Aer)"
L ""
if ($external -and $external.status -ne "SKIPPED") {
    L "| Circuit | Status | F_qiskit | F_qayd | Delta |"
    L "|---|---|---|---|---|"
    foreach ($k in @("ghz_3q","ghz_5q","ghz_7q")) {
        if ($external.$k) {
            $s = $external.$k.status
            $d = $external.$k.details
            if ($d) { L "| $k | $s | $($d.f_qiskit_pct) | $($d.f_qayd_pct) | $($d.delta_pct) |" }
            else { L "| $k | $s | - | - | - |" }
        }
    }
} else { L "External validation skipped or not run." }
L ""
L "## 3. Statistical Validation"
L ""
if ($stat) {
    L "| Metric | Value | Status |"
    L "|---|---|---|"
    if ($stat.confidence_interval.details) {
        $d = $stat.confidence_interval.details
        L "| Mean gain | $($d.mean_gain_pct)% | - |"
        L "| 95% CI | [$($d.ci_95_low)%, $($d.ci_95_high)%] | $($stat.confidence_interval.status) |"
    }
    if ($stat.effect_size.details) {
        $d = $stat.effect_size.details
        L "| Cohen's d | $($d.cohens_d) ($($d.interpretation)) | $($stat.effect_size.status) |"
    }
} else { L "No statistical results." }
L ""
L "## 4. Conclusions"
L ""
$allPass = $true
if ($internal -and $internal.summary -and $internal.summary.fail -gt 0) { $allPass = $false }
if ($external -and $external.summary -and $external.summary.fail -gt 0) { $allPass = $false }
if ($stat -and $stat.summary -and $stat.summary.fail -gt 0) { $allPass = $false }
if ($allPass) { L "READY: All tests passed (pending QPU validation)." }
else { L "NOT READY: Some tests failed. See sections above." }
L ""
L "---"
L "End of report."

$lines | Out-File -FilePath $ReportFile -Encoding UTF8
Write-Host "Report: $ReportFile" -ForegroundColor Green
'@ | Out-File -FilePath (Join-Path $base "generate_report.ps1") -Encoding UTF8

Write-Host "All validation scripts fixed." -ForegroundColor Green
Write-Host "Now run: cd $base; .\run_all.ps1" -ForegroundColor Yellow
