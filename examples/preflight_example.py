"""Pre-flight integration example for qayd-qasm.

This script demonstrates the recommended workflow:
1. Review the circuit with qayd-qasm
2. Generate SHA3-256 admission certificate
3. Only submit to QPU if APPROVED_FOR_QPU
"""
from qayd_qasm.rewriter import QAYDQASMCompiler
from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.certificate import generate_admission_certificate, save_certificate

QASM = """OPENQASM 3.0;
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
"""

def main():
    profile = PRESET_PROFILES["ibm_brisbane_sim"]
    compiler = QAYDQASMCompiler(
        profile=profile,
        calibration_source="builtin",
    )
    report = compiler.compile(QASM)

    print(f"Admission status: {report.admission_status}")
    print(f"DD gain: {report.net_fidelity_gain_pct}%")
    print(f"Qubits: {report.detected_qubits}")

    if report.admission_status == "APPROVED_FOR_QPU":
        cert = generate_admission_certificate(report, profile, QASM)
        save_certificate(cert, "admission.json")
        print(f"Certificate saved: admission.json")
        print(f"Certificate hash: {cert['certificate_hash']}")
        print("\n-> Safe to submit to QPU.")
    else:
        print("\n-> BLOCKED: do not submit to QPU.")

if __name__ == "__main__":
    main()
