from __future__ import annotations
import math, re
from dataclasses import dataclass
from .calibration import QPUCalibrationProfile
from .parser import parse_openqasm
from .physics_sim import _apply_1q, _apply_cx, _apply_cz, _decohere, _depol_1q, _extract_angle, _rot_u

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
    if parsed.num_qubits > 7:
        from .physics_sim import _simulate_with_mps
        mps_fid = _simulate_with_mps(parsed, profile, qasm_source)
        est_purity = round(max(0.0, min(1.0, (mps_fid / 100.0) ** 2)), 6)
        est_coh = round(max(0.0, min(1.0, mps_fid / 100.0)), 6)
        breach = est_purity < purity_threshold
        return QuantumThresholdReport(
            state_purity_tr_rho2=est_purity,
            l1_coherence=est_coh,
            linear_entropy=round(1.0 - est_purity, 6),
            breach_detected=breach,
            breach_step=len(parsed.instructions) if breach else None,
            breach_time_ns=round(len(parsed.instructions) * profile.gate_time_2q_ns, 1) if breach else None,
            trajectory=[{"step": len(parsed.instructions), "op": "mps_tensor_eval", "qubits": parsed.num_qubits, "purity": est_purity}]
        )
    n = parsed.num_qubits
    dim = 1 << n
    rho = [[0j] * dim for _ in range(dim)]
    rho[0][0] = 1.0 + 0j

    clocks = [0.0] * n
    trajectory = []
    breach_step = None
    breach_time = None
    use_dd = (sequence.upper() != "FREE")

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
            m = re.search(r"delay\[(\d+(?:\.\d+)?)(ns|us)\]", inst.raw)
            dur = float(m.group(1)) * (1000.0 if m.group(2) == "us" else 1.0) if m else 0.0
            q = qs[0]
            rho = _decohere(rho, n, q, dur, profile, use_dd)
            clocks[q] += dur
        elif len(qs) == 1:
            q = qs[0]
            u = GATES_1Q.get(op) or (_rot_u(op, _extract_angle(inst.raw)) if op in ("rx", "ry", "rz") else None)
            if u:
                rho = _apply_1q(rho, n, q, u)
                rho = _depol_1q(rho, n, q, profile.single_qubit_error)
            clocks[q] += profile.gate_time_1q_ns
        elif len(qs) >= 2 and op in ("cx", "cz"):
            c_q, t_q = qs[0], qs[1]
            start_t = max(clocks[c_q], clocks[t_q])
            for q in (c_q, t_q):
                gap = start_t - clocks[q]
                if gap > 0:
                    rho = _decohere(rho, n, q, gap, profile, use_dd)
            rho = _apply_cz(rho, n, c_q, t_q) if op == "cz" else _apply_cx(rho, n, c_q, t_q)
            rho = _depol_1q(rho, n, c_q, profile.two_qubit_error * 0.5)
            rho = _depol_1q(rho, n, t_q, profile.two_qubit_error * 0.5)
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

