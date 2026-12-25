import pytest
from qayd_qasm.parser import parse_openqasm
from qayd_qasm.scheduler import schedule_and_shield, is_dd_physically_beneficial
from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.filter_function import compute_phase_variance

def test_idle_window_detection():
    qasm = """OPENQASM 3.0;
include "stdgates.inc";
qubit[4] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
cx q[2], q[3];
"""
    parsed = parse_openqasm(qasm)
    profile = PRESET_PROFILES["ibm_brisbane_sim"]
    emitted, windows, total = schedule_and_shield(parsed, profile)
    assert len(windows) > 0, "Should detect at least one idle window"
    assert total > 0

def test_synthesize_xy4_sequence():
    from qayd_qasm.scheduler import synthesize_xy4_sequence
    seq = synthesize_xy4_sequence("q", 0, 1000.0, 35.0, 0.001)
    assert any("delay[" in line for line in seq)
    assert any("x q[0];" in line for line in seq)
    assert any("y q[0];" in line for line in seq)

def test_dd_beneficial_threshold():
    profile = PRESET_PROFILES["ibm_brisbane_sim"]
    beneficial_short, _ = is_dd_physically_beneficial(35.0, profile)
    beneficial_long, _ = is_dd_physically_beneficial(1000.0, profile)
    assert not beneficial_short, "Short window should not benefit from DD"
    assert beneficial_long, "Long window should benefit from DD"

def test_filter_function_xy4_vs_free():
    profile = PRESET_PROFILES["ibm_brisbane_sim"]
    sigma_xy4 = compute_phase_variance(500.0, profile, "XY4")
    sigma_free = compute_phase_variance(500.0, profile, "FREE")
    assert sigma_xy4 < sigma_free, "XY4 should reduce phase variance vs FREE"

def test_schedule_returns_shielded_qasm():
    qasm = """OPENQASM 3.0;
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
    parsed = parse_openqasm(qasm)
    profile = PRESET_PROFILES["ibm_brisbane_sim"]
    emitted, windows, total = schedule_and_shield(parsed, profile)
    shielded_qasm = "\n".join(emitted)
    assert "OPENQASM 3.0" in shielded_qasm
    assert "cx q[0], q[1]" in shielded_qasm
