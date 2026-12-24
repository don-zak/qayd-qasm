import argparse, hashlib, json, platform, sys, uuid
from datetime import datetime, timezone
from pathlib import Path
from .calibration import PRESET_PROFILES
from .rewriter import QAYDQASMCompiler
from .benchmark import evaluate_benchmark

def get_machine_id() -> str:
    raw = f"{platform.node()}-{platform.machine()}-{uuid.getnode()}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:24]

def main() -> int:
    parser = argparse.ArgumentParser(description="QA(YD+SM) OpenQASM 3.0 Circuit Reviewer & Compiler v0.2.0")
    parser.add_argument("input_file", nargs="?", help="Path to input .qasm file")
    parser.add_argument("-o", "--output", help="Path to write reviewed/shielded .qasm file")
    parser.add_argument("-b", "--backend", default="ibm_brisbane_sim", choices=list(PRESET_PROFILES.keys()))
    parser.add_argument("--machine-id", action="store_true", help="Display hardware fingerprint for Pro licensing")
    parser.add_argument("--export-report", action="store_true", help="Export anonymized benchmark JSON (zero QASM code leaked)")
    args = parser.parse_args()

    if args.machine_id:
        print(f"QA(YD+SM) Hardware Fingerprint: {get_machine_id()}")
        print("Send this ID to contact@zaxam.net to bind your qayd_pro.lic license.")
        return 0

    if not args.input_file:
        parser.print_help()
        return 1

    qasm_path = Path(args.input_file)
    if not qasm_path.exists():
        print(f"Error: File not found -> {qasm_path}", file=sys.stderr)
        return 1

    profile = PRESET_PROFILES[args.backend]
    report = QAYDQASMCompiler(profile=profile).compile(qasm_path.read_text(encoding="utf-8"))
    bench = evaluate_benchmark(report)

    print(f"[QA(YD+SM) v0.2.0] Status: {report.admission_status} | Qubits: {report.detected_qubits} | DD Pulses: {report.injected_dd_pulses}")
    print(f"[QA(YD+SM) v0.2.0] Stability: {report.cgt_stability_index} | Fidelity Gain: +{bench.fidelity_gain_pct}% | Est. Savings: ${bench.net_savings_usd}")

    if args.output:
        Path(args.output).write_text(report.shielded_qasm, encoding="utf-8")

    if args.export_report:
        proof = {
            "tool": "QA(YD+SM) qayd-qasm v0.2.0",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "backend_profile": profile.backend_name,
            "qubits": report.detected_qubits,
            "entangling_depth": report.circuit_depth,
            "dd_scheme": report.dd_scheme,
            "injected_dd_pulses": report.injected_dd_pulses,
            "cgt_stability_index": report.cgt_stability_index,
            "estimated_fidelity_gain_pct": bench.fidelity_gain_pct,
            "estimated_shots_saved_pct": bench.qpu_shots_saved_pct,
            "privacy_guarantee": "Zero QASM source code or proprietary circuit structure included."
        }
        out_json = Path("qayd_benchmark_proof.json")
        out_json.write_text(json.dumps(proof, indent=2), encoding="utf-8")
        print(f"\n[OPT-IN TELEMETRY] Anonymized report saved to: {out_json.resolve()}")
        print("Share this file in GitHub Discussions (don-zak/qayd-qasm) or email contact@zaxam.net for a 6-month Pro Lab reward!")

    return 0

if __name__ == "__main__":
    raise SystemExit(main())