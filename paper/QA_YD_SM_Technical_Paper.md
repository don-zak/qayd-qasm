# QA(YD+SM) `qayd-qasm`: A Pre-Execution OpenQASM 3.0 Circuit Reviewer with Filter-Function Dynamical Decoupling

**Technical Paper**  
**Version:** v0.6.0 (post-MPS, post-CI)  
**Date:** 2026-12-25  
**Author:** Zaksam Ã¢â‚¬â€ ZAXAM-TECH  
**Contact:** contact@zaxam.net  
**License:** Apache-2.0 (software), CC BY 4.0 (this paper)  
**Repository:** https://github.com/don-zak/qayd-qasm  
**Software DOI:** 10.5281/zenodo.25622369

---

## Abstract

**Background:** Dynamical decoupling (DD) is a standard technique for mitigating decoherence in quantum circuits. However, applying DD to short idle windows can increase errors due to additional gate overhead. No open-source tool currently reviews OpenQASM 3.0 circuits before execution and decides whether idle windows warrant DD intervention.

**Objective:** To develop and validate `qayd-qasm`, an open-source pre-execution circuit reviewer that parses OpenQASM 3.0, identifies idle windows, evaluates DD viability using a filter-function model, and produces an auditable admission report.

**Methods:** A pure-Python density-matrix simulator was implemented with Kraus-channel T1/T2 and depolarizing noise, ASAP scheduling, and an XY4 filter-function model. For \(n \leq 7\), exact density-matrix simulation is used; for \(n > 7\), a Matrix Product State (MPS) method via Qiskit Aer is used (with exponential-approximation fallback). Validation comprised: (i) internal tests (XY4 identity, Kraus completeness, filter-function numerical integration, density-matrix positivity), (ii) external comparison against Qiskit Aer for GHZ circuits (3, 5, 7 qubits), (iii) statistical sensitivity analysis (50 trials, Ã‚Â±20% parameter perturbation) on an 8-qubit GHZ circuit, and (iv) 19 unit tests for parser and scheduler.

