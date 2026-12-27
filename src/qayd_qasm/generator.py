"""Quantum Benchmark & Diagnostic Circuit Generator — Community Edition.

Generates standard OpenQASM 3.0 diagnostic suites:
- Ramsey: T2* estimation
- Hahn-Echo: T2 estimation
- DD Sweep: break-even point for DD viability
- Randomized: single-qubit gate error
- Interleaved: two-qubit gate error

Limits (Community Edition):
- Up to 12 qubits
- XY4, XY8, CPMG schemes only (UDD requires Pro)
"""
from .calibration import QPUCalibrationProfile


COMMUNITY_MAX_QUBITS = 12


def _header(qubits: int, reg_name: str = "q") -> list[str]:
    return [
        "OPENQASM 3.0;",
        'include "stdgates.inc";',
        f"qubit[{qubits}] {reg_name};",
    ]


def generate_ramsey(qubits: int, duration_ns: float) -> str:
    """Generate Ramsey circuit for T2* estimation."""
    if qubits > COMMUNITY_MAX_QUBITS:
        raise ValueError(f"Community Edition supports up to {COMMUNITY_MAX_QUBITS} qubits")
    lines = _header(qubits)
    lines.append("h q[0];")
    lines.append(f"delay[{duration_ns}ns] q[0];")
    lines.append("h q[0];")
    lines.append("bit[1] c;")
    lines.append("measure q[0] -> c[0];")
    return "\n".join(lines)


def generate_hahn_echo(qubits: int, duration_ns: float) -> str:
    """Generate Hahn-Echo circuit for T2 estimation."""
    if qubits > COMMUNITY_MAX_QUBITS:
        raise ValueError(f"Community Edition supports up to {COMMUNITY_MAX_QUBITS} qubits")
    half = duration_ns / 2.0
    lines = _header(qubits)
    lines.append("h q[0];")
    lines.append(f"delay[{half}ns] q[0];")
    lines.append("x q[0];")
    lines.append(f"delay[{half}ns] q[0];")
    lines.append("h q[0];")
    lines.append("bit[1] c;")
    lines.append("measure q[0] -> c[0];")
    return "\n".join(lines)


def generate_dd_sweep(qubits: int, durations: list[float]) -> str:
    """Generate DD stress-test sweep circuits for break-even point."""
    if qubits > COMMUNITY_MAX_QUBITS:
        raise ValueError(f"Community Edition supports up to {COMMUNITY_MAX_QUBITS} qubits")
    lines = _header(qubits)
    for d in durations:
        lines.append(f"// --- duration={d}ns ---")
        lines.append("h q[0];")
        lines.append(f"delay[{d}ns] q[0];")
        lines.append("h q[0];")
        lines.append("measure q[0] -> c[0];")
    return "\n".join(lines)


def generate_randomized(qubits: int, depth: int) -> str:
    """Generate randomized circuit for single-qubit gate error."""
    if qubits > COMMUNITY_MAX_QUBITS:
        raise ValueError(f"Community Edition supports up to {COMMUNITY_MAX_QUBITS} qubits")
    lines = _header(qubits)
    gates = ["h", "x", "y", "z", "s", "t"]
    for layer in range(depth):
        for q in range(qubits):
            g = gates[(layer + q) % len(gates)]
            lines.append(f"{g} q[{q}];")
    lines.append("bit[{}] c;".format(qubits))
    for q in range(qubits):
        lines.append(f"measure q[{q}] -> c[{q}];")
    return "\n".join(lines)


def generate_interleaved(qubits: int, depth: int) -> str:
    """Generate interleaved circuit for two-qubit gate error."""
    if qubits > COMMUNITY_MAX_QUBITS:
        raise ValueError(f"Community Edition supports up to {COMMUNITY_MAX_QUBITS} qubits")
    lines = _header(qubits)
    for layer in range(depth):
        for q in range(0, qubits - 1, 2):
            lines.append(f"h q[{q}];")
            lines.append(f"cx q[{q}], q[{q+1}];")
    lines.append("bit[{}] c;".format(qubits))
    for q in range(qubits):
        lines.append(f"measure q[{q}] -> c[{q}];")
    return "\n".join(lines)


