import subprocess, sys, pytest
from qayd_qasm import QAYDQASMCompiler, PRESET_PROFILES, compute_phase_variance

def test_filter_function_xy4_suppresses_phase_variance():
    prof = PRESET_PROFILES["rigetti_ankaa_sim"]
    var_free = compute_phase_variance(1200.0, prof, "FREE")
    var_xy4 = compute_phase_variance(1200.0, prof, "XY4")
    assert var_xy4 < var_free

def test_xy4_improves_or_preserves_fidelity():
    prof = PRESET_PROFILES["rigetti_ankaa_sim"]
    qasm = 'OPENQASM 3.0;\ninclude "stdgates.inc";\nqubit[5] q;\nh q[0];\nrx(pi/2) q[4];\ncx q[0], q[1];\ncz q[1], q[2];\necr q[2], q[3];\ncx q[3], q[1];\ncx q[1], q[2];\ncx q[2], q[4];\n'
    rep = QAYDQASMCompiler(prof).compile(qasm)
    assert rep.shielded_fidelity_pct >= rep.raw_fidelity_pct
    assert 0.0 < rep.structural_safety_psi <= 1.0

def test_parametric_and_entangling_gates_supported():
    prof = PRESET_PROFILES["ibm_brisbane_sim"]
    qasm = 'OPENQASM 3.0;\ninclude "stdgates.inc";\nqubit[3] q;\nrx(pi/2) q[0];\nry(pi/4) q[1];\nrz(pi/3) q[2];\ncz q[0], q[1];\necr q[1], q[2];\n'
    rep = QAYDQASMCompiler(prof).compile(qasm)
    assert rep.detected_qubits == 3
    assert rep.entangling_gates == 2

def test_community_qubit_limit_enforced():
    prof = PRESET_PROFILES["ibm_brisbane_sim"]
    qasm_13q = "OPENQASM 3.0;\nqubit[13] q;\nh q[0];\n"
    with pytest.raises(ValueError, match="12 qubits"):
        QAYDQASMCompiler(prof).compile(qasm_13q)

def test_n_greater_than_7_approximation_path():
    prof = PRESET_PROFILES["rigetti_ankaa_sim"]
    qasm_9q = "OPENQASM 3.0;\nqubit[9] q;\nh q[0];\ncx q[0], q[1];\ncx q[1], q[2];\ncx q[2], q[8];\n"
    rep = QAYDQASMCompiler(prof).compile(qasm_9q)
    assert rep.detected_qubits == 9
    assert rep.shielded_fidelity_pct >= rep.raw_fidelity_pct

def test_cli_machine_id_runs():
    res = subprocess.run([sys.executable, "-m", "qayd_qasm.cli", "--machine-id"], capture_output=True, text=True, check=True)
    assert len(res.stdout.strip()) >= 12

