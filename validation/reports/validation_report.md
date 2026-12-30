# QA(YD+SM) Validation Report

**Date:** 2026-12-29 01:49:59
**Version:** v0.5.1

## 1. Internal Validation

| Test | Status | Details |
|---|---|---|
| xy4_identity | PASS | {"fidelity_without_xy4":99.99,"fidelity_with_xy4":99.94,"diff_pct":0.05,"threshold_pct":1.0} |
| filter_function | PASS | {"compute_phase_variance":4.93816E-05,"scipy_quad":4.93769E-05,"relative_error":9.6E-05,"threshold": |
| kraus_completeness | PASS | {"amp":1.1102230246251565E-16,"phase":0.0,"depol":1.5700924586837752E-16,"max":1.5700924586837752E-1 |
| density_matrix_positivity | PASS | {"trace":1.0,"min_eigenvalue":0.0009717096,"trace_ok":true,"positivity_ok":true} |

**Summary:** 4 PASS / 0 FAIL / 0 ERROR / 0 PARTIAL

## 2. External Validation (Qiskit Aer)

| Circuit | Status | F_qiskit (%) | F_qayd (%) | Delta (%) |
|---|---|---|---|---|
| ghz_3q | PASS | 98.72 | 98.71 | 0.01 |
| ghz_5q | PASS | 97.38 | 97.11 | 0.27 |
| ghz_7q | PASS | 96.06 | 95.26 | 0.8 |

**Summary:** 3 PASS / 0 FAIL / 0 ERROR

## 3. Statistical Validation

| Metric | Value | Status |
|---|---|---|
| Mean gain | 5.1998% | - |
| Std | 0.6064% | - |
| 95% CI | [5.0568%, 5.3628%] | PASS |
| Includes zero | False | - |
| Method | sensitivity_analysis_perturbation_20pct | - |
| Circuit | ghz_8q | - |
| Cohen's d | 8.5743 (large) | PASS |
| t-stat | 60.6291 (n=50) | PASS |
| p-value | 9.43848826305966E-48 | PASS |

**Summary:** 3 PASS / 0 FAIL / 0 PARTIAL

## 4. Conclusions

READY: All tests passed (pending QPU validation).

### Key Findings

- Internal validation: 4 PASS, 0 FAIL, 0 PARTIAL
- External validation (Qiskit Aer): 3/3 PASS
- DD gain: 5.1998% (95% CI: [5.0568%, 5.3628%])
- Statistical significance: p = 9.43848826305966E-48

---
End of report.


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