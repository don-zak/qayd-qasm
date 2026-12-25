import pytest
from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.rewriter import QAYDQASMCompiler

def test_filter_function_and_density_matrix_gain():
    qasm = """
    OPENQASM 3.0;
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
    rep = QAYDQASMCompiler(PRESET_PROFILES["rigetti_ankaa_sim"]).compile(qasm)
    assert rep.shielded_idle_windows >= 1
    assert "delay[" in rep.shielded_qasm
    assert rep.shielded_fidelity_pct > rep.raw_fidelity_pct

def test_short_window_break_even_restraint():
    short_qasm = "OPENQASM 3.0;\nqubit[3] q;\nh q[0];\ncx q[0], q[1];\ncx q[1], q[2];"
    rep = QAYDQASMCompiler(PRESET_PROFILES["ibm_brisbane_sim"]).compile(short_qasm)
    assert rep.shielded_idle_windows == 0
    assert rep.shielded_fidelity_pct == rep.raw_fidelity_pct