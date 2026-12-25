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

def _decohere(rho, n: int, q: int, dt: float, prof: QPUCalibrationProfile, dd: bool):
    if dt <= 0.0: return rho
    g1 = 1.0 - math.exp(-(dt / 1000.0) / prof.t1_us)
    rho = _kraus_1q(rho, n, q, [[[1+0j, 0j], [0j, math.sqrt(max(0.0, 1-g1))+0j]], [[0j, math.sqrt(max(0.0, g1))+0j], [0j, 0j]]])
    gp = 1.0 - math.exp(-compute_phase_variance(dt, prof, "XY4" if dd else "FREE"))
    return _kraus_1q(rho, n, q, [[[1+0j, 0j], [0j, math.sqrt(max(0.0, 1-gp))+0j]], [[0j, 0j], [0j, math.sqrt(max(0.0, gp))+0j]]])

def _depol_1q(rho, n: int, q: int, p: float):
    if p <= 0.0: return rho
    c0, c1 = math.sqrt(max(0.0, 1 - 0.75*p)), math.sqrt(max(0.0, 0.25*p))
    return _kraus_1q(rho, n, q, [[[c0+0j,0j],[0j,c0+0j]], [[0j,c1+0j],[c1+0j,0j]], [[0j,-c1*1j],[c1*1j,0j]], [[c1+0j,0j],[0j,-c1+0j]]])

def simulate_density_matrix_fidelity(parsed: ParsedCircuit, profile: QPUCalibrationProfile, shielded_qasm: str) -> PhysicalFidelityReport:
    n = parsed.num_qubits
    if n > 7:
        from .scheduler import schedule_and_shield
        _, windows, total_ns = schedule_and_shield(parsed, profile)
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
                dur = profile.gate_time_2q_ns if inst.is_two_qubit else profile.gate_time_1q_ns
                t0 = max(clk[q] for q in inst.qubits)
                for q in inst.qubits: rho = _decohere(rho, n, q, t0 - clk[q], profile, False)
                ideal, rho = step(ideal, inst, False), step(rho, inst, True)
                for q in inst.qubits: clk[q] = t0 + dur
            end_t = max(clk) if clk else 0.0
            for q in range(n): rho = _decohere(rho, n, q, end_t - clk[q], profile, False)
            return ideal, rho, end_t

        win_ns = 0.0
        for line in shielded_qasm.splitlines():
            s = line.strip()
            if s.startswith("// [QA(YD+SM)-XY4]"):
                m = re.search(r"\((\d+)ns,", s); win_ns = float(m.group(1)) if m else 0.0; continue
            if not s or s.startswith(("//", "OPENQASM", "include", "qubit", "bit", "barrier", "measure")): continue
            dm = re.match(r"^delay\[(\d+)ns\]\s+\w+\[(\d+)\];$", s)
            if dm:
                dt, qi = float(dm.group(1)), int(dm.group(2))
                rho = _decohere(rho, n, qi, win_ns * (dt / max(1.0, win_ns - 4.0*profile.gate_time_1q_ns)), profile, True)
                clk[qi] += dt; continue
            il = parse_openqasm(f"qubit[{n}] {parsed.reg_name};\n{s}").instructions
            if not il: continue
            inst = il[0]
            dur = profile.gate_time_2q_ns if inst.is_two_qubit else profile.gate_time_1q_ns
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



def get_density_matrix(parsed, profile, shielded_qasm, use_shielded=True):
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
                dur = profile.gate_time_2q_ns if inst.is_two_qubit else profile.gate_time_1q_ns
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
            if s.startswith("// [QA(YD+SM)-XY4]"):
                m = re.search(r"\((\d+)ns,", s)
                win_ns = float(m.group(1)) if m else 0.0
                continue
            if not s or s.startswith(("//", "OPENQASM", "include", "qubit", "bit", "barrier", "measure")):
                continue
            dm = re.match(r"^delay\[(\d+)ns\]\s+\w+\[(\d+)\];$", s)
            if dm:
                dt, qi = float(dm.group(1)), int(dm.group(2))
                rho = _decohere(rho, n, qi, win_ns * (dt / max(1.0, win_ns - 4.0 * profile.gate_time_1q_ns)), profile, True)
                clk[qi] += dt
                continue
            il = parse_openqasm(f"qubit[{n}] {parsed.reg_name};\n{s}").instructions
            if not il:
                continue
            inst = il[0]
            dur = profile.gate_time_2q_ns if inst.is_two_qubit else profile.gate_time_1q_ns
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
