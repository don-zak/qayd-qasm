import math
from dataclasses import dataclass
from .calibration import QPUCalibrationProfile
from .parser import ParsedCircuit, parse_openqasm
from .filter_function import compute_phase_variance

@dataclass
class PhysicalFidelityReport:
    raw_state_fidelity_pct: float
    shielded_state_fidelity_pct: float
    net_fidelity_gain_pct: float
    total_duration_ns: float

def _apply_1q_unitary(rho: list[list[complex]], n: int, target: int, u: list[list[complex]]) -> list[list[complex]]:
    dim = 1 << n
    bit = n - 1 - target
    out = [row[:] for row in rho]
    for i in range(dim):
        if not ((i >> bit) & 1):
            i0, i1 = i, i | (1 << bit)
            for j in range(dim):
                a, b = out[i0][j], out[i1][j]
                out[i0][j] = u[0][0] * a + u[0][1] * b
                out[i1][j] = u[1][0] * a + u[1][1] * b
    for i in range(dim):
        for j in range(dim):
            if not ((j >> bit) & 1):
                j0, j1 = j, j | (1 << bit)
                a, b = out[i][j0], out[i][j1]
                out[i][j0] = a * u[0][0].conjugate() + b * u[0][1].conjugate()
                out[i][j1] = a * u[1][0].conjugate() + b * u[1][1].conjugate()
    return out

def _apply_cx(rho: list[list[complex]], n: int, ctrl: int, targ: int) -> list[list[complex]]:
    dim = 1 << n
    c_bit, t_bit = n - 1 - ctrl, n - 1 - targ
    perm = [(idx ^ (1 << t_bit)) if ((idx >> c_bit) & 1) else idx for idx in range(dim)]
    return [[rho[perm[i]][perm[j]] for j in range(dim)] for i in range(dim)]

def _apply_kraus_1q(rho: list[list[complex]], n: int, target: int, kraus_ops: list[list[list[complex]]]) -> list[list[complex]]:
    dim = 1 << n
    acc = [[0j] * dim for _ in range(dim)]
    for k_op in kraus_ops:
        term = _apply_1q_unitary(rho, n, target, k_op)
        for i in range(dim):
            for j in range(dim):
                acc[i][j] += term[i][j]
    return acc

def _decohere_idle_window(rho: list[list[complex]], n: int, qubit: int, dt_ns: float, profile: QPUCalibrationProfile, dd_active: bool) -> list[list[complex]]:
    if dt_ns <= 0.0:
        return rho
    gamma_1 = 1.0 - math.exp(-(dt_ns / 1000.0) / profile.t1_us)
    k0_amp = [[1.0 + 0j, 0j], [0j, math.sqrt(max(0.0, 1.0 - gamma_1)) + 0j]]
    k1_amp = [[0j, math.sqrt(max(0.0, gamma_1)) + 0j], [0j, 0j]]
    rho = _apply_kraus_1q(rho, n, qubit, [k0_amp, k1_amp])

    sigma_sq = compute_phase_variance(dt_ns, profile, "XY4" if dd_active else "FREE")
    gamma_phi = 1.0 - math.exp(-sigma_sq)
    k0_ph = [[1.0 + 0j, 0j], [0j, math.sqrt(max(0.0, 1.0 - gamma_phi)) + 0j]]
    k1_ph = [[0j, 0j], [0j, math.sqrt(max(0.0, gamma_phi)) + 0j]]
    return _apply_kraus_1q(rho, n, qubit, [k0_ph, k1_ph])

def _depolarize_1q(rho: list[list[complex]], n: int, qubit: int, p: float) -> list[list[complex]]:
    if p <= 0.0:
        return rho
    c0, c1 = math.sqrt(max(0.0, 1.0 - 0.75 * p)), math.sqrt(max(0.0, 0.25 * p))
    k0 = [[c0 + 0j, 0j], [0j, c0 + 0j]]
    kx = [[0j, c1 + 0j], [c1 + 0j, 0j]]
    ky = [[0j, -c1 * 1j], [c1 * 1j, 0j]]
    kz = [[c1 + 0j, 0j], [0j, -c1 + 0j]]
    return _apply_kraus_1q(rho, n, qubit, [k0, kx, ky, kz])
