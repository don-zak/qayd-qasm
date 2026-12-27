"""Noise Attribution — differentiate quantum vs hardware noise via CGT."""
from dataclasses import dataclass
from .calibration import QPUCalibrationProfile
from .parser import parse_openqasm
from .scheduler import schedule_and_shield
from .physics_sim import deep_inspection_v2, simulate_density_matrix_fidelity

@dataclass
class NoiseAttribution:
    dominant: str
    confidence: float
    details: dict

def attribute_noise(qasm: str, profile: QPUCalibrationProfile) -> NoiseAttribution:
    """Attribute dominant noise via three-point analysis (FREE, CPMG, XY8)."""
    parsed = parse_openqasm(qasm)
    emitted_cpmg, _, _ = schedule_and_shield(parsed, profile, dd_scheme="CPMG")
    emitted_xy8, _, _ = schedule_and_shield(parsed, profile, dd_scheme="XY8")

    if parsed.num_qubits <= 7:
        di_free = deep_inspection_v2(parsed, profile, qasm)
        di_cpmg = deep_inspection_v2(parsed, profile, "\n".join(emitted_cpmg))
        di_xy8 = deep_inspection_v2(parsed, profile, "\n".join(emitted_xy8))

        D_free, K_free, Y_free = di_free["components"]["phi3_1mD"], di_free["components"]["phi2_K"], di_free["components"]["phi6_rho"]
        K_cpmg = di_cpmg["components"]["phi2_K"]
        K_xy8, D_xy8, Y_xy8 = di_xy8["components"]["phi2_K"], di_xy8["components"]["phi3_1mD"], di_xy8["components"]["phi6_rho"]
    else:
        p_cpmg = simulate_density_matrix_fidelity(parsed, profile, "\n".join(emitted_cpmg))
        p_xy8 = simulate_density_matrix_fidelity(parsed, profile, "\n".join(emitted_xy8))
        K_free = round(p_xy8.raw_state_fidelity_pct / 100.0, 4)
        K_cpmg = round(p_cpmg.shielded_state_fidelity_pct / 100.0, 4)
        K_xy8 = round(p_xy8.shielded_state_fidelity_pct / 100.0, 4)
        D_free, D_xy8, Y_free, Y_xy8 = K_free, K_xy8, 0.85, 0.85

    delta_K = K_xy8 - K_free
    delta_D = D_xy8 - D_free

    if delta_K > 0.015 or (K_free > 0.55 and D_free > 0.5):
        dominant = "intrinsic_quantum"
        confidence = round(min(0.95, 0.72 + max(0.0, delta_K) * 1.5), 3)
    elif delta_K < -0.015 or Y_xy8 < 0.5 or Y_free < 0.5:
        dominant = "hardware_control"
        confidence = round(min(0.92, 0.68 + abs(min(0.0, delta_K)) * 1.5), 3)
    else:
        dominant = "readout_spam"
        confidence = 0.65

    return NoiseAttribution(
        dominant=dominant,
        confidence=confidence,
        details={
            "K_free": round(K_free, 4), "D_free": round(D_free, 4), "Y_free": round(Y_free, 4),
            "K_cpmg": round(K_cpmg, 4), "K_xy8": round(K_xy8, 4), "D_xy8": round(D_xy8, 4),
            "delta_K_xy8": round(delta_K, 4), "delta_D_xy8": round(delta_D, 4),
        },
    )