"""SHA3-256 admission certificate generation for qayd-qasm."""
import hashlib
import json
from datetime import datetime, timezone


def _sha3_256(text: str) -> str:
    return hashlib.sha3_256(text.encode("utf-8")).hexdigest()


def generate_admission_certificate(report, profile, original_qasm: str) -> dict:
    """Generate a SHA3-256 admission certificate.

    Args:
        report: OptimizationReport from QAYDQASMCompiler.compile()
        profile: QPUCalibrationProfile used
        original_qasm: original OpenQASM 3.0 string

    Returns:
        dict: certificate with hashes and metadata
    """
    certificate = {
        "tool": "qayd-qasm",
        "version": "0.6.0",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "calibration": {
            "backend_name": profile.backend_name,
            "t1_us": profile.t1_us,
            "t2_us": profile.t2_us,
            "single_qubit_error": profile.single_qubit_error,
            "two_qubit_error": profile.two_qubit_error,
        },
        "calibration_source": report.calibration_source,
        "noise_fingerprint": report.noise_fingerprint,
        "circuit": {
            "original_hash": _sha3_256(original_qasm),
            "shielded_hash": _sha3_256(report.shielded_qasm),
            "num_qubits": report.detected_qubits,
            "entangling_gates": report.entangling_gates,
            "shielded_idle_windows": report.shielded_idle_windows,
            "injected_dd_pulses": report.injected_dd_pulses,
            "dd_scheme": report.dd_scheme,
        },
        "results": {
            "raw_fidelity_pct": report.raw_fidelity_pct,
            "shielded_fidelity_pct": report.shielded_fidelity_pct,
            "net_fidelity_gain_pct": report.net_fidelity_gain_pct,
            "collapse_index_lambda": report.collapse_index_lambda,
            "structural_safety_psi": report.structural_safety_psi,
        },
        "admission": {
            "status": report.admission_status,
            "min_safety_psi": 0.55,
        },
    }

    # Self-hash (certificate integrity)
    cert_json = json.dumps(certificate, sort_keys=True, ensure_ascii=False)
    certificate["certificate_hash"] = _sha3_256(cert_json)

    return certificate


def save_certificate(certificate: dict, path: str) -> None:
    """Save certificate to JSON file."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(certificate, f, indent=2, ensure_ascii=False)

