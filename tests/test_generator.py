"""Tests for generator.py."""
import pytest
from qayd_qasm.generator import (
    generate_ramsey, generate_hahn_echo, generate_dd_sweep,
    generate_randomized, generate_interleaved, generate_suite,
    COMMUNITY_MAX_QUBITS,
)

def test_ramsey():
    qasm = generate_ramsey(3, 1000.0)
    assert "delay[1000.0ns]" in qasm
    assert "h q[0]" in qasm
    assert "measure" in qasm

def test_hahn_echo():
    qasm = generate_hahn_echo(3, 1000.0)
    assert "delay[500.0ns]" in qasm
    assert "x q[0]" in qasm

def test_dd_sweep():
    qasm = generate_dd_sweep(3, [100, 500, 1000])
    assert "delay[100ns]" in qasm
    assert "delay[500ns]" in qasm
    assert "delay[1000ns]" in qasm

def test_randomized():
    qasm = generate_randomized(3, 5)
    assert "qubit[3] q;" in qasm

def test_interleaved():
    qasm = generate_interleaved(3, 5)
    assert "cx q[0], q[1]" in qasm

def test_suite_dispatch():
    qasm = generate_suite("ramsey", 2, duration=500.0)
    assert "delay[500.0ns]" in qasm

def test_max_qubits():
    with pytest.raises(ValueError):
        generate_ramsey(COMMUNITY_MAX_QUBITS + 1, 1000.0)


def test_qft():
    from qayd_qasm.generator import generate_qft
    qasm = generate_qft(4)
    assert "h q[0]" in qasm
    assert "cp(" in qasm
    assert "swap q[0], q[3]" in qasm

def test_vqe_hea():
    from qayd_qasm.generator import generate_vqe_hea
    qasm = generate_vqe_hea(4, layers=2)
    assert "ry(0.1)" in qasm
    assert "cx q[0], q[1]" in qasm

def test_vqe_uccsd():
    from qayd_qasm.generator import generate_vqe_uccsd
    qasm = generate_vqe_uccsd(2)
    assert "x q[0]" in qasm

def test_qaoa():
    from qayd_qasm.generator import generate_qaoa
    qasm = generate_qaoa(4, layers=1, edges=[(0,1),(1,2),(2,3)])
    assert "h q[0]" in qasm
    assert "cx q[0], q[1]" in qasm
    assert "rz(0.1)" in qasm
    assert "rx(0.1)" in qasm
