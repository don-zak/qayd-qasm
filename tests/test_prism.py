"""Tests for Spectral Noise Prism."""
import pytest
from qayd_qasm.calibration import PRESET_PROFILES, QPUCalibrationProfile
from qayd_qasm.parser import parse_openqasm
from qayd_qasm.scheduler import schedule_and_shield
from qayd_qasm.prism import analyze_noise_spectrum, select_dd_scheme, spectral_routing, prism_summary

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

def test_analyze_noise_T1():
    noise = analyze_noise_spectrum(500.0, profile_bad)
    assert noise == "T1"

def test_analyze_noise_1f():
    noise = analyze_noise_spectrum(2000.0, profile_good)
    assert noise == "1/f"

def test_analyze_noise_multi():
    noise = analyze_noise_spectrum(500.0, profile_good)
    assert noise == "multi"

def test_select_dd_T1():
    scheme, rationale = select_dd_scheme("T1")
    assert scheme == "NONE"

def test_select_dd_1f():
    scheme, rationale = select_dd_scheme("1/f")
    assert scheme == "CPMG"

def test_select_dd_multi():
    scheme, rationale = select_dd_scheme("multi")
    assert scheme == "XY8"

def test_spectral_routing():
    parsed = parse_openqasm(QASM_GHZ7)
    emitted, windows, total = schedule_and_shield(parsed, profile_good)
    routes = spectral_routing(windows, profile_good)
    assert len(routes) == len(windows)
    for r in routes:
        assert r.selected_scheme in ("NONE", "CPMG", "XY8")

def test_prism_summary():
    parsed = parse_openqasm(QASM_GHZ7)
    emitted, windows, total = schedule_and_shield(parsed, profile_good)
    routes = spectral_routing(windows, profile_good)
    summary = prism_summary(routes)
    assert summary["total_windows"] == len(windows)
