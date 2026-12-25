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
    parser = argparse.ArgumentParser(description="QA(YD+SM) OpenQASM 3.0 Idle-Window Scheduler & Filter-Function DD Pass v0.4.0")
    parser.add_argument("input_file", nargs="?", help="Path to input .qasm file")
    parser.add_argument("-o", "--output", help="Path to write shielded .qasm file")
    parser.add_argument("-b", "--backend", default="ibm_brisbane_sim", choices=list(PRESET_PROFILES.keys()))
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

    profile = PRESET_PROFILES[args.backend]
    report = QAYDQASMCompiler(profile=profile).compile(qasm_path.read_text(encoding="utf-8"))
    bench = evaluate_benchmark(report)

    print(f"[QA(YD+SM) v0.4.0] Status: {report.admission_status} | Qubits: {report.detected_qubits} | Idle Windows: {report.shielded_idle_windows}")
    print(f"[QA(YD+SM) v0.4.0] Density-Matrix Fidelity: {report.raw_fidelity_pct}% -> {report.shielded_fidelity_pct}% ({report.net_fidelity_gain_pct:+}%) | Shots Saved: {bench.qpu_shots_saved_pct}%")

    if args.output:
        Path(args.output).write_text(report.shielded_qasm, encoding="utf-8")

    if args.export_report:
        proof = {
            "tool": "QA(YD+SM) qayd-qasm v0.4.0",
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