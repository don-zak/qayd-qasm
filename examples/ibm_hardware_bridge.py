"""IBM Quantum Hardware Bridge for QA(YD+SM) v0.6.0.

Pre-flight gates an OpenQASM 3.0 circuit locally before submitting
paired (Raw vs. Shielded) jobs to an IBM Quantum QPU via Qiskit Runtime.
"""
import argparse, json
from pathlib import Path
from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.rewriter import QAYDQASMCompiler
from qayd_qasm.certificate import generate_admission_certificate

SAMPLE_GHZ = 'OPENQASM 3.0;\ninclude "stdgates.inc";\nqubit[5] q;\nh q[0];\ncx q[0], q[1];\ncx q[1], q[2];\ncx q[2], q[3];\ncx q[3], q[4];\n'

def prepare_hardware_pair(qasm_text: str, backend_name: str = "ibm_brisbane_sim", dd_scheme: str = "XY8"):
    profile = PRESET_PROFILES.get(backend_name, PRESET_PROFILES["ibm_brisbane_sim"])
    compiler = QAYDQASMCompiler(profile=profile, dd_scheme=dd_scheme)
    report = compiler.compile(qasm_text)
    cert = generate_admission_certificate(report, profile, qasm_text)
    return report, cert

def main():
    parser = argparse.ArgumentParser(description="QA(YD+SM) IBM Quantum Hardware Bridge")
    parser.add_argument("--qasm", help="Path to OpenQASM 3.0 file (uses 5-qubit GHZ if omitted)")
    parser.add_argument("--dd-scheme", default="XY8", choices=["XY4", "XY8", "CPMG"])
    parser.add_argument("--execute-qpu", action="store_true", help="Submit paired jobs to real IBM Quantum backend")
    parser.add_argument("--qpu-name", default="ibm_brisbane", help="Target IBM Quantum backend name")
    args = parser.parse_args()

    qasm_text = Path(args.qasm).read_text(encoding="utf-8") if args.qasm else SAMPLE_GHZ
    report, cert = prepare_hardware_pair(qasm_text, dd_scheme=args.dd_scheme)

    print(f"[PRE-FLIGHT GATE] Status: {report.admission_status} | Fidelity: {report.raw_fidelity_pct}% -> {report.shielded_fidelity_pct}% ({report.net_fidelity_gain_pct:+g}%)")
    print(f"[AUDIT CERTIFICATE] SHA3-256: {cert['certificate_hash']}")

    if report.admission_status != "APPROVED_FOR_QPU":
        print("[BLOCKED] Circuit rejected by fail-closed structural gate. Zero QPU shots wasted.")
        return

    if not args.execute_qpu:
        print("[DRY-RUN] Ready for IBM Quantum Runtime. Pass --execute-qpu when IBM_QUANTUM_TOKEN is configured.")
        return

    try:
        from qiskit import qasm3
        from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler
    except ImportError:
        print("[ERROR] Install IBM runtime first: pip install qiskit qiskit-ibm-runtime")
        return

    service = QiskitRuntimeService()
    backend = service.backend(args.qpu_name)
    qc_raw = qasm3.loads(qasm_text)
    qc_raw.measure_all()
    qc_shielded = qasm3.loads(report.shielded_qasm)
    qc_shielded.measure_all()

    sampler = Sampler(mode=backend)
    job = sampler.run([qc_raw, qc_shielded], shots=4096)
    print(f"[SUBMITTED] IBM Quantum Job ID: {job.job_id()} on {args.qpu_name}")

if __name__ == "__main__":
    main()