# Community Benchmark Sharing & Pro License Reward Program

**QA(YD+SM)** operates 100% offline with **zero automatic telemetry**. Your quantum circuits never leave your machine.

However, empirical benchmark comparisons across diverse circuits and QPU backends help validate noise-suppression performance for the broader research community.

## How to Share an Optional Comparison Report (Privacy-Preserving)
1. Run the compiler with the `--export-report` flag:
   ```bash
   qayd-qasm your_circuit.qasm --export-report
   ```
2. Inspect the generated **`qayd_benchmark_proof.json`** file. It contains **only** aggregate numerical metrics (qubit count, entangling depth, injected DD pulses, stability index, and estimated shot savings)—**zero OpenQASM source code**.
3. Submit your report via:
   * **GitHub Discussions / Issues:** Open a post in the `Benchmarks & Hardware Runs` category on `don-zak/qayd-qasm`.
   * **Direct Email:** Send to `contact@zaxam.net`.

## Researcher Reward
Contributors who share verified comparison reports from physical QPU runs (e.g., IBM Quantum Open Plan) receive a complimentary **6-month Academic Pro License (`qayd_qasm_pro`)** bound to their hardware fingerprint (`qayd-qasm --machine-id`).