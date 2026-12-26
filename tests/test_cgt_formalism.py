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
