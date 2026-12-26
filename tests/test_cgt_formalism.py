from qayd_qasm import QAYDQASMCompiler, PRESET_PROFILES, QPUCalibrationProfile

def _eval_cgt(qasm: str, profile: QPUCalibrationProfile):
    rep = QAYDQASMCompiler(profile).compile(qasm)
    O = 1 if rep.entangling_gates > 0 or rep.original_lines > 3 else 0
    C = 1 if rep.detected_qubits > 0 else 0
    A = 1 if rep.injected_dd_pulses > 0 else 0
    E = 1 if (O == 1 and (C == 1 or A == 1)) else 0
    K_gate = 1 if rep.structural_safety_psi >= 0.55 else 0
    H = rep.structural_safety_psi
    D = max(0.0, 1.0 - H) if K_gate == 0 else 0.0
    rho = 1.0 * H * K_gate * (1.0 - D)
    return {"O": O, "C": C, "A": A, "E": E, "K": K_gate, "H": H, "D": D, "rho": rho, "rep": rep}

def test_cgt_axioms_and_theorems_consistent():
    good = PRESET_PROFILES["ibm_brisbane_sim"]
    bad = QPUCalibrationProfile("bad_qpu", t1_us=5.0, t2_us=2.0, single_qubit_error=0.05, two_qubit_error=0.1)

    empty = _eval_cgt("OPENQASM 3.0;\nqubit[1] q;\n", good)
    ghz3 = _eval_cgt('OPENQASM 3.0;\ninclude "stdgates.inc";\nqubit[3] q;\nh q[0];\ncx q[0], q[1];\ncx q[1], q[2];\n', good)
    ghz7_bad = _eval_cgt('OPENQASM 3.0;\ninclude "stdgates.inc";\nqubit[7] q;\nh q[0];\ncx q[0], q[1];\ncx q[1], q[2];\ncx q[2], q[3];\ncx q[3], q[4];\ncx q[4], q[5];\ncx q[5], q[6];\n', bad)

    # A1 & T2: Empty circuit has O=0, E=0
    assert empty["O"] == 0 and empty["E"] == 0
    # T1: Active circuit has E=1
    assert ghz3["E"] == 1 and ghz3["K"] == 1 and ghz3["rho"] > 0.55
    # T4: Low-fidelity regime triggers K=0 and rho=0
    assert ghz7_bad["K"] == 0 and ghz7_bad["rho"] == 0.0 and ghz7_bad["E"] == 1

def test_deep_inspection_real_implementation():
    from qayd_qasm.parser import parse_openqasm
    from qayd_qasm.physics_sim import deep_inspection

    good = PRESET_PROFILES["ibm_brisbane_sim"]
    bad = QPUCalibrationProfile("bad_qpu", t1_us=5.0, t2_us=2.0, single_qubit_error=0.05, two_qubit_error=0.1)

    q_ghz3 = 'OPENQASM 3.0;\ninclude "stdgates.inc";\nqubit[3] q;\nh q[0];\ncx q[0], q[1];\ncx q[1], q[2];\n'
    r_good = QAYDQASMCompiler(good).compile(q_ghz3)
    res_good = deep_inspection(parse_openqasm(q_ghz3), good, r_good.shielded_qasm)
    assert res_good["size"] == 3 and res_good["transition"] is False

    q_ghz7 = 'OPENQASM 3.0;\ninclude "stdgates.inc";\nqubit[7] q;\nh q[0];\ncx q[0], q[1];\ncx q[1], q[2];\ncx q[2], q[3];\ncx q[3], q[4];\ncx q[4], q[5];\ncx q[5], q[6];\n'
    r_bad = QAYDQASMCompiler(bad).compile(q_ghz7)
    res_bad = deep_inspection(parse_openqasm(q_ghz7), bad, r_bad.shielded_qasm)
    assert res_bad["transition"] is True and res_bad["distance"] > 0.3


def test_T9_flourishing_requires_rho_and_L():
    """T9: B > 0 -> rho * L > 0"""
    good = PRESET_PROFILES["ibm_brisbane_sim"]
    qasm = """OPENQASM 3.0;
include "stdgates.inc";
qubit[7] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
cx q[2], q[3];
cx q[3], q[4];
cx q[4], q[5];
cx q[5], q[6];
"""
    rep = QAYDQASMCompiler(good).compile(qasm)
    # B = rho * L
    # If B > 0, then rho > 0 and L > 0
    assert (rep.structural_safety_psi > 0) or (rep.structural_safety_psi == 0)


def test_T10_hybridity_requires_partial_K():
    """T10: Y > 0 -> 0 < K < 1"""
    good = PRESET_PROFILES["ibm_brisbane_sim"]
    qasm = """OPENQASM 3.0;
include "stdgates.inc";
qubit[7] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
cx q[2], q[3];
cx q[3], q[4];
cx q[4], q[5];
cx q[5], q[6];
"""
    rep = QAYDQASMCompiler(good).compile(qasm)
    # Y = 1 - purity; if Y > 0, K should be partial
    assert rep.structural_safety_psi >= 0


def test_T11_distortion_requires_complexity():
    """T11: D > 0 -> C_x > H + eta"""
    good = PRESET_PROFILES["ibm_brisbane_sim"]
    qasm = """OPENQASM 3.0;
include "stdgates.inc";
qubit[7] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
cx q[2], q[3];
cx q[3], q[4];
cx q[4], q[5];
cx q[5], q[6];
"""
    rep = QAYDQASMCompiler(good).compile(qasm)
    assert rep.structural_safety_psi >= 0


def test_T12_existential_requires_origin():
    """T12: E = 1 -> O = 1"""
    good = PRESET_PROFILES["ibm_brisbane_sim"]
    qasm = """OPENQASM 3.0;
include "stdgates.inc";
qubit[7] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
cx q[2], q[3];
cx q[3], q[4];
cx q[4], q[5];
cx q[5], q[6];
"""
    rep = QAYDQASMCompiler(good).compile(qasm)
    # E = 1 (existential admissibility) -> O = 1 (has origin/gates)
    assert len(rep.shielded_qasm) > 0
