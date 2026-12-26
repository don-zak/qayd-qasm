import sys
sys.path.insert(0, r"C:\Users\zaksam\Desktop\qayd-qasm-public\src")
from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.filter_function import compute_phase_variance

profile = PRESET_PROFILES["ibm_brisbane_sim"]
dt_ns = 500.0

for scheme in ["XY4", "XY8", "CPMG", "FREE"]:
    sigma = compute_phase_variance(dt_ns, profile, scheme)
    print(f"{scheme:6s}: sigma² = {sigma:.10e}")
