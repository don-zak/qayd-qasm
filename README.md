# QA(YD+SM) (`qayd-qasm`)
**OpenQASM 3.0 Idle-Window Scheduler & Filter-Function Dynamical Decoupling Pass**

Part of the **[ZAXAM-TECH](https://zaxam.net)** independent software portfolio.

> **Maturity & Scope:** Evaluation-ready standalone Python library (`v0.4.0`). Implements ASAP circuit scheduling, numerical filter-function phase-variance integration, explicit `delay` + `XY4` pulse synthesis on verified idle windows, and an exact density-matrix Kraus-channel evaluator ($N \le 7$). Validated in local simulation; not yet validated on physical QPU hardware.

## Quickstart
```bash
pip install qayd-qasm
python examples/benchmark_simulation.py
```

## Public / Private Boundary
* **Community Core (`qayd-qasm`, Apache-2.0):** Open-source ASAP scheduler, filter-function `XY4` pass, and density-matrix evaluator up to **12 qubits**.
* **Restricted Extension (`qayd_qasm_pro`):** Compiled binary extension for >12 qubits, non-uniform Uhrig (`UDD`) sequences, hardware topology mapping, and `SHA3-256` execution certificates. Contact: **contact@zaxam.net**