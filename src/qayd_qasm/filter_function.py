import math
from .calibration import QPUCalibrationProfile

def compute_phase_variance(duration_ns: float, profile: QPUCalibrationProfile, sequence: str = "FREE") -> float:
    """
    يحسب تباين تراكم الطور sigma_phi^2(tau) عبر التكامل العددي:
    sigma_phi^2(tau) = integral_{w_min}^{w_max} S_phi(w) * |F(w, tau)|^2 dw / (2 * pi)
    حيث يركز التكامل على نطاق الضوضاء منخفضة التردد (1/f noise) ضمن عرض نطاق البوابة.
    """
    tau = duration_ns * 1e-9
    if tau <= 0.0:
        return 0.0

    w_min = 2.0 * math.pi * 1e3
    w_max = min(2.0 * math.pi * 2e6, (2.5 * math.pi) / tau)
    if w_max <= w_min:
        w_max = w_min * 10.0

    steps = 300
    log_min = math.log10(w_min)
    log_max = math.log10(w_max)
    d_log = (log_max - log_min) / steps

    integral = 0.0
    seq_upper = sequence.upper()

    for i in range(steps):
        w1 = 10.0 ** (log_min + i * d_log)
        w2 = 10.0 ** (log_min + (i + 1) * d_log)
        w = 0.5 * (w1 + w2)
        dw = w2 - w1

        s_w = profile.noise_psd_amp_hz / w
        if seq_upper == "XY4":
            f_sq = 16.0 * (math.sin(w * tau / 8.0) ** 4) * (math.cos(w * tau / 4.0) ** 2)
        else:
            f_sq = 4.0 * (math.sin(w * tau / 2.0) ** 2)

        integral += s_w * f_sq * dw

    return integral / (2.0 * math.pi)

def is_dd_physically_beneficial(idle_duration_ns: float, profile: QPUCalibrationProfile) -> tuple[bool, float]:
    min_hardware_ns = (4.0 * profile.gate_time_1q_ns) + 40.0
    if idle_duration_ns < min_hardware_ns:
        return False, 0.0

    var_free = compute_phase_variance(idle_duration_ns, profile, "FREE")
    var_xy4 = compute_phase_variance(idle_duration_ns, profile, "XY4")

    coherence_gain = math.exp(-0.5 * var_xy4) - math.exp(-0.5 * var_free)
    gate_infidelity_cost = 1.0 - ((1.0 - profile.single_qubit_error) ** 4)
    net_advantage = coherence_gain - gate_infidelity_cost

    return (net_advantage > 0.0), round(net_advantage, 6)