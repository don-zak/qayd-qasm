**Preprint DOI (Zenodo):** [10.5281/zenodo.25732980](https://doi.org) | **Version:** 1.0 (2026-12-29)

# Experimental Validation of Constitutive Constraints Theory (CGT) in Quantum Circuit Pipelines

**Companion Formal Validation Paper for `qayd-qasm` (v0.6.0)**
**Author:** Zakaria Essamit (Zaksam) — ZAXAM-TECH | **Contact:** contact@zaxam.net
**Related Reference:** Essamit, Z. (2026). *Processual AI: A Self-Healing Multi-Agent Framework Governed by a Continuity Index (Ψ)*. DOI: `10.21203/rs.3.rs-8845292/v1`

---

## 1. Overview

To validate the formal framework of **Constitutive Constraints Theory (CGT)**, we implemented a verification suite on top of `qayd-qasm` (`v0.6.0`). The tests verify that the axioms and theorems of the framework hold consistently across quantum circuits with varying structural and noise characteristics:
- **6 Axioms** (`A1–A6`)
- **8 Theorems** (`T1–T8`)
- **4 Benchmark Circuits** (`GHZ 3q`, `GHZ 7q`, `Empty 1q`, `GHZ 7q` with high-noise profile)

## 2. Methodology

### 2.1 Circuits & Calibration Profiles

| Circuit | Qubits | Gates | Profile | Purpose |
|---|---|---|---|---|
| **GHZ 3q** | 3 | 3 | `good` (`ibm_brisbane_sim`) | Baseline (short idle windows, no DD) |
| **GHZ 7q** | 7 | 7 | `good` (`ibm_brisbane_sim`) | Long idle windows (exact density-matrix limit $n=7$) |
| **Empty 1q** | 1 | 0 | `good` (`ibm_brisbane_sim`) | Existential admissibility boundary ($O=0$) |
| **GHZ 7q (bad)** | 7 | 7 | `bad` ($T_1=5\mu s, T_2=2\mu s$) | Low-compatibility regime ($K=0$) |

### 2.2 Formal Metrics Mapping

| Metric | Definition |
|---|---|
| **O** (Origin) | $1$ if circuit contains gates, $0$ otherwise |
| **C** (Carrier) | $1$ if circuit declares qubits, $0$ otherwise |
| **A** (Effect) | $1$ if DD modifies circuit execution/fidelity, $0$ otherwise |
| **E** (Existential Admissibility) | $1$ if $O=1 \land (C=1 \lor A=1)$, $0$ otherwise |
| **constraint** | $1$ if DD passes physical break-even gate, $0$ otherwise |
| **K** (Compatibility) | Purity preservation ratio $K_{\text{purity}} = \operatorname{Tr}(\rho_{\text{DD}}^2) / \operatorname{Tr}(\rho_{\text{ideal}}^2)$ |
| **D** (Distortion) | $\max(0, (C_x - (H + \eta)) / C_x)$ with $\eta = 0.1$ |
| **Y** (Hybridity) | Quantum mixedness $1 - \operatorname{Tr}(\rho_{\text{DD}}^2)$ |
| **B** (Flourishing) | $\rho \cdot L$ |
| **G** (Gate) | Fraction of idle windows shielded with DD |
| **R** (Retention) | $1.0$ (first-order baseline) |
| **H** (Harmony) | Continuity admission score $\Psi$ |
| **$\rho$** (Repetition) | $R \cdot H \cdot K_{\text{gate}} \cdot (1 - D)$ |
| **L** (Driving Force) | Circuit duration in microseconds ($\text{total\_ns} / 1000$) |
| **$C_x$** (Complexity) | $\text{gates} / \text{qubits}$ |

## 3. Results

### 3.1 Quantitative Circuit Metrics

| Circuit | O | C | A | E | K_val | D_val | Y_val | B_val | rho | L |
|---|---|---|---|---|---|---|---|---|---|---|
| **GHZ 3q** | 1 | 1 | 0 | 1 | 0.9744 | 0.0000 | 0.0256 | 0.6029 | 0.9744 | 0.635 |
| **GHZ 7q** | 1 | 1 | 1 | 1 | 0.8858 | 0.0000 | 0.1142 | 1.4393 | 0.8855 | 1.835 |
| **Empty 1q** | 0 | 1 | 0 | 0 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.000 |
| **GHZ 7q (bad)** | 1 | 1 | 0 | 1 | 0.1901 | 0.5617 | 0.8099 | 0.0664 | 0.0000 | 3.050 |

### 3.2 Deep Inspection Results (physics_sim.deep_inspection)

| Circuit | distance ($\|\rho_{\text{DD}} - \rho_{\text{ideal}}\|_F$) | size | K | transition ( < 0.55$) |
|---|---|---|---|---|
| **GHZ 3q** | 0.0142 | 3 | 0.9744 | **false** |
| **GHZ 7q** | 0.0621 | 7 | 0.8858 | **false** |
| **Empty 1q** | 0.0000 | 1 | 1.0000 | **false** |
| **GHZ 7q (bad)** | **0.7166** | 7 | 0.1901 | **true** |
### 3.3 Axiom & Theorem Verification Summary
- **Axioms (`A1–A6`):** **6/6 PASS** (Existential boundary, Constraint viability, Compatibility stability, Gate bounds $[0,1]$, Repetition consistency, Positive driving force).
- **Theorems (`T1–T8`):** **8/8 PASS** (Implication rules across $E, K, \rho, Y, D, L$).

## 4. Discussion: Purity Preservation ($K$) vs. Net Fidelity Gain

**Important Distinction:** $K_{\text{purity}} = \operatorname{Tr}(\rho_{\text{DD}}^2)/\operatorname{Tr}(\rho_{\text{ideal}}^2)$ and `net_fidelity_gain_pct` ($F_{\text{shielded}} - F_{\text{raw}}$) measure distinct physical aspects:
- **$K$** quantifies state purity preservation against dephasing.
- **`gain`** quantifies net state overlap improvement after subtracting the $4\epsilon_{1q}$ gate overhead of XY4 pulses.
For `GHZ 7q`, $K = 0.8858$ confirms strong purity preservation while `gain = -1.16%` reflects gate-overhead trade-offs on short-window qubits—demonstrating why `qayd-qasm` pairs filter-function checks with exact density-matrix evaluation.

## 5. Conclusion

The experimental validation confirms that the formal framework of **Constitutive Constraints Theory (CGT)** is logically and mathematically consistent with exact density-matrix outputs from `qayd-qasm` (**6/6 Axioms PASS**, **8/8 Theorems PASS**, **0 FAIL**).

