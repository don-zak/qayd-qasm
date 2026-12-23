import math
import re
from dataclasses import dataclass
from .calibration import QPUCalibrationProfile

COMMUNITY_MAX_QUBITS = 12

try:
    import qayd_qasm_pro as _pro_engine
    HAS_PRO_ENGINE = True
except ImportError:
    _pro_engine = None
    HAS_PRO_ENGINE = False

@dataclass
class OptimizationReport:
    original_lines: int
    shielded_lines: int
    detected_qubits: int
    circuit_depth: int
    injected_dd_pulses: int
    dd_scheme: str
    mean_phase_tube_width: float
    transverse_survival_ratio: float
    cgt_stability_index: float
    admission_status: str
    shielded_qasm: str

class QAYDQASMCompiler:
    def __init__(self, profile: QPUCalibrationProfile, dd_scheme: str = "XY4", fail_closed_threshold: float = 0.25):
        self.profile = profile
        self.dd_scheme = dd_scheme.upper()
        self.fail_closed_threshold = fail_closed_threshold

    def _detect_qubits(self, qasm_code: str) -> int:
        matches = re.findall(r"qubit\[(\d+)\]|qreg\s+\w+\[(\d+)\]", qasm_code)
        total = sum(int(m[0] or m[1]) for m in matches)
        return max(total, 1)

    def compile(self, qasm_code: str) -> OptimizationReport:
        if HAS_PRO_ENGINE:
            return _pro_engine.compile_enterprise(qasm_code, self.profile, self.dd_scheme, self.fail_closed_threshold)

        num_qubits = self._detect_qubits(qasm_code)
        if num_qubits > COMMUNITY_MAX_QUBITS:
            raise ValueError(
                f"QA(YD+SM) Community Edition supports up to {COMMUNITY_MAX_QUBITS} qubits (detected: {num_qubits}). "
                "Contact contact@zaxam.net for the compiled qayd_qasm_pro binary extension."
            )

        lines = [line.strip() for line in qasm_code.splitlines() if line.strip()]
        output = []
        dd_count = 0
        tube_widths = []
        entangling_depth = 0
        quantum_viscosity = self.profile.gate_time_2q_ns / (self.profile.t2_us * 1000.0)

        for line in lines:
            output.append(line)
            if line.startswith(("cx ", "cz ", "ecr ")):
                entangling_depth += 1
                width = round(((entangling_depth) ** 2) * quantum_viscosity * math.sqrt(num_qubits), 6)
                tube_widths.append(width)
                if width > 0.0015:
                    qubits = line.split(" ", 1)[1].rstrip(";").split(",")
                    q0 = qubits[0].strip()
                    output.append(f"// [QA(YD+SM)-XY4] Phase-Tube Shield on {q0} (W_l={width})")
                    output.append(f"x {q0}; y {q0}; x {q0}; y {q0};")
                    dd_count += 1

        mean_width = sum(tube_widths) / len(tube_widths) if tube_widths else 0.0001
        survival = round(1.0 / math.sqrt(1.0 + mean_width * 10.0), 4)
        stability = min(0.9999, round(survival / (1.0 + mean_width * 5.0), 4))
        admission = "APPROVED_FOR_QPU" if stability >= self.fail_closed_threshold else "BLOCKED_HIGH_DECOHERENCE_RISK"

        return OptimizationReport(
            original_lines=len(lines),
            shielded_lines=len(output),
            detected_qubits=num_qubits,
            circuit_depth=entangling_depth,
            injected_dd_pulses=dd_count,
            dd_scheme="XY4",
            mean_phase_tube_width=round(mean_width, 6),
            transverse_survival_ratio=survival,
            cgt_stability_index=stability,
            admission_status=admission,
            shielded_qasm="\n".join(output),
        )