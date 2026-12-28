import math
from dataclasses import dataclass, field
from .calibration import QPUCalibrationProfile
from .parser import parse_openqasm
from .scheduler import schedule_and_shield
from .physics_sim import simulate_density_matrix_fidelity, noise_fingerprint

COMMUNITY_MAX_QUBITS = 12
COMMUNITY_SUPPORTED_DD_SCHEMES = ("XY4", "XY8", "CPMG")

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
    entangling_gates: int
    shielded_idle_windows: int
    injected_dd_pulses: int
    dd_scheme: str
    collapse_index_lambda: float
    structural_safety_psi: float
    raw_fidelity_pct: float
    shielded_fidelity_pct: float
    net_fidelity_gain_pct: float
    admission_status: str
    shielded_qasm: str
    noise_fingerprint: dict = field(default_factory=dict)
    calibration_source: str = "builtin"


class QAYDQASMCompiler:
    def __init__(
        self,
        profile: QPUCalibrationProfile,
        dd_scheme: str = "XY4",
        min_safety_psi: float = 0.55,
        calibration_source: str = "builtin",
    ):
        self.profile = profile
        self.dd_scheme = dd_scheme.upper()
        self.min_safety_psi = min_safety_psi
        self.calibration_source = calibration_source

    def compile(self, qasm_code: str) -> OptimizationReport:
        if HAS_PRO_ENGINE:
            return _pro_engine.compile_enterprise(
                qasm_code, self.profile, self.dd_scheme, self.min_safety_psi
            )

        if self.dd_scheme not in COMMUNITY_SUPPORTED_DD_SCHEMES:
            raise ValueError(
                f"Community Edition supports only dd_scheme in "
                f"{COMMUNITY_SUPPORTED_DD_SCHEMES} (requested: '{self.dd_scheme}'). "
                f"UDD and other schemes require qayd_qasm_pro. "
                f"Contact contact@zaxam.net for licensing."
            )

        parsed = parse_openqasm(qasm_code)
        if not parsed.instructions and "OPENQASM" not in qasm_code.upper() and "QREG" not in qasm_code.upper():
            raise ValueError('Invalid or empty OpenQASM circuit: missing OPENQASM header or quantum gates.')
        if parsed.num_qubits > COMMUNITY_MAX_QUBITS:
            raise ValueError(
                f"QA(YD+SM) Community Edition supports up to "
                f"{COMMUNITY_MAX_QUBITS} qubits (detected: {parsed.num_qubits}). "
                f"Contact contact@zaxam.net for qayd_qasm_pro."
            )

        emitted_lines, idle_windows, _ = schedule_and_shield(parsed, self.profile)
        shielded_qasm = "\n".join(emitted_lines)
        phys = simulate_density_matrix_fidelity(parsed, self.profile, shielded_qasm)
        entangling_count = sum(1 for inst in parsed.instructions if inst.is_two_qubit)

        f_sh_prob = max(1e-6, min(1.0, phys.shielded_state_fidelity_pct / 100.0))
        lambda_idx = round(-math.log(f_sh_prob), 4)
        psi_safety = round(1.0 / (1.0 + lambda_idx), 4)
        admission = (
            "APPROVED_FOR_QPU"
            if psi_safety >= self.min_safety_psi
            else "BLOCKED_STRUCTURAL_COLLAPSE_RISK"
        )

        return OptimizationReport(
            len([l for l in qasm_code.splitlines() if l.strip()]),
            len(emitted_lines),
            parsed.num_qubits,
            entangling_count,
            len(idle_windows),
            len(idle_windows) * 4,
            "XY4",
            lambda_idx,
            psi_safety,
            phys.raw_state_fidelity_pct,
            phys.shielded_state_fidelity_pct,
            phys.net_fidelity_gain_pct,
            admission,
            shielded_qasm,
            noise_fingerprint(self.profile),
        )





