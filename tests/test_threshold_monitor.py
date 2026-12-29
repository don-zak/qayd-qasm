from dataclasses import replace
from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.threshold_monitor import evaluate_quantum_thresholds
from qayd_qasm.parser import parse_openqasm
from qayd_qasm.scheduler import schedule_and_shield

DEPHASING_PROFILE = replace(
    PRESET_PROFILES["ibm_brisbane_sim"],
    backend_name="dephasing_stress_sim",
    t1_us=12.0,
    t2_us=3.0,
    single_qubit_error=0.0004,
    two_qubit_error=0.015,
    noise_psd_amp_hz=30000000.0,
)

def test_threshold_monitor_detects_purity_and_coherence_decay():
    qasm = """OPENQASM 3.0;
include "stdgates.inc";
qubit[2] q;
h q[0];
cx q[0], q[1];
delay[4500ns] q[0];"""
    rep = evaluate_quantum_thresholds(qasm, DEPHASING_PROFILE, purity_threshold=0.75)
    assert 0.0 < rep.state_purity_tr_rho2 < 1.0
    assert rep.linear_entropy > 0.0
    assert rep.breach_detected is True
    assert rep.breach_step == 3

def test_explicit_delay_shielded_by_scheduler():
    qasm = """OPENQASM 3.0;
include "stdgates.inc";
qubit[2] q;
h q[0];
delay[12000ns] q[0];
cx q[0], q[1];"""
    parsed = parse_openqasm(qasm)
    emitted, windows, _ = schedule_and_shield(parsed, DEPHASING_PROFILE, dd_scheme="XY8")
    assert len(windows) >= 1
    assert any("QA(YD+SM)-XY8" in line for line in emitted)





