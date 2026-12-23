import pytest
from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.rewriter import QAYDQASMCompiler

def test_circuit_review_and_cap():
    qasm_ok = "OPENQASM 3.0;\nqubit[6] q;\nh q[0];\ncx q[0], q[1];\ncx q[1], q[2];"
    rep = QAYDQASMCompiler(PRESET_PROFILES["ibm_brisbane_sim"]).compile(qasm_ok)
    assert rep.admission_status == "APPROVED_FOR_QPU"

    qasm_big = "OPENQASM 3.0;\nqubit[14] q;\nh q[0];\ncx q[0], q[1];"
    with pytest.raises(ValueError):
        QAYDQASMCompiler(PRESET_PROFILES["ibm_brisbane_sim"]).compile(qasm_big)