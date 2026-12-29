from qayd_qasm.rewriter import cgt_auto_harmonize

def test_cgt_auto_harmonizer_splits_long_idle_windows():
    noisy_qasm = """OPENQASM 3.0;
include "stdgates.inc";
qubit[2] q;
h q[0];
delay[1200ns] q[0];
cx q[0], q[1];"""
    res = cgt_auto_harmonize(noisy_qasm, max_idle_ns=450)
    assert res["status"] == "HARMONIZED"
    assert res["harmonized_windows"] == 1
    assert "delay[600ns] q[0];" in res["harmonized_qasm"]
    assert "CGT-XY8 Phase-Refocusing Barrier" in res["harmonized_qasm"]
