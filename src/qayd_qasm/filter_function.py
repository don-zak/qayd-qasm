import math
from .calibration import QPUCalibrationProfile

def compute_phase_variance(duration_ns: float, profile: QPUCalibrationProfile, sequence: str = "FREE") -> float:
    tau = duration_ns * 1e-9
    if tau <= 0.0:
        return 0.0

    w_min = 2.0 * math.pi * 1e3
    w_max = min(2.0 * math.pi * 2e6, (2.5 * math.pi) / tau)
    if w_max <= w_min:
        w_max = w_min * 10.0

    steps = 300
    log_min, log_max = math.log10(w_min), math.log10(w_max)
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
        elif seq_upper == "XY8":
            f_sq = 64.0 * (math.sin(w * tau / 16.0) ** 4) * (math.cos(w * tau / 8.0) ** 2) * (math.cos(w * tau / 4.0) ** 2)
        elif seq_upper == "CPMG":
            f_sq = 16.0 * (math.sin(w * tau / 8.0) ** 4)
        elif seq_upper == "UDD":
            t_k = [math.sin(math.pi * k / 10.0) ** 2 for k in range(1, 5)]
            re_f = 1.0 + ((-1) ** 4) * math.cos(w * tau) + sum(2.0 * ((-1) ** k) * math.cos(w * tau * t_k[k - 1]) for k in range(1, 5))
            im_f = ((-1) ** 4) * math.sin(w * tau) + sum(2.0 * ((-1) ** k) * math.sin(w * tau * t_k[k - 1]) for k in range(1, 5))
            f_sq = (re_f ** 2) + (im_f ** 2)
        else:
            f_sq = 4.0 * (math.sin(w * tau / 2.0) ** 2)
        integral += s_w * f_sq * dw

    return integral / (2.0 * math.pi)

def is_dd_physically_beneficial(idle_duration_ns: float, profile: QPUCalibrationProfile, sequence: str = "XY4") -> tuple[bool, float]:
    seq_upper = (sequence or "XY4").upper()
    if seq_upper == "NONE":
        return False, 0.0

    n_pulses = 8.0 if seq_upper == "XY8" else 4.0
    min_hardware_ns = (n_pulses * profile.gate_time_1q_ns) + 40.0
    if idle_duration_ns < min_hardware_ns:
        return False, 0.0

    var_free = compute_phase_variance(idle_duration_ns, profile, "FREE")
    var_dd = compute_phase_variance(idle_duration_ns, profile, seq_upper)
    coherence_gain = math.exp(-0.5 * var_dd) - math.exp(-0.5 * var_free)
    gate_infidelity_cost = 1.0 - ((1.0 - profile.single_qubit_error) ** n_pulses)
    net_advantage = coherence_gain - gate_infidelity_cost
    return (net_advantage > 0.0), round(net_advantage, 6)
