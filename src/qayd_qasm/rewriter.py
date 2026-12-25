from dataclasses import dataclass
from .calibration import QPUCalibrationProfile
from .parser import parse_openqasm
from .scheduler import schedule_and_shield
from .physics_sim import simulate_density_matrix_fidelity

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
    entangling_gates: int
    shielded_idle_windows: int
    injected_dd_pulses: int
    dd_scheme: str
    raw_fidelity_pct: float
    shielded_fidelity_pct: float
    net_fidelity_gain_pct: float
    admission_status: str
    shielded_qasm: str

class QAYDQASMCompiler:
    def __init__(self, profile: QPUCalibrationProfile, dd_scheme: str = "XY4", min_acceptable_fidelity_pct: float = 45.0):
        self.profile = profile
        self.dd_scheme = dd_scheme.upper()
        self.min_acceptable_fidelity_pct = min_acceptable_fidelity_pct

    def compile(self, qasm_code: str) -> OptimizationReport:
        if HAS_PRO_ENGINE:
            return _pro_engine.compile_enterprise(qasm_code, self.profile, self.dd_scheme, self.min_acceptable_fidelity_pct)
        parsed = parse_openqasm(qasm_code)
        if parsed.num_qubits > COMMUNITY_MAX_QUBITS:
            raise ValueError(f"QA(YD+SM) Community Edition supports up to {COMMUNITY_MAX_QUBITS} qubits (detected: {parsed.num_qubits}). Contact contact@zaxam.net for qayd_qasm_pro.")
        emitted_lines, idle_windows, _ = schedule_and_shield(parsed, self.profile)
        shielded_qasm = "\n".join(emitted_lines)
        phys = simulate_density_matrix_fidelity(parsed, self.profile, shielded_qasm)
        entangling_count = sum(1 for inst in parsed.instructions if inst.is_two_qubit)
        admission = "APPROVED_FOR_QPU" if phys.shielded_state_fidelity_pct >= self.min_acceptable_fidelity_pct else "BLOCKED_LOW_FIDELITY_BOUND"
        return OptimizationReport(
            len([l for l in qasm_code.splitlines() if l.strip()]), len(emitted_lines), parsed.num_qubits,
            entangling_count, len(idle_windows), len(idle_windows) * 4, "XY4",
            phys.raw_state_fidelity_pct, phys.shielded_state_fidelity_pct, phys.net_fidelity_gain_pct, admission, shielded_qasm
        )