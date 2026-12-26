"""Tests for noise_fingerprint."""
import pytest
from qayd_qasm.calibration import PRESET_PROFILES, QPUCalibrationProfile
from qayd_qasm.physics_sim import noise_fingerprint

profile_good = PRESET_PROFILES["ibm_brisbane_sim"]
profile_bad = QPUCalibrationProfile(
    backend_name="bad_device",
    t1_us=5.0, t2_us=2.0,
    single_qubit_error=0.05, two_qubit_error=0.1,
    gate_time_1q_ns=50.0, gate_time_2q_ns=500.0,
)

def test_noise_fingerprint_good():
    fp = noise_fingerprint(profile_good)
    assert fp["T1_us"] == 210.0
    assert fp["T2_us"] == 140.0
    assert fp["noise_type"] == "multi"
    assert fp["T1_T2_ratio"] == 1.5

def test_noise_fingerprint_bad():
    fp = noise_fingerprint(profile_bad)
    assert fp["T1_us"] == 5.0
    assert fp["T2_us"] == 2.0
    assert fp["noise_type"] == "T1"
    assert fp["T1_T2_ratio"] == 2.5

def test_noise_fingerprint_distinguishes():
    fp_good = noise_fingerprint(profile_good)
    fp_bad = noise_fingerprint(profile_bad)
    assert fp_good["T1_us"] != fp_bad["T1_us"]
    assert fp_good["T2_us"] != fp_bad["T2_us"]
    assert fp_good["noise_type"] != fp_bad["noise_type"]
