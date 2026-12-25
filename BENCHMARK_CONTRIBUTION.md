# Community Benchmark Contribution Guide (`v0.5.1`)

Contribute reproducible OpenQASM 3.0 decoherence & dynamical decoupling benchmarks to **QA(YD+SM)** (`qayd-qasm`) and receive a complimentary **6-month Academic License** for `qayd_qasm_pro` (unlimited qubits + asymmetric Uhrig `UDD` sequences + `SHA3-256` execution certificates).

## Supported Gate Set in Exact Density-Matrix Evaluator (`N <= 7`)
* **Single-Qubit Fixed:** `h`, `x`, `y`, `z`, `s`, `t`
* **Single-Qubit Parametric:** `rx(theta)`, `ry(theta)`, `rz(theta)`
* **Two-Qubit Entangling:** `cx`, `cz`, `ecr`

## Submission Workflow
1. Run `python examples/benchmark_simulation.py` or `qayd-qasm your_circuit.qasm --export-report` (exports anonymized metrics without exposing raw QASM source).
2. Open a Pull Request on [`don-zak/qayd-qasm`](https://github.com) or send your JSON benchmark report and `qayd-qasm --machine-id` output to **contact@zaxam.net**.