def simulate_density_matrix_fidelity(parsed: ParsedCircuit, profile: QPUCalibrationProfile, shielded_qasm: str) -> PhysicalFidelityReport:
    import re
    n = parsed.num_qubits
    if n > 7:
        from .scheduler import schedule_and_shield
        _, windows, total_ns = schedule_and_shield(parsed, profile)
        raw_f = math.exp(-sum(profile.two_qubit_error for i in parsed.instructions if i.is_two_qubit))
        gain = sum(w.net_filter_advantage for w in windows)
        sh_f = min(0.9999, raw_f + gain)
        return PhysicalFidelityReport(round(raw_f * 100, 2), round(sh_f * 100, 2), round((sh_f - raw_f) * 100, 2), total_ns)

    dim = 1 << n
    inv_sqrt2 = 1.0 / math.sqrt(2.0)
    H_GATE = [[inv_sqrt2 + 0j, inv_sqrt2 + 0j], [inv_sqrt2 + 0j, -inv_sqrt2 + 0j]]
    X_GATE = [[0j, 1.0 + 0j], [1.0 + 0j, 0j]]
    Y_GATE = [[0j, -1j], [1j, 0j]]

    def run_pass(use_shielded: bool):
        rho = [[0j] * dim for _ in range(dim)]; rho[0][0] = 1.0 + 0j
        rho_ideal = [[0j] * dim for _ in range(dim)]; rho_ideal[0][0] = 1.0 + 0j
        clocks = [0.0] * n

        if not use_shielded:
            for inst in parsed.instructions:
                if inst.is_directive: continue
                dur = profile.gate_time_2q_ns if inst.is_two_qubit else profile.gate_time_1q_ns
                start_t = max(clocks[q] for q in inst.qubits)
                for q in inst.qubits:
                    rho = _decohere_idle_window(rho, n, q, start_t - clocks[q], profile, False)
                if inst.op == "h":
                    rho_ideal = _apply_1q_unitary(rho_ideal, n, inst.qubits[0], H_GATE)
                    rho = _depolarize_1q(_apply_1q_unitary(rho, n, inst.qubits[0], H_GATE), n, inst.qubits[0], profile.single_qubit_error)
                elif inst.op == "x":
                    rho_ideal = _apply_1q_unitary(rho_ideal, n, inst.qubits[0], X_GATE)
                    rho = _depolarize_1q(_apply_1q_unitary(rho, n, inst.qubits[0], X_GATE), n, inst.qubits[0], profile.single_qubit_error)
                elif inst.op == "cx" and len(inst.qubits) == 2:
                    rho_ideal = _apply_cx(rho_ideal, n, inst.qubits[0], inst.qubits[1])
                    rho = _depolarize_1q(_depolarize_1q(_apply_cx(rho, n, inst.qubits[0], inst.qubits[1]), n, inst.qubits[0], profile.two_qubit_error * 0.5), n, inst.qubits[1], profile.two_qubit_error * 0.5)
                for q in inst.qubits: clocks[q] = start_t + dur
            end_all = max(clocks) if clocks else 0.0
            for q in range(n): rho = _decohere_idle_window(rho, n, q, end_all - clocks[q], profile, False)
            return rho_ideal, rho, end_all

        dd_win_ns = 0.0
        for raw_l in shielded_qasm.splitlines():
            s = raw_l.strip()
            if s.startswith("// [QA(YD+SM)-XY4]"):
                m = re.search(r"\((\d+)ns,", s)
                dd_win_ns = float(m.group(1)) if m else 0.0
                continue
            if not s or s.startswith(("//", "OPENQASM", "include", "qubit", "bit", "barrier", "measure")): continue
            d_match = re.match(r"^delay\[(\d+)ns\]\s+\w+\[(\d+)\];$", s)
            if d_match:
                dt, q_idx = float(d_match.group(1)), int(d_match.group(2))
                frac = dt / max(1.0, dd_win_ns - 4.0 * profile.gate_time_1q_ns)
                rho = _decohere_idle_window(rho, n, q_idx, dd_win_ns * frac, profile, True)
                clocks[q_idx] += dt
                continue
            inst_list = parse_openqasm(f"qubit[{n}] {parsed.reg_name};\n{s}").instructions
            if not inst_list: continue
            inst = inst_list[0]
            dur = profile.gate_time_2q_ns if inst.is_two_qubit else profile.gate_time_1q_ns
            start_t = max(clocks[q] for q in inst.qubits)
            for q in inst.qubits:
                if start_t > clocks[q]: rho = _decohere_idle_window(rho, n, q, start_t - clocks[q], profile, False)
            if inst.op == "h": rho = _depolarize_1q(_apply_1q_unitary(rho, n, inst.qubits[0], H_GATE), n, inst.qubits[0], profile.single_qubit_error)
            elif inst.op == "x": rho = _depolarize_1q(_apply_1q_unitary(rho, n, inst.qubits[0], X_GATE), n, inst.qubits[0], profile.single_qubit_error)
            elif inst.op == "y": rho = _depolarize_1q(_apply_1q_unitary(rho, n, inst.qubits[0], Y_GATE), n, inst.qubits[0], profile.single_qubit_error)
            elif inst.op == "cx" and len(inst.qubits) == 2:
                rho = _depolarize_1q(_depolarize_1q(_apply_cx(rho, n, inst.qubits[0], inst.qubits[1]), n, inst.qubits[0], profile.two_qubit_error * 0.5), n, inst.qubits[1], profile.two_qubit_error * 0.5)
            for q in inst.qubits: clocks[q] = start_t + dur
        end_all = max(clocks) if clocks else 0.0
        for q in range(n): rho = _decohere_idle_window(rho, n, q, end_all - clocks[q], profile, False)
        return None, rho, end_all

    rho_ideal, rho_raw, total_ns = run_pass(False)
    _, rho_sh, _ = run_pass(True)
    f_raw = sum(rho_ideal[i][j] * rho_raw[j][i] for i in range(dim) for j in range(dim)).real
    f_sh = sum(rho_ideal[i][j] * rho_sh[j][i] for i in range(dim) for j in range(dim)).real
    f_raw_pct, f_sh_pct = round(max(0.0, min(100.0, f_raw * 100.0)), 2), round(max(0.0, min(100.0, f_sh * 100.0)), 2)
    return PhysicalFidelityReport(f_raw_pct, f_sh_pct, round(f_sh_pct - f_raw_pct, 2), round(total_ns, 1))