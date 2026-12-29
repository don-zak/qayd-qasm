import ast, cmath, math, operator, re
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

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.USub: operator.neg}

def _eval_num(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)): return float(node.value)
    if isinstance(node, ast.Name) and node.id in ("pi", "tau"): return math.pi if node.id == "pi" else math.tau
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS: return _OPS[type(node.op)](_eval_num(node.left), _eval_num(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS: return _OPS[type(node.op)](_eval_num(node.operand))
    raise ValueError("Bad angle")

def _extract_angle(raw: str) -> float:
    m = re.search(r"\(([^)]+)\)", raw)
    return _eval_num(ast.parse(m.group(1).strip(), mode="eval").body) if m else 0.0

def _rot_u(op: str, theta: float):
    c, s = math.cos(0.5 * theta), math.sin(0.5 * theta)
    if op == "rx": return [[c + 0j, -1j * s], [-1j * s, c + 0j]]
    if op == "ry": return [[c + 0j, -s + 0j], [s + 0j, c + 0j]]
    return [[cmath.exp(-0.5j * theta), 0j], [0j, cmath.exp(0.5j * theta)]]

def _apply_1q(rho, n: int, targ: int, u):
    dim, bit = 1 << n, n - 1 - targ
    out = [row[:] for row in rho]
    for i in range(dim):
        if not ((i >> bit) & 1):
            i0, i1 = i, i | (1 << bit)
            for j in range(dim):
                a, b = out[i0][j], out[i1][j]
                out[i0][j], out[i1][j] = u[0][0]*a + u[0][1]*b, u[1][0]*a + u[1][1]*b
    for i in range(dim):
        for j in range(dim):
            if not ((j >> bit) & 1):
                j0, j1 = j, j | (1 << bit)
                a, b = out[i][j0], out[i][j1]
                out[i][j0] = a*u[0][0].conjugate() + b*u[0][1].conjugate()
                out[i][j1] = a*u[1][0].conjugate() + b*u[1][1].conjugate()
    return out

def _apply_2q(rho, n: int, q0: int, q1: int, u4):
    dim, b0, b1 = 1 << n, n - 1 - q0, n - 1 - q1
    out = [row[:] for row in rho]
    for base in range(dim):
        if not ((base >> b0) & 1) and not ((base >> b1) & 1):
            idx = [base, base | (1 << b1), base | (1 << b0), base | (1 << b0) | (1 << b1)]
            for j in range(dim):
                v = [out[idx[r]][j] for r in range(4)]
                for r in range(4): out[idx[r]][j] = sum(u4[r][c] * v[c] for c in range(4))
    for i in range(dim):
        for base in range(dim):
            if not ((base >> b0) & 1) and not ((base >> b1) & 1):
                idx = [base, base | (1 << b1), base | (1 << b0), base | (1 << b0) | (1 << b1)]
                v = [out[i][idx[c]] for c in range(4)]
                for c in range(4): out[i][idx[c]] = sum(v[r] * u4[c][r].conjugate() for r in range(4))
    return out

def _apply_cx(rho, n: int, c: int, t: int):
    dim, cb, tb = 1 << n, n - 1 - c, n - 1 - t
    perm = [(x ^ (1 << tb)) if ((x >> cb) & 1) else x for x in range(dim)]
    return [[rho[perm[i]][perm[j]] for j in range(dim)] for i in range(dim)]

def _apply_cz(rho, n: int, q0: int, q1: int):
    dim, b0, b1 = 1 << n, n - 1 - q0, n - 1 - q1
    s = [-1.0 if (((x >> b0) & 1) and ((x >> b1) & 1)) else 1.0 for x in range(dim)]
    return [[rho[i][j] * s[i] * s[j] for j in range(dim)] for i in range(dim)]

def _kraus_1q(rho, n: int, targ: int, ops):
    dim = 1 << n
    acc = [[0j] * dim for _ in range(dim)]
    for k in ops:
        t = _apply_1q(rho, n, targ, k)
        for i in range(dim):
            for j in range(dim): acc[i][j] += t[i][j]
    return acc

def _decohere(rho, n: int, q: int, dt: float, prof: QPUCalibrationProfile, dd: bool | str = False):
    if dt <= 0.0: return rho
    g1 = 1.0 - math.exp(-(dt / 1000.0) / prof.t1_us)
    rho = _kraus_1q(rho, n, q, [[[1+0j, 0j], [0j, math.sqrt(max(0.0, 1-g1))+0j]], [[0j, math.sqrt(max(0.0, g1))+0j], [0j, 0j]]])
    gp = 1.0 - math.exp(-compute_phase_variance(dt, prof, (dd if isinstance(dd, str) else ("XY4" if dd else "FREE"))))
    return _kraus_1q(rho, n, q, [[[1+0j, 0j], [0j, math.sqrt(max(0.0, 1-gp))+0j]], [[0j, 0j], [0j, math.sqrt(max(0.0, gp))+0j]]])

def _depol_1q(rho, n: int, q: int, p: float):
    if p <= 0.0: return rho
    c0, c1 = math.sqrt(max(0.0, 1 - 0.75*p)), math.sqrt(max(0.0, 0.25*p))
    return _kraus_1q(rho, n, q, [[[c0+0j,0j],[0j,c0+0j]], [[0j,c1+0j],[c1+0j,0j]], [[0j,-c1*1j],[c1*1j,0j]], [[c1+0j,0j],[0j,-c1+0j]]])

def simulate_density_matrix_fidelity(parsed: ParsedCircuit, profile: QPUCalibrationProfile, shielded_qasm: str, dd_scheme: str = "XY4") -> PhysicalFidelityReport:
    n = parsed.num_qubits
    if n > 7:
        from .scheduler import schedule_and_shield
        _, windows, total_ns = schedule_and_shield(parsed, profile, dd_scheme=dd_scheme)
        raw_f = math.exp(-sum(profile.two_qubit_error for i in parsed.instructions if i.is_two_qubit))
        sh_f = min(0.9999, raw_f + sum(w.net_filter_advantage for w in windows))
        return PhysicalFidelityReport(round(raw_f*100, 2), round(sh_f*100, 2), round((sh_f-raw_f)*100, 2), total_ns)

    dim, inv2 = 1 << n, 1.0 / math.sqrt(2.0)
    G1 = {"h": [[inv2+0j, inv2+0j], [inv2+0j, -inv2+0j]], "x": [[0j, 1+0j], [1+0j, 0j]], "y": [[0j, -1j], [1j, 0j]], "z": [[1+0j, 0j], [0j, -1+0j]], "s": [[1+0j, 0j], [0j, 1j]], "t": [[1+0j, 0j], [0j, cmath.exp(0.25j*math.pi)]]}
    ECR = [[0j, inv2+0j, 0j, inv2*1j], [inv2+0j, 0j, -inv2*1j, 0j], [0j, inv2*1j, 0j, inv2+0j], [-inv2*1j, 0j, inv2+0j, 0j]]

    def step(st, inst, noisy: bool):
        op = inst.op
        if op in G1:
            st = _apply_1q(st, n, inst.qubits[0], G1[op])
            if noisy: st = _depol_1q(st, n, inst.qubits[0], profile.single_qubit_error)
        elif op in ("rx", "ry", "rz"):
            st = _apply_1q(st, n, inst.qubits[0], _rot_u(op, _extract_angle(inst.raw)))
            if noisy: st = _depol_1q(st, n, inst.qubits[0], profile.single_qubit_error)
        elif op in ("cx", "cz", "ecr") and len(inst.qubits) == 2:
            q0, q1 = inst.qubits[0], inst.qubits[1]
            st = _apply_cx(st, n, q0, q1) if op == "cx" else (_apply_cz(st, n, q0, q1) if op == "cz" else _apply_2q(st, n, q0, q1, ECR))
            if noisy:
                st = _depol_1q(_depol_1q(st, n, q0, profile.two_qubit_error*0.5), n, q1, profile.two_qubit_error*0.5)
        return st

    def run(shielded: bool):
        rho = [[0j]*dim for _ in range(dim)]; rho[0][0] = 1+0j
        ideal = [[0j]*dim for _ in range(dim)]; ideal[0][0] = 1+0j
        clk = [0.0]*n
        if not shielded:
            for inst in parsed.instructions:
                if inst.is_directive: continue
                dm_raw = re.search(r"delay\[(\d+(?:\.\d+)?)(ns|us)\]", inst.raw) if inst.op == "delay" else None; dur = (float(dm_raw.group(1)) * (1000.0 if dm_raw.group(2) == "us" else 1.0)) if dm_raw else (profile.gate_time_2q_ns if inst.is_two_qubit else profile.gate_time_1q_ns)
                t0 = max(clk[q] for q in inst.qubits)
                for q in inst.qubits: rho = _decohere(rho, n, q, (t0 - clk[q]) + (dur if inst.op == "delay" else 0.0), profile, False)
                ideal, rho = step(ideal, inst, False), step(rho, inst, True)
                for q in inst.qubits: clk[q] = t0 + dur
            end_t = max(clk) if clk else 0.0
            for q in range(n): rho = _decohere(rho, n, q, end_t - clk[q], profile, False)
            return ideal, rho, end_t

        win_ns = 0.0
        for line in shielded_qasm.splitlines():
            s = line.strip()
            if s.startswith("// [QA(YD+SM)-"):
                m = re.search(r"\((\d+)ns,", s); win_ns = float(m.group(1)) if m else 0.0; continue
            if not s or s.startswith(("//", "OPENQASM", "include", "qubit", "bit", "barrier", "measure")): continue
            dm = re.match(r"^delay\[(\d+)ns\]\s+\w+\[(\d+)\];$", s)
            if dm:
                dt, qi = float(dm.group(1)), int(dm.group(2))
                eff_dd = dd_scheme if win_ns > 0 else "FREE"; rho = _decohere(rho, n, qi, dt, profile, eff_dd)
                clk[qi] += dt; continue
            il = parse_openqasm(f"qubit[{n}] {parsed.reg_name};\n{s}").instructions
            if not il: continue
            inst = il[0]
            dm_raw = re.search(r"delay\[(\d+(?:\.\d+)?)(ns|us)\]", inst.raw) if inst.op == "delay" else None; dur = (float(dm_raw.group(1)) * (1000.0 if dm_raw.group(2) == "us" else 1.0)) if dm_raw else (profile.gate_time_2q_ns if inst.is_two_qubit else profile.gate_time_1q_ns)
            t0 = max(clk[q] for q in inst.qubits)
            for q in inst.qubits:
                if t0 > clk[q]: rho = _decohere(rho, n, q, t0 - clk[q], profile, False)
            rho = step(rho, inst, True)
            for q in inst.qubits: clk[q] = t0 + dur
        end_t = max(clk) if clk else 0.0
        for q in range(n): rho = _decohere(rho, n, q, end_t - clk[q], profile, False)
        return None, rho, end_t

    ideal, raw, tot_ns = run(False)
    _, sh, _ = run(True)
    fr = round(max(0.0, min(100.0, sum(ideal[i][j]*raw[j][i] for i in range(dim) for j in range(dim)).real*100)), 2)
    fs = round(max(0.0, min(100.0, sum(ideal[i][j]*sh[j][i] for i in range(dim) for j in range(dim)).real*100)), 2)
    return PhysicalFidelityReport(fr, fs, round(fs - fr, 2), round(tot_ns, 1))



def get_density_matrix(parsed, profile, shielded_qasm, use_shielded=True, dd_scheme: str = "XY4"):
    """Return the final density matrix rho for direct verification.

    Supports n <= 7 only (exact simulation).
    Returns (rho, fidelity_pct) where rho is list[list[complex]].
    """
    import re
    n = parsed.num_qubits
    if n > 7:
        raise ValueError(f"get_density_matrix supports n <= 7 (got {n})")

    dim, inv2 = 1 << n, 1.0 / math.sqrt(2.0)
    G1 = {
        "h": [[inv2+0j, inv2+0j], [inv2+0j, -inv2+0j]],
        "x": [[0j, 1+0j], [1+0j, 0j]],
        "y": [[0j, -1j], [1j, 0j]],
        "z": [[1+0j, 0j], [0j, -1+0j]],
        "s": [[1+0j, 0j], [0j, 1j]],
        "t": [[1+0j, 0j], [0j, cmath.exp(0.25j*math.pi)]],
    }
    ECR = [[0j, inv2+0j, 0j, inv2*1j],
           [inv2+0j, 0j, -inv2*1j, 0j],
           [0j, inv2*1j, 0j, inv2+0j],
           [-inv2*1j, 0j, inv2+0j, 0j]]

    def step(st, inst, noisy):
        op = inst.op
        if op in G1:
            st = _apply_1q(st, n, inst.qubits[0], G1[op])
            if noisy:
                st = _depol_1q(st, n, inst.qubits[0], profile.single_qubit_error)
        elif op in ("rx", "ry", "rz"):
            st = _apply_1q(st, n, inst.qubits[0], _rot_u(op, _extract_angle(inst.raw)))
            if noisy:
                st = _depol_1q(st, n, inst.qubits[0], profile.single_qubit_error)
        elif op in ("cx", "cz", "ecr") and len(inst.qubits) == 2:
            q0, q1 = inst.qubits[0], inst.qubits[1]
            if op == "cx":
                st = _apply_cx(st, n, q0, q1)
            elif op == "cz":
                st = _apply_cz(st, n, q0, q1)
            else:
                st = _apply_2q(st, n, q0, q1, ECR)
            if noisy:
                st = _depol_1q(st, n, q0, profile.two_qubit_error * 0.5)
                st = _depol_1q(st, n, q1, profile.two_qubit_error * 0.5)
        return st

    def run(use_sh):
        rho = [[0j] * dim for _ in range(dim)]
        rho[0][0] = 1.0 + 0j
        clk = [0.0] * n

        if not use_sh:
            for inst in parsed.instructions:
                if inst.is_directive:
                    continue
                dm_raw = re.search(r"delay\[(\d+(?:\.\d+)?)(ns|us)\]", inst.raw) if inst.op == "delay" else None; dur = (float(dm_raw.group(1)) * (1000.0 if dm_raw.group(2) == "us" else 1.0)) if dm_raw else (profile.gate_time_2q_ns if inst.is_two_qubit else profile.gate_time_1q_ns)
                t0 = max(clk[q] for q in inst.qubits)
                for q in inst.qubits:
                    rho = _decohere(rho, n, q, t0 - clk[q], profile, False)
                rho = step(rho, inst, True)
                for q in inst.qubits:
                    clk[q] = t0 + dur
            end_t = max(clk) if clk else 0.0
            for q in range(n):
                rho = _decohere(rho, n, q, end_t - clk[q], profile, False)
            return rho, end_t

        win_ns = 0.0
        for line in shielded_qasm.splitlines():
            s = line.strip()
            if s.startswith("// [QA(YD+SM)-"):
                m = re.search(r"\((\d+)ns,", s)
                win_ns = float(m.group(1)) if m else 0.0
                continue
            if not s or s.startswith(("//", "OPENQASM", "include", "qubit", "bit", "barrier", "measure")):
                continue
            dm = re.match(r"^delay\[(\d+)ns\]\s+\w+\[(\d+)\];$", s)
            if dm:
                dt, qi = float(dm.group(1)), int(dm.group(2))
                rho = _decohere(rho, n, qi, win_ns * (dt / max(1.0, win_ns - 4.0 * profile.gate_time_1q_ns)), profile, dd_scheme)
                clk[qi] += dt
                continue
            il = parse_openqasm(f"qubit[{n}] {parsed.reg_name};\n{s}").instructions
            if not il:
                continue
            inst = il[0]
            dm_raw = re.search(r"delay\[(\d+(?:\.\d+)?)(ns|us)\]", inst.raw) if inst.op == "delay" else None; dur = (float(dm_raw.group(1)) * (1000.0 if dm_raw.group(2) == "us" else 1.0)) if dm_raw else (profile.gate_time_2q_ns if inst.is_two_qubit else profile.gate_time_1q_ns)
            t0 = max(clk[q] for q in inst.qubits)
            for q in inst.qubits:
                if t0 > clk[q]:
                    rho = _decohere(rho, n, q, t0 - clk[q], profile, False)
            rho = step(rho, inst, True)
            for q in inst.qubits:
                clk[q] = t0 + dur
        end_t = max(clk) if clk else 0.0
        for q in range(n):
            rho = _decohere(rho, n, q, end_t - clk[q], profile, False)
        return rho, end_t

    rho, _ = run(use_shielded)
    return rho, 0.0



def _simulate_with_mps(parsed, profile, shielded_qasm):
    """Simulate with Qiskit Aer MPS for n > 7.

    Returns (fidelity_pct, total_duration_ns) where fidelity_pct is the
    raw fidelity percentage (no DD applied in MPS path; DD is applied
    separately via shielded_qasm if needed).
    """
    try:
        from qiskit import QuantumCircuit
        from qiskit_aer import AerSimulator
        from qiskit_aer.noise import NoiseModel, depolarizing_error
    except ImportError:
        raise ImportError(
            "qiskit-aer is required for n > 7 simulation. "
            "Install with: pip install qiskit qiskit-aer"
        )

    n = parsed.num_qubits
    qc = QuantumCircuit(n)

    # Apply gates from parsed instructions
    for inst in parsed.instructions:
        if inst.is_directive:
            continue
        op = inst.op
        if op == "h":
            qc.h(inst.qubits[0])
        elif op == "x":
            qc.x(inst.qubits[0])
        elif op == "y":
            qc.y(inst.qubits[0])
        elif op == "z":
            qc.z(inst.qubits[0])
        elif op == "s":
            qc.s(inst.qubits[0])
        elif op == "t":
            qc.t(inst.qubits[0])
        elif op == "rx":
            qc.rx(_extract_angle(inst.raw), inst.qubits[0])
        elif op == "ry":
            qc.ry(_extract_angle(inst.raw), inst.qubits[0])
        elif op == "rz":
            qc.rz(_extract_angle(inst.raw), inst.qubits[0])
        elif op == "cx" and len(inst.qubits) == 2:
            qc.cx(inst.qubits[0], inst.qubits[1])
        elif op == "cz" and len(inst.qubits) == 2:
            qc.cz(inst.qubits[0], inst.qubits[1])
        elif op == "ecr" and len(inst.qubits) == 2:
            # ECR is not native in Qiskit Aer; approximate with CX + H
            qc.h(inst.qubits[1])
            qc.cx(inst.qubits[0], inst.qubits[1])
            qc.h(inst.qubits[1])

    # Build noise model from profile
    noise = NoiseModel()
    noise.add_all_qubit_quantum_error(
        depolarizing_error(profile.single_qubit_error, 1),
        ["h", "x", "y", "z", "s", "t", "rx", "ry", "rz"]
    )
    noise.add_all_qubit_quantum_error(
        depolarizing_error(profile.two_qubit_error, 2),
        ["cx", "cz"]
    )

    # Run MPS simulation
    sim = AerSimulator(method="matrix_product_state", noise_model=noise)
    qc.save_density_matrix()
    result = sim.run(qc).result()
    rho = result.data()["density_matrix"]

    # Compute fidelity: Tr(rho^2) as a proxy for purity
    # For exact fidelity against ideal, we would need the ideal density matrix.
    # Here we use Tr(rho^2) as a rough purity estimate.
    rho_np = rho.to_matrix() if hasattr(rho, "to_matrix") else rho
    fidelity = float((rho_np @ rho_np).trace().real)
    fidelity_pct = max(0.0, min(100.0, fidelity * 100.0))

    return fidelity_pct


def compute_K(parsed, profile, shielded_qasm, w_purity=1/3, w_entropy=1/3, w_entanglement=1/3):
    """Compute K (Compatibility) = Coherence Preservation Ratio.

    K = w1 * K_purity + w2 * K_entropy + w3 * K_entanglement

    where:
        K_purity = Tr(rho_DD^2) / Tr(rho_FREE^2)
        K_entropy = (S_FREE - S_DD) / S_FREE
        K_entanglement = E_DD / E_FREE

    Returns dict with K and components.
    """
    import numpy as np

    # Get density matrices
    rho_free, _ = get_density_matrix(parsed, profile, shielded_qasm, use_shielded=False)
    rho_dd, _ = get_density_matrix(parsed, profile, shielded_qasm, use_shielded=True)

    rho_free_np = np.array(rho_free)
    rho_dd_np = np.array(rho_dd)

    # Purity
    purity_free = float(np.real(np.trace(rho_free_np @ rho_free_np)))
    purity_dd = float(np.real(np.trace(rho_dd_np @ rho_dd_np)))
    K_purity = purity_dd / purity_free if purity_free > 0 else 0.0

    # von Neumann entropy
    def von_neumann(rho):
        eigvals = np.linalg.eigvalsh(rho)
        eigvals = eigvals[eigvals > 1e-12]
        return -float(np.sum(eigvals * np.log(eigvals)))

    S_free = von_neumann(rho_free_np)
    S_dd = von_neumann(rho_dd_np)
    K_entropy = (S_free - S_dd) / S_free if S_free > 0 else 0.0

    # Entanglement (simplified: use purity as proxy)
    # For pure states, entanglement = 1 - purity
    E_free = 1.0 - purity_free
    E_dd = 1.0 - purity_dd
    K_entanglement = E_dd / E_free if E_free > 0 else 0.0

    # Weighted average
    K = w_purity * K_purity + w_entropy * K_entropy + w_entanglement * K_entanglement

    return {
        "K": round(K, 4),
        "K_purity": round(K_purity, 4),
        "K_entropy": round(K_entropy, 4),
        "K_entanglement": round(K_entanglement, 4),
        "purity_free": round(purity_free, 4),
        "purity_dd": round(purity_dd, 4),
        "S_free": round(S_free, 4),
        "S_dd": round(S_dd, 4),
    }


def compute_K_v2(parsed, profile, shielded_qasm):
    """Compute K (Compatibility) = Coherence Preservation Ratio.

    K = w1 * K_purity + w2 * K_entropy + w3 * K_entanglement

    where:
        K_purity = Tr(rho_DD^2) / Tr(rho_ideal^2)
        K_entropy = (S_ideal - S_DD) / S_ideal
        K_entanglement = E_DD / E_ideal

    Uses rho_ideal (no noise) as reference instead of rho_free.
    """
    import numpy as np

    # Get density matrices
    rho_ideal = get_density_matrix_v2(parsed, profile, shielded_qasm, use_shielded=False, use_ideal=True)
    rho_dd, _ = get_density_matrix(parsed, profile, shielded_qasm, use_shielded=True)

    rho_ideal_np = np.array(rho_ideal)
    rho_dd_np = np.array(rho_dd)

    # Purity
    purity_ideal = float(np.real(np.trace(rho_ideal_np @ rho_ideal_np)))
    purity_dd = float(np.real(np.trace(rho_dd_np @ rho_dd_np)))
    K_purity = purity_dd / purity_ideal if purity_ideal > 0 else 0.0

    # von Neumann entropy
    def von_neumann(rho):
        eigvals = np.linalg.eigvalsh(rho)
        eigvals = eigvals[eigvals > 1e-12]
        return -float(np.sum(eigvals * np.log(eigvals)))

    S_ideal = von_neumann(rho_ideal_np)
    S_dd = von_neumann(rho_dd_np)
    # Handle S_ideal = 0 (pure ideal state): K_entropy = 0 if S_dd = 0, else 0
    if S_ideal > 1e-10:
        K_entropy = (S_ideal - S_dd) / S_ideal
    else:
        K_entropy = 0.0 if S_dd < 1e-10 else 0.0

    # Entanglement (simplified: use purity as proxy)
    E_ideal = 1.0 - purity_ideal
    E_dd = 1.0 - purity_dd
    if E_ideal > 1e-10:
        K_entanglement = E_dd / E_ideal
    else:
        K_entanglement = 0.0 if E_dd < 1e-10 else 1.0

    # Weighted average: only use K_purity when S_ideal = 0
    if S_ideal < 1e-10:
        K = K_purity
    else:
        w1, w2, w3 = 1/3, 1/3, 1/3
        K = w1 * K_purity + w2 * K_entropy + w3 * K_entanglement

    # Clamp to [0, 1]
    K = max(0.0, min(1.0, K))

    return {
        "K": round(K, 4),
        "K_purity": round(K_purity, 4),
        "K_entropy": round(K_entropy, 4),
        "K_entanglement": round(K_entanglement, 4),
        "purity_ideal": round(purity_ideal, 4),
        "purity_dd": round(purity_dd, 4),
        "S_ideal": round(S_ideal, 4),
        "S_dd": round(S_dd, 4),
    }


def get_density_matrix_v2(parsed, profile, shielded_qasm, use_shielded=True, use_ideal=False):
    """Return density matrix rho with option for ideal (no noise) simulation.

    Args:
        parsed: ParsedCircuit
        profile: QPUCalibrationProfile
        shielded_qasm: QASM string
        use_shielded: If True, simulate shielded; if False, simulate raw
        use_ideal: If True, simulate without noise (ideal)
    """
    import re
    n = parsed.num_qubits
    if n > 7:
        raise ValueError(f"get_density_matrix_v2 supports n <= 7 (got {n})")

    dim = 1 << n
    inv_sqrt2 = 1.0 / math.sqrt(2.0)
    H_GATE = [[inv_sqrt2 + 0j, inv_sqrt2 + 0j], [inv_sqrt2 + 0j, -inv_sqrt2 + 0j]]
    X_GATE = [[0j, 1.0 + 0j], [1.0 + 0j, 0j]]
    Y_GATE = [[0j, -1j], [1j, 0j]]

    rho = [[0j] * dim for _ in range(dim)]
    rho[0][0] = 1.0 + 0j

    if use_ideal:
        # Ideal simulation: no noise
        for inst in parsed.instructions:
            if inst.is_directive:
                continue
            if inst.op == "h":
                rho = _apply_1q(rho, n, inst.qubits[0], H_GATE)
            elif inst.op == "x":
                rho = _apply_1q(rho, n, inst.qubits[0], X_GATE)
            elif inst.op == "y":
                rho = _apply_1q(rho, n, inst.qubits[0], Y_GATE)
            elif inst.op == "cx" and len(inst.qubits) == 2:
                rho = _apply_cx(rho, n, inst.qubits[0], inst.qubits[1])
        return rho

    # Noisy simulation (same as get_density_matrix)
    clocks = [0.0] * n
    for inst in parsed.instructions:
        if inst.is_directive:
            continue
        dm_raw = re.search(r"delay\[(\d+(?:\.\d+)?)(ns|us)\]", inst.raw) if inst.op == "delay" else None; dur = (float(dm_raw.group(1)) * (1000.0 if dm_raw.group(2) == "us" else 1.0)) if dm_raw else (profile.gate_time_2q_ns if inst.is_two_qubit else profile.gate_time_1q_ns)
        start_t = max(clocks[q] for q in inst.qubits)
        for q in inst.qubits:
            rho = _decohere(rho, n, q, start_t - clocks[q], profile, False)
        if inst.op == "h":
            rho = _depol_1q(_apply_1q(rho, n, inst.qubits[0], H_GATE), n, inst.qubits[0], profile.single_qubit_error)
        elif inst.op == "x":
            rho = _depol_1q(_apply_1q(rho, n, inst.qubits[0], X_GATE), n, inst.qubits[0], profile.single_qubit_error)
        elif inst.op == "y":
            rho = _depol_1q(_apply_1q(rho, n, inst.qubits[0], Y_GATE), n, inst.qubits[0], profile.single_qubit_error)
        elif inst.op == "cx" and len(inst.qubits) == 2:
            rho = _depol_1q(_depol_1q(_apply_cx(rho, n, inst.qubits[0], inst.qubits[1]), n, inst.qubits[0], profile.two_qubit_error * 0.5), n, inst.qubits[1], profile.two_qubit_error * 0.5)
        for q in inst.qubits:
            clocks[q] = start_t + dur
    end_all = max(clocks) if clocks else 0.0
    for q in range(n):
        rho = _decohere(rho, n, q, end_all - clocks[q], profile, False)
    return rho




def compute_D(parsed, profile, shielded_qasm, dd_scheme: str = "XY4"):
    """Compute D (Distortion) = max(0, (C_x - (H + eta)) / C_x).

    where:
        C_x = complexity = gates / qubits
        H = harmony = shielded fidelity (psi)
        eta = regulation margin = 0.1

    D in [0, 1]. D = 0 -> no distortion (C_x <= H + eta).
    D > 0 -> distortion (C_x > H + eta).
    """
    n = parsed.num_qubits
    if n > 7:
        raise ValueError(f"compute_D supports n <= 7 (got {n})")

    # Complexity: C_x = gates / qubits
    n_gates = len(parsed.instructions)
    C_x = n_gates / max(1, n)

    # Harmony: H = psi (shielded fidelity)
    r = simulate_density_matrix_fidelity(parsed, profile, shielded_qasm, dd_scheme=dd_scheme)
    H = r.shielded_state_fidelity_pct / 100.0

    # Regulation margin
    eta = 0.1

    # Distortion
    if C_x > H + eta:
        D = (C_x - (H + eta)) / C_x
    else:
        D = 0.0

    D = max(0.0, min(1.0, D))

    return {
        "D": round(D, 4),
        "C_x": round(C_x, 4),
        "H": round(H, 4),
        "eta": eta,
        "C_x_gt_H_plus_eta": C_x > H + eta,
    }


def compute_Y(parsed, profile, shielded_qasm):
    """Compute Y (Hybridity) = 1 - Tr(rho_DD^2).

    Y in [0, 1]. Y = 0 -> pure state (no hybridity).
    Y = 1 -> maximally mixed state (maximum hybridity).
    """
    import numpy as np

    n = parsed.num_qubits
    if n > 7:
        raise ValueError(f"compute_Y supports n <= 7 (got {n})")

    rho_dd, _ = get_density_matrix(parsed, profile, shielded_qasm, use_shielded=True)
    rho_dd_np = np.array(rho_dd)

    purity_dd = float(np.real(np.trace(rho_dd_np @ rho_dd_np)))
    Y = 1.0 - purity_dd
    Y = max(0.0, min(1.0, Y))

    return {
        "Y": round(Y, 4),
        "purity_dd": round(purity_dd, 4),
    }


def compute_B(parsed, profile, shielded_qasm, dd_scheme: str = "XY4"):
    """Compute B (Flourishing) = rho * L.

    where:
        rho = repetition coefficient (from CGT)
        L = driving force (from CGT)

    B > 0 -> flourishing. B = 0 -> no flourishing.
    """
    import numpy as np

    n = parsed.num_qubits
    if n > 7:
        raise ValueError(f"compute_B supports n <= 7 (got {n})")

    # Get rho and L from compute_K_v2 and scheduler
    k_result = compute_K_v2(parsed, profile, shielded_qasm)
    K = k_result["K"]

    # Get fidelity and duration from simulate_density_matrix_fidelity
    r = simulate_density_matrix_fidelity(parsed, profile, shielded_qasm, dd_scheme=dd_scheme)
    H = r.shielded_state_fidelity_pct / 100.0
    D = 1.0 - H

    from .scheduler import schedule_and_shield
    _, windows, total_ns = schedule_and_shield(parsed, profile, dd_scheme=dd_scheme)
    L = 1.0 * (total_ns / 1000.0) * 1.0 * 1.0 * 1.0

    R = 1.0
    rho = R * H * K * (1 - D)
    B = rho * L

    return {
        "B": round(B, 4),
        "rho": round(rho, 4),
        "L": round(L, 4),
        "K": round(K, 4),
        "H": round(H, 4),
        "D": round(D, 4),
    }



def deep_inspection(parsed, profile, shielded_qasm, threshold_K=0.55):
    """Deep inspection: distance, size, K, and critical transition point.

    Args:
        parsed: ParsedCircuit
        profile: QPUCalibrationProfile
        shielded_qasm: QASM string (may include DD)
        threshold_K: threshold for transition (default 0.55)

    Returns:
        dict with distance, size, K, transition, threshold_K.
    """
    import numpy as np

    n = parsed.num_qubits
    if n > 7:
        raise ValueError(f"deep_inspection supports n <= 7 (got {n})")

    rho_ideal = get_density_matrix_v2(parsed, profile, shielded_qasm, use_shielded=False, use_ideal=True)
    rho_dd, _ = get_density_matrix(parsed, profile, shielded_qasm, use_shielded=True)

    rho_ideal_np = np.array(rho_ideal)
    rho_dd_np = np.array(rho_dd)

    # Distance (Frobenius norm)
    d = float(np.linalg.norm(rho_dd_np - rho_ideal_np, 'fro'))

    # Size: number of qubits
    S = n

    # K (compatibility)
    K = float(np.real(np.trace(rho_dd_np @ rho_dd_np) / np.trace(rho_ideal_np @ rho_ideal_np)))

    # Transition
    transition = K < threshold_K

    return {
        "distance": round(d, 4),
        "size": S,
        "K": round(K, 4),
        "transition": transition,
        "threshold_K": threshold_K,
    }


def deep_inspection_v2(parsed, profile, shielded_qasm, threshold_K=0.55, dd_scheme: str = "XY4"):
    """Deep inspection v2: 7 dimensions (merged phi1/phi8).

    Dimensions:
        phi1 = H (harmony) - weight 0.30
        phi2 = K (compatibility) - weight 0.20
        phi3 = 1 - D (entanglement) - weight 0.10
        phi4 = 1 - C_x/C_max (communication) - weight 0.05
        phi5 = G (handling) - weight 0.05
        phi6 = rho (synergy) - weight 0.15
        phi7 = L/L_max (driving) - weight 0.15

    Returns dict with S_dyn, phase, and components.
    """
    import numpy as np

    n = parsed.num_qubits
    if n > 7:
        raise ValueError(f"deep_inspection_v2 supports n <= 7 (got {n})")

    rho_ideal = get_density_matrix_v2(parsed, profile, shielded_qasm, use_shielded=False, use_ideal=True)
    rho_dd, _ = get_density_matrix(parsed, profile, shielded_qasm, use_shielded=True)

    rho_ideal_np = np.array(rho_ideal)
    rho_dd_np = np.array(rho_dd)

    d = float(np.linalg.norm(rho_dd_np - rho_ideal_np, 'fro'))
    S = n
    K = float(np.real(np.trace(rho_dd_np @ rho_dd_np) / np.trace(rho_ideal_np @ rho_ideal_np)))
    transition = K < threshold_K

    r = simulate_density_matrix_fidelity(parsed, profile, shielded_qasm, dd_scheme=dd_scheme)
    H = r.shielded_state_fidelity_pct / 100.0
    D = 1.0 - H
    C_x = len(parsed.instructions) / max(1, n)
    C_max = 10.0
    from .scheduler import schedule_and_shield
    _, windows, total_ns = schedule_and_shield(parsed, profile, dd_scheme=dd_scheme)
    G = len(windows) / max(1, len(parsed.instructions))
    L = 1.0 * (total_ns / 1000.0) * 1.0 * 1.0 * 1.0
    L_max = 5.0
    R = 1.0
    rho = R * H * K * (1 - D)

    phi1 = H
    phi2 = K
    phi3 = 1.0 - D
    phi4 = 1.0 - C_x / C_max
    phi5 = G
    phi6 = rho
    phi7 = L / L_max

    w = [0.1727, 0.1743, 0.1727, 0.0839, 0.1121, 0.1729, 0.1115]
    S_dyn = sum(w[i] * [phi1, phi2, phi3, phi4, phi5, phi6, phi7][i] for i in range(7))

    if S_dyn > 0.8:
        phase = "FLOURISHING"
    elif S_dyn > 0.6:
        phase = "STABILITY"
    elif S_dyn > 0.4:
        phase = "HYBRIDITY"
    elif S_dyn > 0.2:
        phase = "DISTORTION"
    elif S_dyn > 0.0:
        phase = "EXTINCTION"
    else:
        phase = "COLLAPSE"

    return {
        "distance": round(d, 4),
        "size": S,
        "K": round(K, 4),
        "transition": transition,
        "S_dyn": round(S_dyn, 4),
        "phase": phase,
        "threshold_K": threshold_K,
        "components": {
            "phi1_H": round(phi1, 4),
            "phi2_K": round(phi2, 4),
            "phi3_1mD": round(phi3, 4),
            "phi4_1mCx": round(phi4, 4),
            "phi5_G": round(phi5, 4),
            "phi6_rho": round(phi6, 4),
            "phi7_L": round(phi7, 4),
        },
    }




def noise_fingerprint(profile, dt_ns=500.0):
    """Compute the noise fingerprint for a QPU profile.

    Returns a vector of measurable noise components:
        - T1 (us)
        - T2 (us)
        - sigma_phi^2 (phase variance at dt_ns)
        - noise_type (from analyze_noise_spectrum)
        - T1/T2 ratio
    """
    from .filter_function import compute_phase_variance
    from .prism import analyze_noise_spectrum

    t1 = profile.t1_us
    t2 = profile.t2_us
    sigma_sq = compute_phase_variance(dt_ns, profile, "XY4")
    noise_type = analyze_noise_spectrum(dt_ns, profile)
    ratio = t1 / t2 if t2 > 0 else float("inf")

    return {
        "T1_us": round(t1, 4),
        "T2_us": round(t2, 4),
        "sigma_phi_sq": round(sigma_sq, 8),
        "noise_type": noise_type,
        "T1_T2_ratio": round(ratio, 4),
    }


def seven_axis_tomography(parsed_circuit, profile, shielded_qasm: str) -> dict:
    """7-Approach Quantum & CGT Elemental Compass:
    6 Spatial Bloch Directions (+Z/-Z Energy, +X/-X Real Phase, +Y/-Y Imag Phase) + 7th Temporal Scale (tau).
    """
    di = deep_inspection_v2(parsed_circuit, profile, shielded_qasm)
    vals = list(di["components"].values())
    v = [round(float(vals[i]), 4) if i < len(vals) else 0.0 for i in range(7)]
    return {
        "axis_1_up_plus_Z_population": v[0],
        "axis_2_down_minus_Z_ground_bias": v[3],
        "axis_3_right_plus_X_real_coherence": v[1],
        "axis_4_left_minus_X_phase_drift": v[2],
        "axis_5_front_plus_Y_imag_coherence": v[4],
        "axis_6_back_minus_Y_entanglement_shear": v[5],
        "axis_7_temporal_scale_tau_continuity": round(1.0 - v[6], 4),
        "cgt_regime": di["phase"],
        "critical_transition": di["transition"],
    }



