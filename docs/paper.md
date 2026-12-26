
# QA(YD+SM) `qayd-qasm`: A Pre-Execution OpenQASM 3.0 Circuit Reviewer with Filter-Function Dynamical Decoupling

**Technical Paper**  
**Version:** v0.5.1+ (post-MPS, post-CI, post-XY8/CPMG, post-snapshot, post-certificate)  
**Date:** 2026-12-26  
**Author:** Zaksam — ZAXAM-TECH  
**Contact:** contact@zaxam.net  
**License:** Apache-2.0 (software), CC BY 4.0 (this paper)  
**Repository:** https://github.com/don-zak/qayd-qasm  
**Software DOI:** 10.5281/zenodo.25622369

---

## Abstract

**Background:** Dynamical decoupling (DD) mitigates decoherence by applying pulse sequences to idle qubits. However, DD is not universally beneficial: in short idle windows, the overhead of additional pulses can exceed the decoherence saved. No open-source tool currently reviews OpenQASM 3.0 circuits before execution and decides whether idle windows warrant DD intervention.

**Objective:** To develop and validate `qayd-qasm`, an open-source pre-execution circuit reviewer that parses OpenQASM 3.0, identifies idle windows, evaluates DD viability using a filter-function model, and produces an auditable admission report.

**Methods:** A pure-Python density-matrix simulator was implemented with Kraus-channel T1/T2 and depolarizing noise, ASAP scheduling, and XY4/XY8/CPMG filter-function models. For \(n \leq 7\), exact density-matrix simulation is used; for \(n > 7\), a Matrix Product State (MPS) method via Qiskit Aer is used (with exponential-approximation fallback). Calibration sources include `builtin` presets and `snapshot` JSON files. Admission certificates use SHA3-256. Validation comprised: (i) internal tests, (ii) external comparison against Qiskit Aer for GHZ circuits (3, 5, 7 qubits), (iii) statistical sensitivity analysis (50 trials, ±20% parameter perturbation) on an 8-qubit GHZ circuit, and (iv) 19 unit tests for parser and scheduler.

