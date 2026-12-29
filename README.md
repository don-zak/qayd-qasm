# QA(YD+SM) (`qayd-qasm`)

[![DOI](https://zenodo.org)](https://doi.org)
[![PyPI version](https://shields.io)](https://pypi.org)
[![CI](https://github.com)](https://github.com)

**OpenQASM 3.0 Idle-Window Scheduler, Filter-Function Dynamical Decoupling Pass, and Density-Matrix Evaluator (`v0.6.0`).**

## Scope
Standalone zero-dependency Python package supporting `h`, `x`, `y`, `z`, `s`, `t`, `rx`, `ry`, `rz`, `cx`, `cz`, and `ecr` gates up to 7 qubits in exact Kraus-channel density-matrix evaluation (up to 12 qubits in the Apache-2.0 community core).

* **Documentation & Physics Spec:** [`docs/physics.md`](docs/physics.md)
* **Official Portfolio:** [zaxam.net/qayd-qasm.html](https://zaxam.net)
* **Citation (Zenodo DOI):** `10.5281/zenodo.25642067`
* **Technical Validation Paper:** [paper/QA_YD_SM_Technical_Paper.md](paper/QA_YD_SM_Technical_Paper.md) (Qiskit Aer Î” < 1%, 19 passing tests)

## Pre-Flight Integration

Use `qayd-qasm` before submitting to IBM Quantum, Amazon Braket, or Azure Quantum.

### Why?

Provider built-in validation checks circuit syntax, topology, and gate set. It does **not** assess DD viability. `qayd-qasm` fills this gap by answering: *"Are the idle windows in this circuit worth DD intervention?"*

### Workflow

~~~bash
# 1. Review the circuit (with built-in calibration)
qayd-qasm review circuit.qasm --backend ibm_brisbane_sim

# 2. Generate SHA3-256 admission certificate (for audit/compliance)
qayd-qasm review circuit.qasm --backend ibm_brisbane_sim --certificate admission.json

# 3. If APPROVED_FOR_QPU, submit to your provider
python submit_to_ibm.py
~~~

### Certificate

The `--certificate` flag produces a SHA3-256 admission certificate (`admission.json`) containing:
- Original and shielded circuit hashes
- Calibration profile used
- Fidelity results
- Admission status
- Self-hash for integrity

This certificate is **not** a provider endorsement. It is an **auditable record** that the circuit was reviewed by `qayd-qasm` before submission.

### Integration patterns

- **Qiskit**: run `qayd-qasm` before `backend.run(circuit)`
- **Amazon Braket**: run `qayd-qasm` before `device.run(task)`
- **Azure Quantum**: run `qayd-qasm` before `workspace.submit()`

For a full example, see `examples/preflight_example.py`.

## DD Schemes

Supported DD schemes in Community Edition:

| Scheme | Pulses | Description |
|---|---|---|
| **XY4** | 4 | \(X - Y - X - Y\) with equal delays |
| **XY8** | 8 | \(X - Y - X - Y - Y - X - Y - X\) (stronger than XY4) |
| **CPMG** | 4 | \(X - X - X - X\) (simpler, X-only) |

Use `--dd-scheme XY8` or `--dd-scheme CPMG` to select.

**Example:**
~~~bash
qayd-qasm review circuit.qasm --backend ibm_brisbane_sim --dd-scheme XY8
~~~
* **CGT Formal Logical Validation Paper:** [paper/CGT_Formal_Validation.md](paper/CGT_Formal_Validation.md) (6/6 Axioms & 8/8 Theorems verified)


## DD Effectiveness Depends on Backend

Benchmark comparison on a 2-qubit entangled circuit with a `450ns` idle window (`XY4` scheme):

| Backend | T1 (us) | Net Fidelity Gain (450ns) | Gatekeeper Verdict |
| :--- | :--- | :--- | :--- |
| `rigetti_ankaa_sim` | 45.0 | **+5.62%** | DD Applied (`FLOURISHING`) |
| `ibm_brisbane_sim` | 210.0 | **0.00%** (Bypassed) | Rejected via Zero-Regression Gate (gate error > idle decay) |

> **Optimal DD Window (`rigetti_ankaa_sim`):** Peak gain occurs at **450ns (+5.62%)**, with an effective operating band between **400ns and 600ns**.