def generate_suite(suite_name: str, qubits: int, **kwargs) -> str:
    """Generate a diagnostic suite by name."""
    if suite_name == "ramsey":
        return generate_ramsey(qubits, kwargs.get("duration", 1000.0))
    elif suite_name == "hahn-echo":
        return generate_hahn_echo(qubits, kwargs.get("duration", 1000.0))
    elif suite_name == "dd-sweep":
        return generate_dd_sweep(qubits, kwargs.get("durations", [100, 200, 500, 1000, 2000]))
    elif suite_name == "randomized":
        return generate_randomized(qubits, kwargs.get("depth", 10))
    elif suite_name == "interleaved":
        return generate_interleaved(qubits, kwargs.get("depth", 10))
    else:
        raise ValueError(f"Unknown suite: {suite_name}")


def generate_qft(qubits: int) -> str:
    """Generate QFT circuit (Coppersmith 1994).

    Hadamard + controlled phase rotations + bit-reversal swap.
    """
    if qubits > COMMUNITY_MAX_QUBITS:
        raise ValueError(f"Community Edition supports up to {COMMUNITY_MAX_QUBITS} qubits")
    lines = _header(qubits)
    for i in range(qubits):
        lines.append(f"h q[{i}];")
        for j in range(i + 1, qubits):
            angle = 3.141592653589793 / (2 ** (j - i))
            lines.append(f"cp({angle}) q[{j}], q[{i}];")
    for i in range(qubits // 2):
        lines.append(f"swap q[{i}], q[{qubits - 1 - i}];")
    lines.append(f"bit[{qubits}] c;")
    for i in range(qubits):
        lines.append(f"measure q[{i}] -> c[{i}];")
    return "\n".join(lines)


def generate_vqe_hea(qubits: int, layers: int = 1) -> str:
    """Generate Hardware-Efficient VQE ansatz.

    Practical for NISQ devices (less noise-sensitive than UCCSD).
    """
    if qubits > COMMUNITY_MAX_QUBITS:
        raise ValueError(f"Community Edition supports up to {COMMUNITY_MAX_QUBITS} qubits")
    lines = _header(qubits)
    for layer in range(layers):
        for q in range(qubits):
            lines.append(f"ry(0.1) q[{q}];")
            lines.append(f"rz(0.1) q[{q}];")
        for q in range(qubits - 1):
            lines.append(f"cx q[{q}], q[{q+1}];")
    lines.append(f"bit[{qubits}] c;")
    for q in range(qubits):
        lines.append(f"measure q[{q}] -> c[{q}];")
    return "\n".join(lines)


def generate_vqe_uccsd(qubits: int) -> str:
    """Generate UCCSD-inspired ansatz (simplified for small molecules).

    Note: UCCSD is more sensitive to noise than HEA on NISQ devices.
    Use HEA for near-term hardware; UCCSD for statevector simulation.
    """
    if qubits > COMMUNITY_MAX_QUBITS:
        raise ValueError(f"Community Edition supports up to {COMMUNITY_MAX_QUBITS} qubits")
    lines = _header(qubits)
    for q in range(qubits):
        lines.append(f"x q[{q}];")
    for q in range(qubits):
        lines.append(f"ry(0.1) q[{q}];")
    lines.append(f"bit[{qubits}] c;")
    for q in range(qubits):
        lines.append(f"measure q[{q}] -> c[{q}];")
    return "\n".join(lines)


def generate_qaoa(qubits: int, layers: int = 1, edges: list = None) -> str:
    """Generate QAOA MaxCut circuit.

    Cost layer (ZZ) + mixer layer (Rx).
    """
    if qubits > COMMUNITY_MAX_QUBITS:
        raise ValueError(f"Community Edition supports up to {COMMUNITY_MAX_QUBITS} qubits")
    if edges is None:
        edges = [(i, i+1) for i in range(qubits - 1)]
    lines = _header(qubits)
    for q in range(qubits):
        lines.append(f"h q[{q}];")
    for layer in range(layers):
        for (i, j) in edges:
            lines.append(f"cx q[{i}], q[{j}];")
            lines.append(f"rz(0.1) q[{j}];")
            lines.append(f"cx q[{i}], q[{j}];")
        for q in range(qubits):
            lines.append(f"rx(0.1) q[{q}];")
    lines.append(f"bit[{qubits}] c;")
    for q in range(qubits):
        lines.append(f"measure q[{q}] -> c[{q}];")
    return "\n".join(lines)
