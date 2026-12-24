# QA(YD+SM) (`qayd-qasm`)
**Pre-Execution Quantum Circuit Reviewer & Hydrodynamic Phase-Tube Compiler for OpenQASM 3.0**

Part of the **[ZAXAM-TECH](https://zaxam.net)** independent software portfolio — bridging runtime governance (**Maestro**) with quantum calibration workflows (**SIMQAN**).

> **Maturity Status:** Evaluation-ready standalone runtime with reproducible Monte Carlo noise-suppression benchmarks. Validated in local simulation and calibration profiles; not yet validated on physical QPU hardware.

## Quickstart
```bash
pip install git+https://github.com/don-zak/qayd-qasm.git
python examples/benchmark_simulation.py
```

## Public / Private Boundary
* **Public Community Core (`qayd-qasm`, Apache-2.0):** Open-source circuit reviewer and `XY4` compiler up to **12 qubits**.
* **Restricted Pro Module (`qayd_qasm_pro`):** Compiled binary module for >12 qubits, topology-aware qubit mapping, `UDD` sequences, and `SHA3-256` execution audit certificates. Contact: **contact@zaxam.net**