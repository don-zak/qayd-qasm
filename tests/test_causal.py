"""Tests for Causal Light-Cone Slicing."""
import pytest
from qayd_qasm.parser import parse_openqasm
from qayd_qasm.causal import causal_slicing

QASM_ALL_MEASURED = """OPENQASM 3.0;
include "stdgates.inc";
qubit[3] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
bit[3] c;
measure q[0] -> c[0];
measure q[1] -> c[1];
measure q[2] -> c[2];
"""

QASM_ONE_MEASURED = """OPENQASM 3.0;
include "stdgates.inc";
qubit[3] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
bit[1] c;
measure q[0] -> c[0];
"""

QASM_NO_MEASURED = """OPENQASM 3.0;
include "stdgates.inc";
qubit[3] q;
h q[0];
cx q[0], q[1];
"""

QASM_DISCONNECTED = """OPENQASM 3.0;
include "stdgates.inc";
qubit[4] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
h q[3];
bit[1] c;
measure q[0] -> c[0];
"""

def test_causal_all_measured():
    parsed = parse_openqasm(QASM_ALL_MEASURED)
    sl = causal_slicing(parsed)
    assert sl.reduced_num_qubits == 3
    assert sl.inactive_qubits == []

def test_causal_one_measured():
    parsed = parse_openqasm(QASM_ONE_MEASURED)
    sl = causal_slicing(parsed)
    assert sl.reduced_num_qubits == 3

def test_causal_no_measured():
    parsed = parse_openqasm(QASM_NO_MEASURED)
    sl = causal_slicing(parsed)
    assert sl.reduced_num_qubits == 3

def test_causal_disconnected():
    parsed = parse_openqasm(QASM_DISCONNECTED)
    sl = causal_slicing(parsed)
    assert sl.reduced_num_qubits == 3
    assert sl.inactive_qubits == [3]

def test_causal_reduced_qasm_valid():
    parsed = parse_openqasm(QASM_ALL_MEASURED)
    sl = causal_slicing(parsed)
    assert "qubit[3] q;" in sl.reduced_qasm
    assert "measure" in sl.reduced_qasm
