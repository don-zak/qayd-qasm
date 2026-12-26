"""Tests for deep_inspection_v2 and derived weights."""
import pytest
from qayd_qasm.calibration import PRESET_PROFILES, QPUCalibrationProfile
from qayd_qasm.parser import parse_openqasm
from qayd_qasm.scheduler import schedule_and_shield
from qayd_qasm.physics_sim import deep_inspection_v2, compute_K_v2, compute_D, compute_Y, compute_B

profile_good = PRESET_PROFILES["ibm_brisbane_sim"]
profile_bad = QPUCalibrationProfile(
    backend_name="bad_device",
    t1_us=5.0, t2_us=2.0,
    single_qubit_error=0.05, two_qubit_error=0.1,
    gate_time_1q_ns=50.0, gate_time_2q_ns=500.0,
)

QASM_GHZ7 = """OPENQASM 3.0;
include "stdgates.inc";
qubit[7] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
cx q[2], q[3];
cx q[3], q[4];
cx q[4], q[5];
cx q[5], q[6];
"""

def test_deep_inspection_keys():
    parsed = parse_openqasm(QASM_GHZ7)
    emitted, windows, total = schedule_and_shield(parsed, profile_good)
    shielded = "\n".join(emitted)
    result = deep_inspection_v2(parsed, profile_good, shielded)
    assert "distance" in result
    assert "size" in result
    assert "K" in result
    assert "S_dyn" in result
    assert "phase" in result
    assert "transition" in result
    assert "components" in result

def test_deep_inspection_phase_good():
    parsed = parse_openqasm(QASM_GHZ7)
    emitted, windows, total = schedule_and_shield(parsed, profile_good)
    shielded = "\n".join(emitted)
    result = deep_inspection_v2(parsed, profile_good, shielded)
    assert result["phase"] in ("STABILITY", "FLOURISHING")
    assert result["transition"] is False

def test_deep_inspection_phase_bad():
    parsed = parse_openqasm(QASM_GHZ7)
    emitted, windows, total = schedule_and_shield(parsed, profile_bad)
    shielded = "\n".join(emitted)
    result = deep_inspection_v2(parsed, profile_bad, shielded)
    assert result["phase"] in ("DISTORTION", "EXTINCTION")
    assert result["transition"] is True

def test_compute_K_v2():
    parsed = parse_openqasm(QASM_GHZ7)
    emitted, windows, total = schedule_and_shield(parsed, profile_good)
    shielded = "\n".join(emitted)
    result = compute_K_v2(parsed, profile_good, shielded)
    assert 0 <= result["K"] <= 1
    assert result["K"] > 0.5

def test_compute_D():
    parsed = parse_openqasm(QASM_GHZ7)
    emitted, windows, total = schedule_and_shield(parsed, profile_good)
    shielded = "\n".join(emitted)
    result = compute_D(parsed, profile_good, shielded)
    assert 0 <= result["D"] <= 1

def test_compute_Y():
    parsed = parse_openqasm(QASM_GHZ7)
    emitted, windows, total = schedule_and_shield(parsed, profile_good)
    shielded = "\n".join(emitted)
    result = compute_Y(parsed, profile_good, shielded)
    assert 0 <= result["Y"] <= 1

def test_compute_B():
    parsed = parse_openqasm(QASM_GHZ7)
    emitted, windows, total = schedule_and_shield(parsed, profile_good)
    shielded = "\n".join(emitted)
    result = compute_B(parsed, profile_good, shielded)
    assert result["B"] >= 0
    assert result["rho"] >= 0
    assert result["L"] >= 0
