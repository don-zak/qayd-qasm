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
