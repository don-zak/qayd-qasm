import sys
sys.path.insert(0, r"C:\Users\zaksam\Desktop\qayd-qasm-public\src")
from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.parser import parse_openqasm
from qayd_qasm.physics_sim import get_density_matrix

profile = PRESET_PROFILES["ibm_brisbane_sim"]
qasm = """OPENQASM 3.0;
include "stdgates.inc";
qubit[3] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
"""
parsed = parse_openqasm(qasm)
rho, _ = get_density_matrix(parsed, profile, qasm, use_shielded=False)

trace = sum(rho[i][i].real for i in range(len(rho)))
print(f"Trace: {trace:.10f}")

import numpy as np
rho_np = np.array(rho)
eigenvalues = np.linalg.eigvalsh(rho_np)
print(f"Min eigenvalue: {np.min(eigenvalues):.10f}")
print(f"Max eigenvalue: {np.max(eigenvalues):.10f}")
if abs(trace - 1.0) < 1e-10 and np.min(eigenvalues) >= -1e-10:
    print("PASS")
else:
    print("FAIL")
