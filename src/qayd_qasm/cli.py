import argparse, sys
from pathlib import Path
from .calibration import PRESET_PROFILES
from .rewriter import QAYDQASMCompiler
from .benchmark import evaluate_benchmark

def main() -> int:
    parser = argparse.ArgumentParser(description="QA(YD+SM) OpenQASM 3.0 Circuit Reviewer & Compiler")
    parser.add_argument("input_file", help="Path to input .qasm file")
    parser.add_argument("-o", "--output", help="Path to write reviewed/shielded .qasm file")
    parser.add_argument("-b", "--backend", default="ibm_brisbane_sim", choices=list(PRESET_PROFILES.keys()))
    args = parser.parse_args()

    qasm_path = Path(args.input_file)
    if not qasm_path.exists():
        print(f"Error: File not found -> {qasm_path}", file=sys.stderr)
        return 1

    compiler = QAYDQASMCompiler(profile=PRESET_PROFILES[args.backend])
    report = compiler.compile(qasm_path.read_text(encoding="utf-8"))
    bench = evaluate_benchmark(report)

    print(f"[QA(YD+SM)] Status: {report.admission_status} | Qubits: {report.detected_qubits} | DD Pulses: {report.injected_dd_pulses}")
    print(f"[QA(YD+SM)] Stability: {report.cgt_stability_index} | Fidelity Gain: +{bench.fidelity_gain_pct}% | Est. Savings: ${bench.net_savings_usd}")

    if args.output:
        Path(args.output).write_text(report.shielded_qasm, encoding="utf-8")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())