from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.rewriter import QAYDQASMCompiler
from qayd_qasm.benchmark import evaluate_benchmark

DEEP_IDLE_QASM = """
OPENQASM 3.0;
include "stdgates.inc";
qubit[5] q;
h q[0];
h q[4];
cx q[0], q[1];
cx q[1], q[2];
cx q[2], q[3];
cx q[3], q[1];
cx q[1], q[2];
cx q[2], q[4];
"""

def main():
    profile = PRESET_PROFILES["rigetti_ankaa_sim"]
    report = QAYDQASMCompiler(profile=profile).compile(DEEP_IDLE_QASM)
    bench = evaluate_benchmark(report)
    print("=" * 72)
    print("QA(YD+SM) v0.5.0 — FILTER-FUNCTION DD & CGT SAFETY FACTOR BENCHMARK")
    print("=" * 72)
    print(f"Admission Gate Status    : {report.admission_status}")
    print(f"Collapse Index (Lambda)  : {report.collapse_index_lambda} | Structural Safety (Psi): {report.structural_safety_psi}")
    print(f"Verified Idle Windows    : {report.shielded_idle_windows} windows ({report.injected_dd_pulses} XY4 pulses)")
    print(f"Density-Matrix Fidelity  : {report.raw_fidelity_pct}% -> {report.shielded_fidelity_pct}% ({report.net_fidelity_gain_pct:+}%)")
    print(f"Statistical Shots Saved  : {bench.qpu_shots_saved_pct}%")
    print("=" * 72)

if __name__ == "__main__":
    main()