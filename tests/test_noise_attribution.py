"""Tests for noise_attribution.py."""
import pytest
from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.noise_attribution import attribute_noise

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

def test_attribute_noise_good():
    profile = PRESET_PROFILES["ibm_brisbane_sim"]
    result = attribute_noise(QASM_GHZ7, profile)
    assert result.dominant in ("intrinsic_quantum", "hardware_control", "readout_spam")
    assert 0 <= result.confidence <= 1
    assert "K_free" in result.details
    assert "D_free" in result.details
