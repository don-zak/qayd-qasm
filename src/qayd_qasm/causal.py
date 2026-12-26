"""Causal Light-Cone Slicing — reduce circuit to qubits connected to measurements.

Traces backward from measurement instructions to identify causally connected
qubits, then creates a reduced circuit containing only those qubits.

Note: This is related to circuit cutting (Peng et al.) but applied here
specifically to QASM preprocessing for DD viability analysis.
"""
from dataclasses import dataclass
from .parser import ParsedCircuit, QASMInstruction


@dataclass
class CausalSlice:
    active_qubits: list[int]
    inactive_qubits: list[int]
    reduced_qasm: str
    original_num_qubits: int
    reduced_num_qubits: int


def _collect_measure_qubits(parsed: ParsedCircuit) -> set[int]:
    """Collect qubits that are measured."""
    measured = set()
    for inst in parsed.instructions:
        if inst.op == "measure":
            measured.update(inst.qubits)
    return measured


def _trace_backward(parsed: ParsedCircuit, measured: set[int]) -> set[int]:
    """Trace backward from measurements to identify causally connected qubits."""
    active = set(measured)
    changed = True
    while changed:
        changed = False
        for inst in parsed.instructions:
            if inst.is_directive:
                continue
            if any(q in active for q in inst.qubits):
                for q in inst.qubits:
                    if q not in active:
                        active.add(q)
                        changed = True
    return active


def _remap_qubits(parsed: ParsedCircuit, active: set[int]) -> dict[int, int]:
    """Map old qubit indices to new indices (0..len(active)-1)."""
    sorted_active = sorted(active)
    return {old: new for new, old in enumerate(sorted_active)}


def _rewrite_instructions(parsed: ParsedCircuit, active: set[int], remap: dict[int, int]) -> list[str]:
    """Rewrite instructions using remapped qubit indices."""
    lines = []
    for line in parsed.header_lines:
        if line.strip().startswith("qubit["):
            continue
        lines.append(line)
    lines.append(f"qubit[{len(active)}] q;")
    for inst in parsed.instructions:
        if inst.is_directive:
            lines.append(inst.raw)
            continue
        if not all(q in active for q in inst.qubits):
            continue
        new_qubits = [remap[q] for q in inst.qubits]
        if inst.op in ("cx", "cz", "ecr") and len(new_qubits) == 2:
            lines.append(f"{inst.op} q[{new_qubits[0]}], q[{new_qubits[1]}];")
        else:
            lines.append(f"{inst.op} q[{new_qubits[0]}];")
    return lines


def causal_slicing(parsed: ParsedCircuit) -> CausalSlice:
    """Reduce circuit to qubits causally connected to measurements.

    Args:
        parsed: ParsedCircuit

    Returns:
        CausalSlice with active/inactive qubits and reduced QASM
    """
    measured = _collect_measure_qubits(parsed)
    if not measured:
        # No measurements: all qubits are active
        active = set(range(parsed.num_qubits))
    else:
        active = _trace_backward(parsed, measured)
    inactive = set(range(parsed.num_qubits)) - active
    remap = _remap_qubits(parsed, active)
    reduced_lines = _rewrite_instructions(parsed, active, remap)
    reduced_qasm = "\n".join(reduced_lines)
    return CausalSlice(
        active_qubits=sorted(active),
        inactive_qubits=sorted(inactive),
        reduced_qasm=reduced_qasm,
        original_num_qubits=parsed.num_qubits,
        reduced_num_qubits=len(active),
    )

