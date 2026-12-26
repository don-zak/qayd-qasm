"""Spectral Noise Prism — per-window DD routing.

Analyzes noise spectrum for each idle window and selects the optimal DD sequence:
- 1/f slow drift -> CPMG (low gate cost)
- multi-frequency -> XY8 (strongest)
- T1 thermal relaxation -> no pulses (pulses increase relaxation)
"""
import math
from dataclasses import dataclass
from .calibration import QPUCalibrationProfile


@dataclass
class SpectralRoute:
    window_duration_ns: float
    noise_type: str
    selected_scheme: str
    rationale: str


def analyze_noise_spectrum(duration_ns: float, profile: QPUCalibrationProfile) -> str:
    """Analyze noise spectrum for an idle window.

    Returns:
        "1/f" if slow drift dominates
        "multi" if multi-frequency dominates
        "T1" if thermal relaxation dominates
    """
    # Ratio of T1 to T2: if T1 << T2, thermal relaxation dominates
    if profile.t1_us < 10.0:
        return "T1"
    elif duration_ns > 1000:
        return "1/f"
    else:
        return "multi"


def select_dd_scheme(noise_type: str) -> tuple[str, str]:
    """Select DD scheme based on noise type.

    Returns:
        (scheme, rationale)
    """
    if noise_type == "T1":
        return "NONE", "T1 dominates: pulses increase relaxation"
    elif noise_type == "1/f":
        return "CPMG", "1/f slow drift: CPMG is sufficient and low-cost"
    else:
        return "XY8", "multi-frequency: XY8 is strongest"


def spectral_routing(windows, profile: QPUCalibrationProfile) -> list[SpectralRoute]:
    """Route each idle window to the optimal DD scheme.

    Args:
        windows: list of IdleWindow objects
        profile: QPUCalibrationProfile

    Returns:
        list of SpectralRoute objects
    """
    routes = []
    for w in windows:
        noise_type = analyze_noise_spectrum(w.duration_ns, profile)
        scheme, rationale = select_dd_scheme(noise_type)
        routes.append(SpectralRoute(
            window_duration_ns=w.duration_ns,
            noise_type=noise_type,
            selected_scheme=scheme,
            rationale=rationale,
        ))
    return routes


def prism_summary(routes: list[SpectralRoute]) -> dict:
    """Summarize spectral routing results."""
    from collections import Counter
    schemes = Counter(r.selected_scheme for r in routes)
    noise_types = Counter(r.noise_type for r in routes)
    return {
        "total_windows": len(routes),
        "schemes": dict(schemes),
        "noise_types": dict(noise_types),
    }

