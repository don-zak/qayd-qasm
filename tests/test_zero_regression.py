from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.rewriter import QAYDQASMCompiler

def test_zero_regression_gate_rejects_detrimental_dd():
    """Verify Zero-Regression Gate falls back to NONE when DD degrades fidelity."""
    qasm = """OPENQASM 3.0;
include "stdgates.inc";
qubit[2] q;
h q[0];
delay[15000ns] q[0];
cx q[0], q[1];"""
    profile = PRESET_PROFILES["ibm_brisbane_sim"]
    compiler = QAYDQASMCompiler(profile=profile, dd_scheme="XY4")
    report = compiler.compile(qasm)
    assert "[QA(YD+SM)-" not in report.shielded_qasm
    assert report.shielded_state_fidelity_pct >= report.raw_state_fidelity_pct