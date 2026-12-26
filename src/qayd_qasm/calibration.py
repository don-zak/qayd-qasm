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
    noise_psd_amp_hz: float = 0.08

PRESET_PROFILES = {
    "ibm_brisbane_sim": QPUCalibrationProfile("ibm_brisbane_sim", 210.0, 140.0, 2.5e-4, 7.8e-3, 35.0, 300.0, 0.0028),
    "rigetti_ankaa_sim": QPUCalibrationProfile("rigetti_ankaa_sim", 45.0, 32.0, 8.0e-4, 1.5e-2, 40.0, 280.0, 0.35),
    "ideal_fault_tolerant": QPUCalibrationProfile("ideal_fault_tolerant", 5000.0, 4000.0, 1e-6, 1e-5, 20.0, 100.0, 0.0001),
}

import json
from pathlib import Path

def load_snapshot(path: str) -> QPUCalibrationProfile:
    """Load a calibration profile from a JSON snapshot.

    Expected JSON format:
    {
        "backend_name": "ibm_brisbane",
        "t1_us": 210.0,
        "t2_us": 140.0,
        "single_qubit_error": 0.00025,
        "two_qubit_error": 0.0078,
        "gate_time_1q_ns": 35.0,
        "gate_time_2q_ns": 300.0
    }
    """
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    return QPUCalibrationProfile(
        backend_name=data.get("backend_name", "snapshot"),
        t1_us=float(data["t1_us"]),
        t2_us=float(data["t2_us"]),
        single_qubit_error=float(data["single_qubit_error"]),
        two_qubit_error=float(data["two_qubit_error"]),
        gate_time_1q_ns=float(data.get("gate_time_1q_ns", 35.0)),
        gate_time_2q_ns=float(data.get("gate_time_2q_ns", 300.0)),
    )

