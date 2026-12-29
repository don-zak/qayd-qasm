from .threshold_monitor import evaluate_quantum_thresholds
import argparse, hashlib, json, platform, sys, uuid
from datetime import datetime, timezone
from pathlib import Path
from .calibration import PRESET_PROFILES
from . import __version__
from .rewriter import QAYDQASMCompiler
from .benchmark import evaluate_benchmark

def get_machine_id() -> str:
    raw = f"{platform.node()}-{platform.machine()}-{uuid.getnode()}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:24]

def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "studio":
        from .studio import launch_studio
        launch_studio()
        return 0
    parser = argparse.ArgumentParser(description="QA(YD+SM) OpenQASM 3.0 Idle-Window Scheduler & Filter-Function DD Pass v0.6.0")
    parser.add_argument("input_file", nargs="?", help="Path to input .qasm file")
    parser.add_argument("-o", "--output", help="Path to write shielded .qasm file")
    parser.add_argument("-b", "--backend", default="ibm_brisbane_sim", choices=list(PRESET_PROFILES.keys()))
    parser.add_argument("--dd-scheme", default="XY4", choices=["none", "XY4", "XY8", "CPMG", "UDD"], help="Dynamical decoupling sequence")
    parser.add_argument("--calibration-source", default="builtin", choices=["builtin", "snapshot"], help="Calibration source")
    parser.add_argument("--snapshot-path", help="Path to calibration snapshot JSON (required if --calibration-source snapshot)")
    parser.add_argument("--certificate", help="Path to write SHA3-256 admission certificate JSON")
    parser.add_argument("--deep", action="store_true", help="Run deep inspection (distance, size, K, S_dyn, phase, transition)")
    parser.add_argument("--attribute", action="store_true", help="Run 3-point CGT noise attribution (FREE vs CPMG vs XY8)")
    parser.add_argument("--prism", action="store_true", help="Display per-window spectral noise prism routing")
    parser.add_argument("--machine-id", action="store_true", help="Display hardware fingerprint for Pro licensing")
    parser.add_argument("--export-report", action="store_true", help="Export anonymized benchmark JSON")
    args = parser.parse_args()

    if args.machine_id:
        print(f"QA(YD+SM) Hardware Fingerprint: {get_machine_id()}")
        return 0

    if not args.input_file:
        parser.print_help()
        return 1

    qasm_path = Path(args.input_file)
    if not qasm_path.exists():
        print(f"Error: File not found -> {qasm_path}", file=sys.stderr)
        return 1

    if args.calibration_source == "snapshot":
        if not args.snapshot_path:
            print("Error: --snapshot-path is required when --calibration-source snapshot", file=sys.stderr)
            return 1
        from .calibration import load_snapshot
        profile = load_snapshot(args.snapshot_path)
    else:
        profile = PRESET_PROFILES[args.backend]
    compiler = QAYDQASMCompiler(profile=profile, dd_scheme=args.dd_scheme, calibration_source=args.calibration_source)
    qasm_text = qasm_path.read_text(encoding="utf-8")
    report = compiler.compile(qasm_text)
    bench = evaluate_benchmark(report)

    print(f"[QA(YD+SM) v0.6.0] Status: {report.admission_status} | Qubits: {report.detected_qubits} | Idle Windows: {report.shielded_idle_windows}")
    print(f"[QA(YD+SM) v0.6.0] Density-Matrix Fidelity: {report.raw_fidelity_pct}% -> {report.shielded_fidelity_pct}% ({report.net_fidelity_gain_pct:+}%) | Shots Saved: {bench.qpu_shots_saved_pct}%")

    if args.output:
        Path(args.output).write_text(report.shielded_qasm, encoding="utf-8")

    if args.deep:
        from .physics_sim import deep_inspection_v2
        from .parser import parse_openqasm
        parsed = parse_openqasm(qasm_text)
        di = deep_inspection_v2(parsed, profile, report.shielded_qasm)
        print(f"\n[Deep Inspection]")
        print(f"  distance: {di['distance']}")
        print(f"  size: {di['size']}")
        print(f"  K: {di['K']}")
        print(f"  S_dyn: {di['S_dyn']}")
        print(f"  phase: {di['phase']}")
        print(f"  transition: {di['transition']}")
        print(f"  threshold_K: {di['threshold_K']}")

    if args.prism:
        from .parser import parse_openqasm
        from .scheduler import schedule_and_shield
        from .prism import spectral_routing, prism_summary
        parsed_p = parse_openqasm(qasm_text)
        _, win_p, _ = schedule_and_shield(parsed_p, profile, dd_scheme=args.dd_scheme)
        routes = spectral_routing(win_p, profile)
        print(f"\n[Spectral Prism] {prism_summary(routes)}")

    if args.deep:
        tm = evaluate_quantum_thresholds(qasm_text, profile, sequence=args.dd_scheme)
        print(f"  state_purity_Tr_rho2: {tm.state_purity_tr_rho2}")
        print(f"  l1_coherence_norm: {tm.l1_coherence}")
        print(f"  linear_entropy: {tm.linear_entropy}")
        print(f"  threshold_breach: {tm.breach_detected} (step={tm.breach_step}, time_ns={tm.breach_time_ns})")

    if args.attribute:
        from .noise_attribution import attribute_noise
        attr = attribute_noise(qasm_text, profile)
        print(f"\n[Noise Attribution] Dominant: {attr.dominant} (confidence={attr.confidence}) | details={attr.details}")

    if args.certificate:
        from .certificate import generate_admission_certificate, save_certificate
        cert = generate_admission_certificate(report, profile, qasm_text)
        save_certificate(cert, args.certificate)
        print(f"\n[Certificate] SHA3-256 admission certificate saved to: {args.certificate}")
        print(f"[Certificate] certificate_hash: {cert['certificate_hash']}")

    if args.export_report:
        proof = {
            "tool": "QA(YD+SM) qayd-qasm v0.6.0",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "backend_profile": profile.backend_name,
            "qubits": report.detected_qubits,
            "entangling_gates": report.entangling_gates,
            "shielded_idle_windows": report.shielded_idle_windows,
            "raw_state_fidelity_pct": report.raw_fidelity_pct,
            "shielded_state_fidelity_pct": report.shielded_fidelity_pct,
            "net_fidelity_gain_pct": report.net_fidelity_gain_pct,
            "statistical_shots_saved_pct": bench.qpu_shots_saved_pct,
            "privacy_guarantee": "Zero QASM source code included."
        }
        Path("qayd_benchmark_proof.json").write_text(json.dumps(proof, indent=2), encoding="utf-8")
        print("[OPT-IN TELEMETRY] Anonymized report saved to: qayd_benchmark_proof.json")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())







