# QA(YD+SM) Validation Report

**Date:** 2026-12-25 21:35:28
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
