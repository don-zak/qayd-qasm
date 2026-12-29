import re
from dataclasses import dataclass

@dataclass
class QASMInstruction:
    raw: str
    op: str
    qubits: list[int]
    is_two_qubit: bool
    is_directive: bool

@dataclass
class ParsedCircuit:
    header_lines: list[str]
    num_qubits: int
    reg_name: str
    instructions: list[QASMInstruction]

def parse_openqasm(qasm_code: str) -> ParsedCircuit:
    header_lines: list[str] = []
    instructions: list[QASMInstruction] = []
    num_qubits = 0
    reg_name = "q"

    for raw_line in qasm_code.splitlines():
        line = raw_line.split("//")[0].strip()
        if not line:
            continue

        if line.startswith(("OPENQASM", "include")):
            header_lines.append(line)
            continue

        q_match = re.match(r"^(?:qubit\[(\d+)\]\s+(\w+)|qreg\s+(\w+)\[(\d+)\])\s*;$", line)
        if q_match:
            if q_match.group(1):
                num_qubits = int(q_match.group(1))
                reg_name = q_match.group(2)
            else:
                reg_name = q_match.group(3)
                num_qubits = int(q_match.group(4))
            header_lines.append(line)
            continue

        if line.startswith(("bit[", "creg ")):
            header_lines.append(line)
            continue

        # استخراج اسم العملية والكيوبتات المستهدفة
        op_match = re.match(r"^([a-zA-Z_][a-zA-Z0-9_]*(?:\([^)]*\)|\[[^\]]*\])?)\s+(.+);$", line)
        if op_match:
            op_full = op_match.group(1)
            op_name = re.split(r"[\(\[]", op_full)[0].lower()
            args_str = op_match.group(2)

            # التعامل مع القياس (measure q[0] -> c[0];)
            if "->" in args_str:
                args_str = args_str.split("->")[0].strip()

            q_indices = [int(m) for m in re.findall(rf"{re.escape(reg_name)}\[(\d+)\]", args_str)]
            if not q_indices and args_str == reg_name:
                q_indices = list(range(num_qubits))

            is_2q = op_name in {"cx", "cz", "ecr", "swap", "rzz", "rxx", "cp"}
            is_dir = op_name in {"barrier", "measure", "reset"}
            instructions.append(QASMInstruction(line, op_name, q_indices, is_2q, is_dir))

    if num_qubits == 0:
        all_q = [q for inst in instructions for q in inst.qubits]
        num_qubits = (max(all_q) + 1) if all_q else 1

    return ParsedCircuit(header_lines, num_qubits, reg_name, instructions)

