from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.rewriter import QAYDQASMCompiler
from qayd_qasm.benchmark import evaluate_benchmark

DEEP_IDLE_QASM = """
OPENQASM 3.0;
include "stdgates.inc";
qubit[6] q;
h q[0];
h q[5];
cx q[0], q[1];
cx q[1], q[2];
cx q[2], q[3];
cx q[3], q[4];
cx q[4], q[5];
cx q[0], q[5];
"""

def main():
    profile = PRESET_PROFILES["rigetti_ankaa_sim"]
    report = QAYDQASMCompiler(profile=profile).compile(DEEP_IDLE_QASM)
    bench = evaluate_benchmark(report)

    print("=" * 70)
    print("QA(YD+SM) v0.4.0 — EXACT DENSITY MATRIX & FILTER-FUNCTION BENCHMARK")
    print("=" * 70)
    print(f"Target QPU Profile       : {profile.backend_name} (T1={profile.t1_us}us, T2={profile.t2_us}us)")
    print(f"Admission Gate Status    : {report.admission_status}")
    print(f"Verified Idle Windows    : {report.shielded_idle_windows} windows ({report.injected_dd_pulses} XY4 pulses)")
    print(f"Raw State Fidelity       : {report.raw_fidelity_pct}% (Exact Tr(rho_ideal * rho_raw))")
    print(f"Shielded State Fidelity  : {report.shielded_fidelity_pct}% ({report.net_fidelity_gain_pct:+}% physical gain)")
    print(f"Statistical Shots Saved  : {bench.qpu_shots_saved_pct}% (Variance Scaling: 1 - (F_raw/F_sh)^2)")
    print("=" * 70)

if __name__ == "__main__":
    main()