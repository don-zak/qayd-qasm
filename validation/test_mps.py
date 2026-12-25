import sys
sys.path.insert(0, r"C:\Users\zaksam\Desktop\qayd-qasm-public\src")
from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.parser import parse_openqasm
from qayd_qasm.scheduler import schedule_and_shield
from qayd_qasm.physics_sim import simulate_density_matrix_fidelity

profile = PRESET_PROFILES["ibm_brisbane_sim"]
qasm = """OPENQASM 3.0;
include "stdgates.inc";
qubit[8] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
cx q[2], q[3];
cx q[3], q[4];
cx q[4], q[5];
cx q[5], q[6];
cx q[6], q[7];
"""
parsed = parse_openqasm(qasm)
emitted, windows, total = schedule_and_shield(parsed, profile)
shielded_qasm = "\n".join(emitted)
r = simulate_density_matrix_fidelity(parsed, profile, shielded_qasm)
print(f"raw: {r.raw_state_fidelity_pct}%")
print(f"shielded: {r.shielded_state_fidelity_pct}%")
print(f"gain: {r.net_fidelity_gain_pct}%")
print(f"duration: {r.total_duration_ns} ns")
print("PASS" if r.raw_state_fidelity_pct > 0 else "FAIL")
