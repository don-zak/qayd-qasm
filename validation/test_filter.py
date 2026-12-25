import sys
sys.path.insert(0, r"C:\Users\zaksam\Desktop\qayd-qasm-public\src")
from qayd_qasm.calibration import PRESET_PROFILES
from qayd_qasm.filter_function import compute_phase_variance
from scipy.integrate import quad
import math

profile = PRESET_PROFILES["ibm_brisbane_sim"]
dt_ns = 320.0
tau = dt_ns * 1e-9

# Independent numerical integration (scipy.quad)
def integrand(w):
    s_w = profile.noise_psd_amp_hz / w
    f_sq_xy4 = 16.0 * (math.sin(w * tau / 8.0) ** 4) * (math.cos(w * tau / 4.0) ** 2)
    return s_w * f_sq_xy4 / (2.0 * math.pi)

w_min = 2.0 * math.pi * 1e3
w_max = min(2.0 * math.pi * 2e6, (2.5 * math.pi) / tau)

result_quad, error_quad = quad(integrand, w_min, w_max, limit=1000)
result_qayd = compute_phase_variance(dt_ns, profile, "XY4")

rel_error = abs(result_qayd - result_quad) / max(1e-12, result_quad)
print(f"compute_phase_variance (XY4): {result_qayd:.10e}")
print(f"scipy.quad (XY4):              {result_quad:.10e}")
print(f"Relative error:                {rel_error:.6%}")
print(f"PASS" if rel_error < 0.05 else "FAIL")
