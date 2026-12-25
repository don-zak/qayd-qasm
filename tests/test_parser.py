import pytest
from qayd_qasm.parser import parse_openqasm

def test_parse_ghz():
    qasm = """OPENQASM 3.0;
include "stdgates.inc";
qubit[3] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
"""
    parsed = parse_openqasm(qasm)
    assert parsed.num_qubits == 3
    assert len(parsed.instructions) == 3
    assert parsed.instructions[0].op == "h"
    assert parsed.instructions[1].op == "cx"
    assert parsed.instructions[1].is_two_qubit is True

def test_parse_empty():
    qasm = "OPENQASM 3.0;\nqubit[1] q;\n"
    parsed = parse_openqasm(qasm)
    assert parsed.num_qubits == 1
    assert len(parsed.instructions) == 0

def test_parse_qreg():
    qasm = """OPENQASM 2.0;
qreg q[4];
h q[0];
cx q[0], q[1];
"""
    parsed = parse_openqasm(qasm)
    assert parsed.num_qubits == 4
    assert len(parsed.instructions) == 2

def test_parse_measure():
    qasm = """OPENQASM 3.0;
qubit[2] q;
bit[2] c;
h q[0];
measure q[0] -> c[0];
"""
    parsed = parse_openqasm(qasm)
    assert len(parsed.instructions) == 2
    assert parsed.instructions[1].op == "measure"
    assert parsed.instructions[1].is_directive is True

def test_parse_invalid_qasm():
    """parse_openqasm is tolerant: invalid lines are ignored, not raised."""
    parsed = parse_openqasm("this is not valid qasm")
    # No instructions parsed, num_qubits defaults to 1
    assert parsed.num_qubits == 1
    assert len(parsed.instructions) == 0


def test_parse_no_qubit_declaration():
    qasm = """OPENQASM 3.0;
h q[0];
cx q[0], q[1];
"""
    parsed = parse_openqasm(qasm)
    assert parsed.num_qubits == 2  # inferred from instruction indices