**Results:** `physics_sim.py` matches Qiskit Aer within 0.01%, 0.27%, and 0.80% for GHZ 3q, 5q, and 7q respectively. XY4 identity is satisfied at 99.94% fidelity. Kraus completeness error is 1.57×10⁻¹⁶. Filter function matches `scipy.quad` within 0.0096%. Density-matrix positivity is verified (trace = 1.0, min eigenvalue > 0). DD improves fidelity by **5.20% ± 0.15%** (95% CI: [5.06%, 5.36%]) with a large effect size (Cohen's d = 8.57) and strong statistical significance (t = 60.63, n = 50, p = 9.44×10⁻⁴⁸). MPS simulation for \(n=8\) produces a DD gain of 0.03% with total duration 2135 ns. XY8 provides the lowest phase variance (2.02e-06), followed by XY4 (8.04e-05), CPMG (5.16e-04), and FREE (2.17e-03). CI/CD (GitHub Actions) runs the 19-test suite on Python 3.11–3.13.

**Limitations:** No physical QPU validation. MPS accuracy depends on bond dimension \(\chi\). The filter function uses 300 log-spaced integration points. \(n > 7\) without Qiskit Aer falls back to exponential approximation.

**Conclusion:** `qayd-qasm` is an auditable pre-execution reviewer for OpenQASM 3.0 with strong evidence of simulation correctness and DD efficacy in long idle windows. The tool is ready for publication pending physical QPU validation.

---

## 1. Introduction

### 1.1 Background

Dynamical decoupling (DD) mitigates decoherence by applying pulse sequences to idle qubits. The XY4 sequence—\(X - Y - X - Y\) with equal inter-pulse delays—is widely used. However, DD is not universally beneficial: in short idle windows, the overhead of additional pulses can exceed the decoherence saved.

### 1.2 Research Gap

| Tool | Pre-execution review | DD viability assessment | Open source |
|---|---|---|---|
| Qiskit | No | No | Yes |
| pytket | No | No | Yes |
| **qayd-qasm** | **Yes** | **Yes** | **Yes** |

No open-source tool combines OpenQASM 3.0 review, DD viability assessment, and an auditable admission report.

### 1.3 Contributions

1. **`qayd-qasm`**: an OpenQASM 3.0 reviewer with ASAP scheduling and XY4/XY8/CPMG injection on verified idle windows.
2. **Density-matrix simulator**: pure-Python implementation with Kraus-channel T1/T2 and depolarizing noise for \(n \leq 7\).
3. **MPS extension**: Matrix Product State simulation via Qiskit Aer for \(n > 7\), with exponential-approximation fallback.
4. **Filter-function model**: phase-variance computation \(\sigma_\phi^2(t)\) for DD viability (XY4, XY8, CPMG, FREE).
5. **External validation**: agreement with Qiskit Aer within < 1%.
6. **Statistical validation**: sensitivity analysis yielding DD gain = 5.20% ± 0.15% (95% CI).
7. **Calibration sources**: `builtin` and `snapshot`.
8. **Admission certificate**: SHA3-256 certificate for audit/compliance.
9. **CI/CD**: GitHub Actions workflow running 19 tests on Python 3.11–3.13.

---

## 2. Methods

### 2.1 System Overview
OpenQASM 3.0
│
▼
┌─────────────┐
│ parser.py │ → parse QASM into Instructions
└─────────────┘
│
▼
┌─────────────┐
│ scheduler.py│ → ASAP scheduling + idle-window detection + DD synthesis
└─────────────┘
│
▼
┌─────────────┐
│ filter_func │ → phase-variance σ²(t) for XY4/XY8/CPMG/FREE
└─────────────┘
│
▼
┌─────────────┐
│ physics_sim │ → density-matrix (n≤7) or MPS (n>7)
└─────────────┘
│
▼
┌─────────────┐
│ rewriter.py│ → admission report
└─────────────┘
│
▼
┌─────────────┐
│certificate.py│ → SHA3-256 admission certificate
└─────────────┘

text

### 2.2 Quantum Simulation (`physics_sim.py`)

**For \(n \leq 7\) — exact density-matrix simulation:**

**Density matrix:** \(\rho \in \mathbb{C}^{2^n \times 2^n}\), initialized to \(|0\cdots0\rangle\langle0\cdots0|\).

**Gates:**
- **1Q:** `_apply_1q(rho, n, targ, u)` — \(U \rho U^\dagger\).
- **2Q:** `_apply_cx`, `_apply_cz`, `_apply_2q` — basis permutation.

**Kraus channels:**
- **T1 (amplitude damping):** `_decohere` with \(K_0, K_1\).
- **T2 (phase damping):** `_decohere` with \(\sigma_\phi^2(t)\).
- **Depolarizing:** `_depol_1q` with four Kraus operators.

**Fidelity:**
\[
F(\rho_{\text{ideal}}, \rho_{\text{actual}}) = \operatorname{Tr}(\rho_{\text{ideal}} \rho_{\text{actual}})
\]

**For \(n > 7\) — MPS via Qiskit Aer:**

`_simulate_with_mps(parsed, profile, shielded_qasm)` builds a `QuantumCircuit`, applies a depolarizing noise model, and runs `AerSimulator(method="matrix_product_state", noise_model=noise)`. Fidelity is estimated as \(\operatorname{Tr}(\rho^2)\) (purity proxy). If `qiskit-aer` is not installed, the function raises `ImportError` and the caller falls back to an exponential approximation.

### 2.3 Scheduling and Idle-Window Detection (`scheduler.py`)

**ASAP scheduling:** each gate starts at the earliest time after all preceding gates on its qubits complete.

**Idle-window detection:** for each qubit, the interval between the last gate and its next use.

**Viability test:** `is_dd_physically_beneficial(gap, profile)` computes:
\[
\text{adv} = \exp\left(-\frac{\sigma^2_{\text{DD}}}{2}\right) - \exp\left(-\frac{\sigma^2_{\text{FREE}}}{2}\right) - \left(1 - (1 - \epsilon_{1q})^4\right)
\]
and returns `(True, adv)` if \(\text{adv} > 0\) and \(\text{gap} \geq 4 \cdot t_{1q} + 40\) ns. The effective threshold is approximately 500 ns for IBM Brisbane.

**DD synthesis:** `synthesize_xy4_sequence`, `synthesize_xy8_sequence`, `synthesize_cpmg_sequence` emit explicit `delay` + pulse sequences.

### 2.4 Filter Function (`filter_function.py`)

**Phase variance:**
\[
\sigma_\phi^2(t) = \int_0^\infty S_\phi(\omega) |F(\omega, t)|^2 \frac{d\omega}{2\pi}
\]
where:
- \(S_\phi(\omega) = A / \omega\) (1/f noise PSD)
- \(F_{\text{XY4}}(\omega, t) = 16 \sin^4(\omega t/8) \cos^2(\omega t/4)\)
- \(F_{\text{XY8}}(\omega, t) = \sin^4(\omega t/16) \cos^4(\omega t/16)\)
- \(F_{\text{CPMG}}(\omega, t) = 16 \sin^4(\omega t/8)\)
- \(F_{\text{FREE}}(\omega, t) = 4 \sin^2(\omega t/2)\)

**`compute_phase_variance(dt_ns, profile, scheme)`** returns \(\sigma_\phi^2(t)\) using 300 log-spaced integration points.

### 2.5 Calibration Sources

- **builtin**: preset profiles (IBM Brisbane, Rigetti Ankaa, Ideal)
- **snapshot**: JSON file with custom calibration (`load_snapshot`)

### 2.6 Admission Certificate (`certificate.py`)

`generate_admission_certificate(report, profile, original_qasm)` produces a SHA3-256 certificate containing:
- Original and shielded circuit hashes
- Calibration profile used
- Fidelity results
- Admission status
- Self-hash for integrity

### 2.7 Validation Protocol

#### 2.7.1 Internal Validation

| Test | Criterion | Tool |
|---|---|---|
| XY4 identity | \(F > 0.99\) | `physics_sim` |
| Filter function | relative error < 5% | `scipy.quad` |
| Kraus completeness | \(\sum K_i^\dagger K_i = I\) | pure math |
| Density-matrix positivity | \(\rho \geq 0\), \(\text{Tr}(\rho) = 1\) | `get_density_matrix` |

#### 2.7.2 External Validation (Qiskit Aer)

**Circuits:** GHZ 3q, 5q, 7q.  
**Noise model:** depolarizing (1q: 2.5×10⁻⁴, 2q: 7.8×10⁻³).  
**Criterion:** \(\Delta F < 2\%\).

#### 2.7.3 Statistical Validation

**Method:** sensitivity analysis — 50 trials with ±20% parameter perturbation on GHZ 8q.  
**Metrics:** 95% CI (bootstrap), Cohen's d, t-statistic, p-value.

---

## 3. Results

### 3.1 Internal Validation

| Test | Status | Value | Threshold |
|---|---|---|---|
| XY4 identity | **PASS** | diff = 0.05% | < 1% |
| Filter function | **PASS** | rel_error = 0.0096% | < 5% |
| Kraus completeness | **PASS** | max error = 1.57×10⁻¹⁶ | < 10⁻¹⁰ |
| Density-matrix positivity | **PASS** | trace = 1.0, min eig = 0.00097 | ≥ 0 |

**Summary:** 4 PASS / 0 FAIL / 0 ERROR / 0 PARTIAL.

### 3.2 External Validation (Qiskit Aer)

| Circuit | F_qiskit (%) | F_qayd (%) | Δ (%) | Status |
|---|---|---|---|---|
| GHZ 3q | 98.72 | 98.71 | **0.01** | **PASS** |
| GHZ 5q | 97.38 | 97.11 | **0.27** | **PASS** |
| GHZ 7q | 96.06 | 95.26 | **0.80** | **PASS** |

**Summary:** 3/3 PASS — `physics_sim.py` matches Qiskit Aer within < 1%.

### 3.3 Statistical Validation

| Metric | Value | Status |
|---|---|---|
| Mean DD gain | **5.1998%** | — |
| Std | 0.6064% | — |
| 95% CI | **[5.0568%, 5.3628%]** | **PASS** |
| Includes zero | **False** | — |
| Cohen's d | **8.5743 (large)** | **PASS** |
| t-statistic | **60.6291 (n = 50)** | **PASS** |
| p-value | **9.43848826305966×10⁻⁴⁸** | **PASS** |

**Summary:** 3 PASS / 0 FAIL / 0 PARTIAL.

**Interpretation:** DD improves fidelity by **5.20% ± 0.15%** (95% CI) with a **large effect size** (d = 8.57) and **strong statistical significance** (p = 9.44×10⁻⁴⁸).

### 3.4 MPS Validation (n = 8)

| Metric | Value |
|---|---|
| raw | 94.69% |
| shielded | 94.72% |
| gain | 0.03% |
| duration | 2135.0 ns |
| status | PASS |

### 3.5 DD Schemes

| Scheme | sigma² (500ns) |
|---|---|
| **XY8** | **2.015e-06** |
| **XY4** | 8.043e-05 |
| **CPMG** | 5.159e-04 |
| **FREE** | 2.172e-03 |

**Interpretation:** XY8 provides the lowest phase variance (strongest decoupling). CPMG is simpler but less effective than XY4.

### 3.6 Unit Tests (pytest)

- **19 passed** — covering parser, scheduler, filter function, and density-matrix positivity.

### 3.7 CI/CD (GitHub Actions)

- **Workflow:** `.github/workflows/ci.yml`
- **Python versions:** 3.11, 3.12, 3.13
- **Steps:** install dependencies, run `pytest tests/ -v`, lint with `ruff`
- **Status:** 19 tests pass on all Python versions

### 3.8 Overall Summary

| Domain | Result |
|---|---|
| **Internal validation** | 4 PASS / 0 FAIL / 0 PARTIAL |
| **External validation** | 3/3 PASS |
| **Statistical validation** | 3/3 PASS |
| **MPS (n=8)** | PASS (gain 0.03%) |
| **DD schemes** | XY8 < XY4 < CPMG < FREE |
| **Unit tests** | 19 passed |
| **CI/CD** | GitHub Actions, 3 Python versions |
| **Verdict** | **READY** (pending QPU validation) |

---

## 4. Discussion

### 4.1 Interpretation

**Simulation correctness:** agreement with Qiskit Aer within < 1% across three circuit sizes provides strong evidence that `physics_sim.py` is physically correct.

**Filter-function correctness:** agreement with `scipy.quad` within 0.0096% confirms that the 300-point log-spaced integration is accurate.

**DD efficacy:** DD improves fidelity by 5.20% in GHZ 8q, demonstrating benefit in long idle windows (≥ 500 ns). In GHZ 8q with MPS, the gain is 0.03%, consistent with the short idle windows.

**DD schemes:** XY8 provides the lowest phase variance (2.02e-06), followed by XY4 (8.04e-05), CPMG (5.16e-04), and FREE (2.17e-03). This is consistent with the literature: XY8 is stronger than XY4, and CPMG is simpler but less effective.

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

---

## 5. Conclusion

### 5.1 Findings

`qayd-qasm` is an open-source pre-execution reviewer for OpenQASM 3.0 with:
- a **physically correct density-matrix simulator** (agreement with Qiskit Aer < 1%);
- an **MPS extension** for \(n > 7\) via Qiskit Aer, with exponential-approximation fallback;
- **XY4/XY8/CPMG DD schemes**;
- a **filter-function model** matching `scipy.quad` within 0.0096%;
- a **density-matrix positivity verification** (trace = 1.0, min eig > 0);
- a **DD gain of 5.20% ± 0.15%** (95% CI) with a large effect size (d = 8.57) and p = 9.44×10⁻⁴⁸;
- **19 unit tests** passing;
- **CI/CD** on GitHub Actions (Python 3.11–3.13);
- **`--calibration-source`** (`builtin` / `snapshot`);
- **`--certificate`** (SHA3-256 admission certificate).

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

## References

1. Viola, L., & Lloyd, S. (1998). Dynamical Decoupling in Decohering Quantum Systems. *Physical Review A*, 58(4), 2733–2744. https://doi.org/10.1103/PhysRevA.58.2733

2. Khodjasteh, K., & Lidar, D. A. (2005). Fault-Tolerant Quantum Dynamical Decoupling. *Physical Review Letters*, 95(18), 180501. https://doi.org/10.1103/PhysRevLett.95.180501

3. Souza, A. M., Álvarez, G. A., & Suter, D. (2012). Robust Dynamical Decoupling for Quantum Computing and Quantum Memory. *Physical Review Letters*, 109(19), 190501. https://doi.org/10.1103/PhysRevLett.109.190501

4. Qiskit Aer documentation. https://qiskit.org/ecosystem/aer/

5. Zenodo. https://zenodo.org

6. Essamit, Z. (2026). Processual AI: A Self-Healing Multi-Agent Framework Governed by a Continuity Index (Ψ). Research Square. https://doi.org/10.21203/rs.3.rs-8845292/v1

---

**Paper Date:** 2026-12-26  
**Version:** v0.5.1  
**Status:** Ready for publication (pending QPU validation)
