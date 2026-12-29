from __future__ import annotations
import math
from dataclasses import dataclass
from .calibration import QPUCalibrationProfile
from .parser import parse_openqasm
from .physics_sim import _apply_1q, _apply_2q, _apply_dephasing_1q, _apply_depolarizing_1q, _apply_depolarizing_2q, _extract_angle, _rot_u
from .filter_function import compute_phase_variance

@dataclass
class QuantumThresholdReport:
    state_purity_tr_rho2: float
    l1_coherence: float
    linear_entropy: float
    breach_detected: bool
    breach_step: int | None
    breach_time_ns: float | None
    trajectory: list[dict]

def evaluate_quantum_thresholds(qasm_source: str, profile: QPUCalibrationProfile, sequence: str = "FREE", purity_threshold: float = 0.55) -> QuantumThresholdReport:
    parsed = parse_openqasm(qasm_source)
    n = min(parsed.num_qubits, 7)
    dim = 1 << n
    rho = [[0j] * dim for _ in range(dim)]
    rho[0][0] = 1.0 + 0j

    clocks = [0.0] * n
    trajectory = []
    breach_step = None
    breach_time = None

    inv_s2 = 1.0 / math.sqrt(2.0)
    GATES_1Q = {
        "h": [[inv_s2, inv_s2], [inv_s2, -inv_s2]],
        "x": [[0j, 1+0j], [1+0j, 0j]],
        "y": [[0j, -1j], [1j, 0j]],
        "z": [[1+0j, 0j], [0j, -1+0j]],
        "s": [[1+0j, 0j], [0j, 1j]],
        "t": [[1+0j, 0j], [0j, complex(inv_s2, inv_s2)]],
    }

    for step_idx, inst in enumerate(parsed.instructions, start=1):
        op = inst.op.lower()
        qs = [q for q in inst.qubits if q < n]
        if not qs:
            continue

        if op == "delay":
            m = __import__("re").search(r"delay\[(\d+(?:\.\d+)?)(ns|us)\]", inst.raw)
            dur = float(m.group(1)) * (1000.0 if m.group(2) == "us" else 1.0) if m else 0.0
            q = qs[0]
            var_phi = compute_phase_variance(dur, profile, sequence)
            p_deph = min(0.5, 0.5 * (1.0 - math.exp(-0.5 * var_phi)))
            rho = _apply_dephasing_1q(rho, n, q, p_deph)
            clocks[q] += dur
        elif len(qs) == 1:
            q = qs[0]
            u = GATES_1Q.get(op) or (_rot_u(op, _extract_angle(inst.raw)) if op in ("rx", "ry", "rz") else None)
            if u:
                rho = _apply_1q(rho, n, q, u)
                rho = _apply_depolarizing_1q(rho, n, q, profile.single_qubit_error)
            clocks[q] += profile.gate_time_1q_ns
        elif len(qs) >= 2 and op in ("cx", "cz"):
            c_q, t_q = qs[0], qs[1]
            start_t = max(clocks[c_q], clocks[t_q])
            for q in (c_q, t_q):
                gap = start_t - clocks[q]
                if gap > 0:
                    var_phi = compute_phase_variance(gap, profile, sequence)
                    p_deph = min(0.5, 0.5 * (1.0 - math.exp(-0.5 * var_phi)))
                    rho = _apply_dephasing_1q(rho, n, q, p_deph)
            rho = _apply_2q(rho, n, c_q, t_q, op == "cz")
            rho = _apply_depolarizing_2q(rho, n, c_q, t_q, profile.two_qubit_error)
            end_t = start_t + profile.gate_time_2q_ns
            clocks[c_q] = clocks[t_q] = end_t

        purity = sum((rho[i][j] * rho[j][i]).real for i in range(dim) for j in range(dim))
        l1_coh = sum(abs(rho[i][j]) for i in range(dim) for j in range(dim) if i != j)
        cur_t = max(clocks)
        trajectory.append({"step": step_idx, "op": op, "time_ns": round(cur_t, 1), "purity": round(purity, 5), "coherence": round(l1_coh, 5)})
        if breach_step is None and purity < purity_threshold:
            breach_step = step_idx
            breach_time = round(cur_t, 1)

    final_purity = sum((rho[i][j] * rho[j][i]).real for i in range(dim) for j in range(dim))
    final_coh = sum(abs(rho[i][j]) for i in range(dim) for j in range(dim) if i != j)
    return QuantumThresholdReport(
        state_purity_tr_rho2=round(final_purity, 6),
        l1_coherence=round(final_coh, 6),
        linear_entropy=round(max(0.0, 1.0 - final_purity), 6),
        breach_detected=(breach_step is not None),
        breach_step=breach_step,
        breach_time_ns=breach_time,
        trajectory=trajectory
    )
