import sys, os
sys.path.insert(0, r"C:\Users\zaksam\Desktop\qayd-qasm-public\src")
from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.parser import parse_openqasm
from qayd_qasm.scheduler import schedule_and_shield, is_dd_physically_beneficial

profile = PRESET_PROFILES["ibm_brisbane_sim"]
qasm = """OPENQASM 3.0;
include "stdgates.inc";
qubit[3] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
"""
parsed = parse_openqasm(qasm)

print("=== is_dd_physically_beneficial ===")
for gap in [35, 100, 200, 335, 500, 1000]:
    print(f"gap={gap}ns -> {is_dd_physically_beneficial(gap, profile)}")

print("\n=== schedule_and_shield ===")
emitted, windows, total = schedule_and_shield(parsed, profile)
print(f"windows: {len(windows)}")
print(f"total: {total}")
print("emitted:")
for line in emitted:
    print(" ", line)

print("\n=== simulate_density_matrix_fidelity ===")
from qayd_qasm.physics_sim import simulate_density_matrix_fidelity
shielded_qasm = "\n".join(emitted)
r = simulate_density_matrix_fidelity(parsed, profile, shielded_qasm)
print(f"raw: {r.raw_state_fidelity_pct}")
print(f"shielded: {r.shielded_state_fidelity_pct}")
print(f"gain: {r.net_fidelity_gain_pct}")
