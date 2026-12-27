"""Applied Quantum Benchmark Suites for QA(YD+SM) v0.6.0."""
import json
from pathlib import Path
from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.rewriter import QAYDQASMCompiler
from qayd_qasm.noise_attribution import attribute_noise
from qayd_qasm.certificate import generate_admission_certificate

SUITES = {
    "chemistry_vqe_4q": 'OPENQASM 3.0;\ninclude "stdgates.inc";\nqubit[4] q;\nx q[0];\nx q[1];\nry(0.35) q[0];\nry(-0.22) q[2];\ncx q[0], q[1];\ncx q[1], q[2];\ncx q[2], q[3];\nrz(0.78) q[3];\ncx q[2], q[3];\ncx q[1], q[2];\ncx q[0], q[1];\n',
    "optimization_qaoa_6q": 'OPENQASM 3.0;\ninclude "stdgates.inc";\nqubit[6] q;\nh q[0];\nh q[1];\nh q[2];\nh q[3];\nh q[4];\nh q[5];\ncx q[0], q[1];\nrz(0.42) q[1];\ncx q[0], q[1];\ncx q[2], q[3];\nrz(0.42) q[3];\ncx q[2], q[3];\ncx q[4], q[5];\nrz(0.42) q[5];\ncx q[4], q[5];\ncx q[1], q[2];\nrz(0.31) q[2];\ncx q[1], q[2];\ncx q[3], q[4];\nrz(0.31) q[4];\ncx q[3], q[4];\n',
    "entanglement_ghz_10q": 'OPENQASM 3.0;\ninclude "stdgates.inc";\nqubit[10] q;\nh q[0];\ncx q[0], q[1];\ncx q[1], q[2];\ncx q[2], q[3];\ncx q[3], q[4];\ncx q[4], q[5];\ncx q[5], q[6];\ncx q[6], q[7];\ncx q[7], q[8];\ncx q[8], q[9];\n'
}

def run_all_suites(backend_name: str = "ibm_brisbane_sim", dd_scheme: str = "XY8") -> dict:
    profile = PRESET_PROFILES[backend_name]
    compiler = QAYDQASMCompiler(profile=profile, dd_scheme=dd_scheme)
    results = {}
    print(f"=== QA(YD+SM) v0.6.0 Applied Suites [{backend_name} | {dd_scheme}] ===")
    for name, qasm in SUITES.items():
        rep = compiler.compile(qasm)
        attr = attribute_noise(qasm, profile)
        cert = generate_admission_certificate(rep, profile, qasm)
        psi_val = getattr(rep, "structural_safety_psi", getattr(rep, "continuity_index_psi", getattr(rep, "psi_safety", 0.0)))
        results[name] = {
            "qubits": rep.detected_qubits,
            "idle_windows": rep.shielded_idle_windows,
            "raw_fidelity_pct": rep.raw_fidelity_pct,
            "shielded_fidelity_pct": rep.shielded_fidelity_pct,
            "net_gain_pct": rep.net_fidelity_gain_pct,
            "psi_safety": psi_val,
            "status": rep.admission_status,
            "dominant_noise": attr.dominant,
            "cert_hash": cert["certificate_hash"][:16] + "..."
        }
        print(f"- {name:22s} | Q={rep.detected_qubits:2d} | Win={rep.shielded_idle_windows:2d} | "
              f"Fid: {rep.raw_fidelity_pct:5.2f}% -> {rep.shielded_fidelity_pct:5.2f}% ({rep.net_fidelity_gain_pct:+6.2f}%) | "
              f"Psi={psi_val:.3f} | {rep.admission_status}")
    Path("applied_benchmark_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results

if __name__ == "__main__":
    run_all_suites()