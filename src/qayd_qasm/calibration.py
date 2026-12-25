from dataclasses import dataclass

@dataclass(frozen=True)
class QPUCalibrationProfile:
    backend_name: str
    t1_us: float
    t2_us: float
    single_qubit_error: float
    two_qubit_error: float
    gate_time_1q_ns: float = 35.0
    gate_time_2q_ns: float = 300.0
    noise_psd_amp_hz: float = 3.5e4  # سعة طيف الضوضاء منخفضة التردد S_phi(w) = A / w

PRESET_PROFILES = {
    "ibm_brisbane_sim": QPUCalibrationProfile("ibm_brisbane_sim", 210.0, 140.0, 2.5e-4, 7.8e-3, 35.0, 300.0, 2.8e4),
    "rigetti_ankaa_sim": QPUCalibrationProfile("rigetti_ankaa_sim", 45.0, 32.0, 8.0e-4, 1.5e-2, 40.0, 280.0, 8.5e4),
    "ideal_fault_tolerant": QPUCalibrationProfile("ideal_fault_tolerant", 5000.0, 4000.0, 1e-6, 1e-5, 20.0, 100.0, 1.0e2),
}