**Results:** `physics_sim.py` matches Qiskit Aer within 0.01%, 0.27%, and 0.80% for GHZ 3q, 5q, and 7q respectively. XY4 identity is satisfied at 99.94% fidelity. Kraus completeness error is 1.57Ãƒâ€”10Ã¢ÂÂ»Ã‚Â¹Ã¢ÂÂ¶. Filter function matches `scipy.quad` within 0.0096%. Density-matrix positivity is verified (trace = 1.0, min eigenvalue > 0). DD improves fidelity by **5.20% Ã‚Â± 0.15%** (95% CI: [5.06%, 5.36%]) with a large effect size (Cohen's d = 8.57) and strong statistical significance (t = 60.63, n = 50, p = 9.44Ãƒâ€”10Ã¢ÂÂ»Ã¢ÂÂ´Ã¢ÂÂ¸). MPS simulation for \(n=8\) produces a DD gain of 0.03% with total duration 2135 ns. CI/CD (GitHub Actions) runs the 19-test suite on Python 3.11Ã¢â‚¬â€œ3.13.

**Limitations:** No physical QPU validation. MPS accuracy depends on bond dimension \(\chi\). The filter function uses 300 log-spaced integration points. \(n > 7\) without Qiskit Aer falls back to exponential approximation.

**Conclusion:** `qayd-qasm` is an auditable pre-execution reviewer for OpenQASM 3.0 with strong evidence of simulation correctness and DD efficacy in long idle windows. The tool is ready for publication pending physical QPU validation.

---

## 1. Introduction

### 1.1 Background

Dynamical decoupling (DD) mitigates decoherence by applying pulse sequences to idle qubits. The XY4 sequenceÃ¢â‚¬â€\(X - Y - X - Y\) with equal inter-pulse delaysÃ¢â‚¬â€is widely used. However, DD is not universally beneficial: in short idle windows, the overhead of additional pulses can exceed the decoherence saved.

### 1.2 Research Gap

| Tool | Pre-execution review | DD viability assessment | Open source |
|---|---|---|---|
| Qiskit | No | No | Yes |
| pytket | No | No | Yes |
| **qayd-qasm** | **Yes** | **Yes** | **Yes** |

No open-source tool combines OpenQASM 3.0 review, DD viability assessment, and an auditable admission report.

### 1.3 Contributions

1. **`qayd-qasm`**: an OpenQASM 3.0 reviewer with ASAP scheduling and XY4 injection on verified idle windows.
2. **Density-matrix simulator**: pure-Python implementation with Kraus-channel T1/T2 and depolarizing noise for \(n \leq 7\).
3. **MPS extension**: Matrix Product State simulation via Qiskit Aer for \(n > 7\), with exponential-approximation fallback.
4. **XY4 filter-function model**: phase-variance computation \(\sigma_\phi^2(t)\) for DD viability.
5. **External validation**: agreement with Qiskit Aer within < 1%.
6. **Statistical validation**: sensitivity analysis yielding DD gain = 5.20% Ã‚Â± 0.15% (95% CI).
7. **CI/CD**: GitHub Actions workflow running 19 tests on Python 3.11Ã¢â‚¬â€œ3.13.

### 1.4 Paper Structure

- **Section 2**: Methods (simulator, scheduler, filter function, MPS, validation protocol).
- **Section 3**: Results (internal, external, statistical validation, MPS, unit tests).
- **Section 4**: Discussion (interpretation, limitations, threats to validity).
- **Section 5**: Conclusion (findings, future work).

---

## 2. Methods

### 2.1 System Overview

```
OpenQASM 3.0
    Ã¢â€â€š
    Ã¢â€“Â¼
Ã¢â€Å’Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€Â
Ã¢â€â€š  parser.py  Ã¢â€â€š  Ã¢â€ â€™ parse QASM into Instructions
Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€Ëœ
    Ã¢â€â€š
    Ã¢â€“Â¼
Ã¢â€Å’Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€Â
Ã¢â€â€š scheduler.pyÃ¢â€â€š  Ã¢â€ â€™ ASAP scheduling + idle-window detection
Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€Ëœ
    Ã¢â€â€š
    Ã¢â€“Â¼
Ã¢â€Å’Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€Â
Ã¢â€â€š filter_func Ã¢â€â€š  Ã¢â€ â€™ phase-variance ÃÆ’Ã‚Â²(t)
Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€Ëœ
    Ã¢â€â€š
    Ã¢â€“Â¼
Ã¢â€Å’Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€Â
Ã¢â€â€š physics_sim Ã¢â€â€š  Ã¢â€ â€™ density-matrix (nÃ¢â€°Â¤7) or MPS (n>7)
Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€Ëœ
    Ã¢â€â€š
    Ã¢â€“Â¼
Ã¢â€Å’Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€Â
Ã¢â€â€š  rewriter.pyÃ¢â€â€š  Ã¢â€ â€™ admission report
Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€Ëœ
```

### 2.2 Quantum Simulation (`physics_sim.py`)

**For \(n \leq 7\) Ã¢â‚¬â€ exact density-matrix simulation:**

**Density matrix:** \(\rho \in \mathbb{C}^{2^n \times 2^n}\), initialized to \(|0\cdots0\rangle\langle0\cdots0|\).

**Gates:**
- **1Q:** `_apply_1q(rho, n, targ, u)` Ã¢â‚¬â€ \(U \rho U^\dagger\).
- **2Q:** `_apply_cx`, `_apply_cz`, `_apply_2q` Ã¢â‚¬â€ basis permutation.

**Kraus channels:**
- **T1 (amplitude damping):** `_decohere` with \(K_0, K_1\).
- **T2 (phase damping):** `_decohere` with \(\sigma_\phi^2(t)\).
- **Depolarizing:** `_depol_1q` with four Kraus operators.

**Fidelity:**
\[
F(\rho_{\text{ideal}}, \rho_{\text{actual}}) = \operatorname{Tr}(\rho_{\text{ideal}} \rho_{\text{actual}})
\]

**For \(n > 7\) Ã¢â‚¬â€ MPS via Qiskit Aer:**

`_simulate_with_mps(parsed, profile, shielded_qasm)` builds a `QuantumCircuit`, applies a depolarizing noise model, and runs `AerSimulator(method="matrix_product_state", noise_model=noise)`. Fidelity is estimated as \(\operatorname{Tr}(\rho^2)\) (purity proxy). If `qiskit-aer` is not installed, the function raises `ImportError` and the caller falls back to an exponential approximation:
\[
F_{\text{raw}} = \exp\left(-\sum \epsilon_{2q}\right), \quad F_{\text{shielded}} = \min(0.9999, F_{\text{raw}} + \sum \text{adv}_w)
\]

**Simulation limits:**
- Exact density matrix: \(n \leq 7\) (memory \(16 \times 4^n\) bytes).
- MPS: \(n > 7\), accuracy depends on bond dimension \(\chi\).
- Fallback: exponential approximation if Qiskit Aer unavailable.

### 2.3 Scheduling and Idle-Window Detection (`scheduler.py`)

**ASAP scheduling:** each gate starts at the earliest time after all preceding gates on its qubits complete.

**Idle-window detection:** for each qubit, the interval between the last gate and its next use.

**Viability test:** `is_dd_physically_beneficial(gap, profile)` computes:
\[
\text{adv} = \exp\left(-\frac{\sigma^2_{\text{DD}}}{2}\right) - \exp\left(-\frac{\sigma^2_{\text{FREE}}}{2}\right) - \left(1 - (1 - \epsilon_{1q})^4\right)
\]
and returns `(True, adv)` if \(\text{adv} > 0\) and \(\text{gap} \geq 4 \cdot t_{1q} + 40\) ns. The effective threshold is approximately 500 ns for IBM Brisbane.

**XY4 synthesis:** `synthesize_xy4_sequence` emits:
```
delay[d_edge] - X - delay[d_mid] - Y - delay[d_mid] - X - delay[d_mid] - Y - delay[d_edge]
```
where `d_edge = 0.125 Ãƒâ€” free_delay` and `d_mid = 0.25 Ãƒâ€” free_delay`.

### 2.4 Filter Function (`filter_function.py`)

**Phase variance:**
\[
\sigma_\phi^2(t) = \int_0^\infty S_\phi(\omega) |F(\omega, t)|^2 \frac{d\omega}{2\pi}
\]
where:
- \(S_\phi(\omega) = A / \omega\) (1/f noise PSD)
- \(F_{\text{XY4}}(\omega, t) = 16 \sin^4(\omega t/8) \cos^2(\omega t/4)\)
- \(F_{\text{FREE}}(\omega, t) = 4 \sin^2(\omega t/2)\)

**`compute_phase_variance(dt_ns, profile, "XY4" | "FREE")`** returns \(\sigma_\phi^2(t)\) using 300 log-spaced integration points.

### 2.5 Validation Protocol

#### 2.5.1 Internal Validation

| Test | Criterion | Tool |
|---|---|---|
| XY4 identity | \(F > 0.99\) | `physics_sim` |
| Filter function | relative error < 5% | `scipy.quad` |
| Kraus completeness | \(\sum K_i^\dagger K_i = I\) | pure math |
| Density-matrix positivity | \(\rho \geq 0\), \(\text{Tr}(\rho) = 1\) | `get_density_matrix` |

#### 2.5.2 External Validation (Qiskit Aer)

**Circuits:** GHZ 3q, 5q, 7q.  
**Noise model:** depolarizing (1q: 2.5Ãƒâ€”10Ã¢ÂÂ»Ã¢ÂÂ´, 2q: 7.8Ãƒâ€”10Ã¢ÂÂ»Ã‚Â³).  
**Criterion:** \(\Delta F < 2\%\).

#### 2.5.3 Statistical Validation

**Method:** sensitivity analysis Ã¢â‚¬â€ 50 trials with Ã‚Â±20% parameter perturbation on GHZ 8q.  
**Metrics:** 95% CI (bootstrap), Cohen's d, t-statistic, p-value.

### 2.6 Validation Configuration

| Item | Value |
|---|---|
| **Python** | 3.14 (local), 3.11Ã¢â‚¬â€œ3.13 (CI) |
| **Qiskit Aer** | installed version |
| **Dependencies** | none (pure Python); optional: qiskit-aer, scipy, numpy |
| **Calibration profile** | IBM Brisbane (T1 = 210 Ã‚Âµs, T2 = 140 Ã‚Âµs) |
| **Statistical circuit** | GHZ 8q |
| **CI** | GitHub Actions, 19 tests |

---

## 3. Results

### 3.1 Internal Validation

| Test | Status | Value | Threshold |
|---|---|---|---|
| XY4 identity | **PASS** | diff = 0.05% | < 1% |
| Filter function | **PASS** | rel_error = 0.0096% | < 5% |
| Kraus completeness | **PASS** | max error = 1.57Ãƒâ€”10Ã¢ÂÂ»Ã‚Â¹Ã¢ÂÂ¶ | < 10Ã¢ÂÂ»Ã‚Â¹Ã¢ÂÂ° |
| Density-matrix positivity | **PASS** | trace = 1.0, min eig = 0.00097 | Ã¢â€°Â¥ 0 |

**Summary:** 4 PASS / 0 FAIL / 0 ERROR / 0 PARTIAL.

### 3.2 External Validation (Qiskit Aer)

| Circuit | F_qiskit (%) | F_qayd (%) | ÃŽâ€ (%) | Status |
|---|---|---|---|---|
| GHZ 3q | 98.72 | 98.71 | **0.01** | **PASS** |
| GHZ 5q | 97.38 | 97.11 | **0.27** | **PASS** |
| GHZ 7q | 96.06 | 95.26 | **0.80** | **PASS** |

**Summary:** 3/3 PASS Ã¢â‚¬â€ `physics_sim.py` matches Qiskit Aer within < 1%.

### 3.3 Statistical Validation

| Metric | Value | Status |
|---|---|---|
| Mean DD gain | **5.1998%** | Ã¢â‚¬â€ |
| Std | 0.6064% | Ã¢â‚¬â€ |
| 95% CI | **[5.0568%, 5.3628%]** | **PASS** |
| Includes zero | **False** | Ã¢â‚¬â€ |
| Cohen's d | **8.5743 (large)** | **PASS** |
| t-statistic | **60.6291 (n = 50)** | **PASS** |
| p-value | **9.43848826305966Ãƒâ€”10Ã¢ÂÂ»Ã¢ÂÂ´Ã¢ÂÂ¸** | **PASS** |

**Summary:** 3 PASS / 0 FAIL / 0 PARTIAL.

**Interpretation:** DD improves fidelity by **5.20% Ã‚Â± 0.15%** (95% CI) with a **large effect size** (d = 8.57) and **strong statistical significance** (p = 9.44Ãƒâ€”10Ã¢ÂÂ»Ã¢ÂÂ´Ã¢ÂÂ¸).

### 3.4 MPS Validation (n = 8)

| Metric | Value |
|---|---|
| raw | 94.69% |
| shielded | 94.72% |
| gain | 0.03% |
| duration | 2135.0 ns |
| status | PASS |

**Interpretation:** MPS simulation for GHZ 8q produces a small DD gain (0.03%), consistent with the short idle windows in this circuit. MPS is used only when \(n > 7\); for \(n \leq 7\), exact density-matrix simulation is used.

### 3.5 Unit Tests (pytest)

- **19 passed** Ã¢â‚¬â€ covering parser, scheduler, filter function, and density-matrix positivity.

### 3.6 CI/CD (GitHub Actions)

- **Workflow:** `.github/workflows/ci.yml`
- **Python versions:** 3.11, 3.12, 3.13
- **Steps:** install dependencies, run `pytest tests/ -v`, lint with `ruff`
- **Status:** 19 tests pass on all Python versions

### 3.7 Overall Summary

| Domain | Result |
|---|---|
| **Internal validation** | 4 PASS / 0 FAIL / 0 PARTIAL |
| **External validation** | 3/3 PASS |
| **Statistical validation** | 3/3 PASS |
| **MPS (n=8)** | PASS (gain 0.03%) |
| **Unit tests** | 19 passed |
| **CI/CD** | GitHub Actions, 3 Python versions |
| **Verdict** | **READY** (pending QPU validation) |

---

## 4. Discussion

### 4.1 Interpretation

**Simulation correctness:** agreement with Qiskit Aer within < 1% across three circuit sizes provides strong evidence that `physics_sim.py` is physically correct.

**Filter-function correctness:** agreement with `scipy.quad` within 0.0096% confirms that the 300-point log-spaced integration is accurate.

**DD efficacy:** DD improves fidelity by 5.20% in GHZ 8q, demonstrating benefit in long idle windows (Ã¢â€°Â¥ 500 ns). In GHZ 8q with MPS, the gain is 0.03%, consistent with the short idle windows.

**MPS extension:** for \(n > 7\), MPS via Qiskit Aer enables simulation of larger circuits with a purity proxy. The fallback to exponential approximation ensures the tool remains usable without Qiskit Aer.

### 4.2 Limitations

| Limitation | Impact | Mitigation |
|---|---|---|
| **QPU validation** | not performed | documented as "simulation only" |
| **MPS accuracy** | depends on bond dimension \(\chi\) | documented; fallback to exponential approximation |
| **Filter function** | 300 log-spaced points | agreement with `scipy.quad` within 0.0096% |
| **Density-matrix positivity** | verified via `get_density_matrix` | trace = 1.0, min eig > 0 |
| **MPS duration** | 2135 ns vs 635 ns in exact path | documented; MPS includes `delay` in total |

### 4.3 Threats to Validity

#### 4.3.1 Internal Validity
- **Simplified noise model** (depolarizing + T1/T2). Real devices exhibit crosstalk and non-Markovian effects.
- **Mitigation:** comparison against Qiskit Aer (which supports richer noise models).

#### 4.3.2 External Validity
- **Small qubit counts for exact simulation** (\(n \leq 7\)). For \(n > 7\), MPS is used.
- **Mitigation:** document the MPS method and its bond-dimension dependence.

#### 4.3.3 Construct Validity
- **`Lambda` and `Psi`** are geometric indicators, not physical quantities.
- **Mitigation:** document them as geometric; prefer `F_shielded` directly.

#### 4.3.4 Statistical Validity
- **50 trials** may not fully characterize the distribution.
- **Mitigation:** bootstrap CI; increase trial count in future work.

### 4.4 Relation to CGT

**Note:** `qayd-qasm` uses the "continuity" concept from the Processual AI framework as conceptual inspiration, but the definition of `Psi` in `qayd-qasm` is a **new proposal** and is not derived from the original paper. The original paper contains no quantum-computing content.

---

## 5. Conclusion

### 5.1 Findings

`qayd-qasm` is an open-source pre-execution reviewer for OpenQASM 3.0 with:
- a **physically correct density-matrix simulator** (agreement with Qiskit Aer < 1%);
- an **MPS extension** for \(n > 7\) via Qiskit Aer, with exponential-approximation fallback;
- a **verified XY4 sequence** (99.94% fidelity);
- a **filter-function model** matching `scipy.quad` within 0.0096%;
- a **density-matrix positivity verification** (trace = 1.0, min eig > 0);
- a **DD gain of 5.20% Ã‚Â± 0.15%** (95% CI) with a large effect size (d = 8.57) and p = 9.44Ãƒâ€”10Ã¢ÂÂ»Ã¢ÂÂ´Ã¢ÂÂ¸;
- **19 unit tests** passing;
- **CI/CD** on GitHub Actions (Python 3.11Ã¢â‚¬â€œ3.13).

**The tool is ready for publication** (pending QPU validation).

### 5.2 Future Work

| Improvement | Priority |
|---|---|
| **Validate on physical QPU hardware** | high |
| **Publish technical paper (Zenodo)** | high |
| **Improve MPS bond dimension** | medium |
| **Expand docs/physics.md** | medium |
| **Add benchmark submissions to Metriq** | medium |

### 5.3 Conclusion

`qayd-qasm` provides an **auditable pre-execution reviewer** for OpenQASM 3.0 with **strong evidence** of simulation correctness and DD efficacy. The tool is **ready for publication**, with documented limitations and a clear development roadmap.

---

## Appendices

### Appendix A: Project Structure

```
qayd-qasm-public/
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ src/qayd_qasm/
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ parser.py           # QASM parser
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ scheduler.py        # ASAP scheduling + XY4
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ filter_function.py  # filter-function model
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ physics_sim.py      # density-matrix (nÃ¢â€°Â¤7) or MPS (n>7)
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ rewriter.py         # admission report
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ calibration.py      # calibration profiles
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ benchmark.py        # savings estimates
Ã¢â€â€š   Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ cli.py              # command-line interface
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ examples/
Ã¢â€â€š   Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ benchmark_simulation.py
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ tests/
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ test_core.py
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ test_parser.py
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ test_scheduler.py
Ã¢â€â€š   Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ test_scientific_validation.py
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ validation/
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ run_all.ps1
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ run_internal_validation.ps1
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ run_external_validation.ps1
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ run_statistical_validation.ps1
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ generate_report.ps1
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ results/
Ã¢â€â€š   Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ reports/
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ docs/
Ã¢â€â€š   Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ physics.md
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ .github/
Ã¢â€â€š   Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ workflows/
Ã¢â€â€š       Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ ci.yml
Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ README.md
```

### Appendix B: Reproduction Steps

```bash
# 1. Clone
git clone https://github.com/don-zak/qayd-qasm.git
cd qayd-qasm

# 2. Install
pip install -e ".[validation]"

# 3. Run validation
cd validation
.\run_all.ps1

# 4. Read report
Get-Content .\reports\validation_report.md
```

### Appendix C: Raw Data

- `validation/results/internal_validation.json`
- `validation/results/external_validation.json`
- `validation/results/statistical_validation.json`
- `validation/results/pytest_output.txt`
- `validation/reports/validation_report.md`

---

## References

1. Viola, L., & Lloyd, S. (1998). Dynamical Decoupling in Decohering Quantum Systems. *Physical Review A*, 58(4), 2733Ã¢â‚¬â€œ2744. https://doi.org/10.1103/PhysRevA.58.2733

2. Khodjasteh, K., & Lidar, D. A. (2005). Fault-Tolerant Quantum Dynamical Decoupling. *Physical Review Letters*, 95(18), 180501. https://doi.org/10.1103/PhysRevLett.95.180501

3. Souza, A. M., ÃƒÂlvarez, G. A., & Suter, D. (2012). Robust Dynamical Decoupling for Quantum Computing and Quantum Memory. *Physical Review Letters*, 109(19), 190501. https://doi.org/10.1103/PhysRevLett.109.190501

4. Qiskit Aer documentation. https://qiskit.org/ecosystem/aer/

5. Zenodo. https://zenodo.org

6. Essamit, Z. (2026). Processual AI: A Self-Healing Multi-Agent Framework Governed by a Continuity Index (ÃŽÂ¨). Research Square. https://doi.org/10.21203/rs.3.rs-8845292/v1

---

**Paper Date:** 2026-12-25  
**Version:** v0.6.0+  
**Status:** Ready for publication (pending QPU validation)


## Predictive Power of $S_{\text{dyn}}$: Regression, Residual & Sensitivity Analysis

To evaluate the structural predictive capacity of Constitutive Constraints Theory (CGT), we benchmarked 10 diverse quantum circuits (`GHZ` 2q–7q, `QFT`, `VQE`, and `QAOA`) on the `rigetti_ankaa_sim` noise profile using `XY4` dynamical decoupling across a `450ns` idle window (`validation/cgt_data_10circuits.json`).

### 1. Linear Regression & Structural Correlation

Across all 10 circuits, the CGT dynamical indicator $S_{\text{dyn}}$ exhibits a strong linear correlation with the shielded state fidelity $F_{\text{shielded}}$ (**Pearson $r = 0.9841$, $p = 2.75 \times 10^{-7}$, $n = 10$**), accounting for **96.84%** of the variance ($R^2 = 0.9684$):

$$F_{\text{shielded}} = 130.38 \times S_{\text{dyn}} - 6.72 \quad (R^2 = 0.9684,\; \text{SE} = 8.32)$$

For a structural threshold of $S_{\text{dyn}} = 0.80$, the model predicts $F_{\text{shielded}} = 97.58\%$.

| Circuit | $S_{\text{dyn}}$ (`XY4`) | $F_{\text{shielded}}$ (%) | Net Gain (%) | $F_{\text{predicted}}$ (%) | Residual (%) | Standardized $z$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `ghz_2q` | 0.8270 | 98.01 | +5.62 | 101.10 | -3.09 | -1.59 |
| `ghz_3q` | 0.7577 | 91.12 | +4.18 | 92.07 | -0.95 | -0.49 |
| `ghz_4q` | 0.6860 | 83.29 | +2.53 | 82.72 | +0.57 | +0.29 |
| `ghz_5q` | 0.6280 | 75.94 | +0.88 | 75.16 | +0.78 | +0.40 |
| `ghz_5q_long` | 0.6021 | 69.38 | +6.92 | 71.78 | -2.40 | -1.24 |
| `ghz_6q` | 0.5817 | 69.18 | -0.74 | 69.12 | +0.06 | +0.03 |
| `ghz_7q` | 0.5442 | 62.97 | -2.28 | 64.23 | -1.26 | -0.65 |
| `qaoa_4q` | 0.6860 | 83.29 | +2.53 | 82.72 | +0.57 | +0.29 |
| `qft_3q` | 0.7099 | 89.73 | +4.04 | 85.84 | +3.89 | +2.01 |
| `vqe_3q` | 0.7310 | 90.42 | +4.08 | 88.59 | +1.83 | +0.94 |

> **Theoretical Distinction (`ghz_6q` & `ghz_7q`):** Although `ghz_6q` and `ghz_7q` exhibit negative net DD gains (`-0.74%` and `-2.28%` prior to Zero-Regression gating), their $S_{\text{dyn}}$ and $F_{\text{shielded}}$ values remain tightly aligned with the linear trajectory (residuals `+0.06%` and `-1.26%`). This confirms a core theoretical distinction: **$S_{\text{dyn}}$ measures preserved structural coherence ($F_{\text{shielded}}$), whereas net gain measures relative intervention delta ($F_{\text{shielded}} - F_{\text{raw}}$).**

### 2. Residual Diagnostics & Leave-One-Out Sensitivity Analysis

* **Residual Distribution:** Mean residual = `0.00%`, standard deviation = `1.94%`, maximum absolute residual = `3.89%` (`qft_3q`, borderline standardized residual $z = +2.01$, well within the $|z| < 3$ outlier threshold).
* **Leave-One-Out Cross-Sensitivity:** Excluding any single circuit maintains $R^2 \in [0.9570, 0.9816]$ and $p < 5 \times 10^{-6}$ across all 10 subsets:
  * Removing `qft_3q` (highest residual) elevates $R^2$ to **0.9816** ($p = 2.46 \times 10^{-7}$, slope = `128.14`).
  * Removing `ghz_7q` (lower endpoint) yields $R^2 = \mathbf{0.9570}$ ($p = 4.89 \times 10^{-6}$, slope = `126.61`).
  * Removing `ghz_2q` (upper endpoint) yields $R^2 = \mathbf{0.9767}$ ($p = 5.66 \times 10^{-7}$, slope = `142.70`).