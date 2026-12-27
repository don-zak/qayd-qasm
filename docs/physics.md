# Physics Specification ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â qayd-qasm

**Version:** v0.6.0  
**Date:** 2026-12-25

## 1. Density Matrix Simulation

The simulator evolves \(\rho \in \mathbb{C}^{2^n \times 2^n}\) under:

- **Unitary gates:** \(U \rho U^\dagger\)
- **Kraus channels:** \(\sum_i K_i \rho K_i^\dagger\)

Initial state: \(\rho_0 = |0\cdots0\rangle\langle0\cdots0|\).

## 2. Noise Channels

### 2.1 Amplitude Damping (T1)

\[
K_0 = \begin{pmatrix} 1 & 0 \\ 0 & \sqrt{1-\gamma_1} \end{pmatrix}, \quad
K_1 = \begin{pmatrix} 0 & \sqrt{\gamma_1} \\ 0 & 0 \end{pmatrix}
\]

where \(\gamma_1 = 1 - e^{-\Delta t / T_1}\).

### 2.2 Phase Damping (T2)

\[
K_0 = \begin{pmatrix} 1 & 0 \\ 0 & \sqrt{1-\gamma_\phi} \end{pmatrix}, \quad
K_1 = \begin{pmatrix} 0 & 0 \\ 0 & \sqrt{\gamma_\phi} \end{pmatrix}
\]

where \(\gamma_\phi = 1 - e^{-\sigma_\phi^2(\Delta t)}\).

### 2.3 Depolarizing

\[
K_0 = \sqrt{1 - \frac{3p}{4}} I, \quad
K_x = \sqrt{\frac{p}{4}} X, \quad
K_y = \sqrt{\frac{p}{4}} Y, \quad
K_z = \sqrt{\frac{p}{4}} Z
\]

## 3. Filter Function (XY4)

\[
\sigma_\phi^2(t) = \int_0^\infty S_\phi(\omega) |F(\omega, t)|^2 \frac{d\omega}{2\pi}
\]

where:
- \(S_\phi(\omega) = A / \omega\) (1/f noise PSD)
- \(F_{\text{XY4}}(\omega, t) = 16 \sin^4(\omega t/8) \cos^2(\omega t/4)\)
- \(F_{\text{FREE}}(\omega, t) = 4 \sin^2(\omega t/2)\)

## 4. Admission Criteria

\[
\Lambda = -\ln(F_{\text{shielded}}), \quad
\Psi = \frac{1}{1 + \Lambda}
\]

Admission: `APPROVED_FOR_QPU` if \(\Psi \geq 0.55\), else `BLOCKED_STRUCTURAL_COLLAPSE_RISK`.

**Note:** \(\Lambda\) and \(\Psi\) are geometric admission indicators inspired by the Processual AI Continuity Index framework (*Zakaria Essamit, 2026*, DOI: `10.21203/rs.3.rs-8845292/v1`), not physical observables.

## 5. DD Viability Test

`is_dd_physically_beneficial(gap, profile)` computes:

\[
\text{adv} = \exp\left(-\frac{\sigma^2_{\text{DD}}}{2}\right) - \exp\left(-\frac{\sigma^2_{\text{FREE}}}{2}\right) - \left(1 - (1 - \epsilon_{1q})^4\right)
\]

DD is applied if \(\text{adv} > 0\) and \(\text{gap} \geq 4 \cdot t_{1q} + 40\) ns.

## 6. Simulation Limits

- **Exact simulation:** \(n \leq 7\) (density matrix).
- **\(n > 7\):** MPS via Qiskit Aer (if installed); otherwise exponential approximation.
- **MPS constraints:** accuracy depends on bond dimension \(\chi\); Qiskit Aer MPS supports tens to hundreds of qubits for low-entanglement circuits.
- **No physical QPU validation.**

## 7. Validation Summary

| Domain | Result |
|---|---|
| Internal | 4/4 PASS |
| External (Qiskit Aer) | 3/3 PASS, ÃƒÅ½Ã¢â‚¬Â < 1% |
| Statistical | 3/3 PASS, p = 9.44e-48 |
| Unit tests | 19 passed |

---

*For full validation report, see `validation/reports/validation_report.md`.*

## 8. DD Schemes

| Scheme | Filter Function \(F(\omega, t)\) | Pulses |
|---|---|---|
| **XY4** | \(16 \sin^4(\omega t/8) \cos^2(\omega t/4)\) | 4 |
| **XY8** | \(\sin^4(\omega t/16) \cos^4(\omega t/16)\) | 8 |
| **CPMG** | \(16 \sin^4(\omega t/8)\) | 4 |

**Note:** XY8 provides the lowest phase variance (strongest decoupling). CPMG is simpler but less effective than XY4.

## 9. Calibration Sources

| Source | Description |
|---|---|
| **builtin** | Preset profiles (IBM Brisbane, Rigetti Ankaa, Ideal) |
| **snapshot** | JSON file with custom calibration |

**Example snapshot:**
~~~json
{
  "backend_name": "ibm_brisbane_snapshot",
  "t1_us": 200.0,
  "t2_us": 130.0,
  "single_qubit_error": 0.0003,
  "two_qubit_error": 0.008,
  "gate_time_1q_ns": 35.0,
  "gate_time_2q_ns": 300.0
}
~~~

## 10. Admission Certificate

`--certificate` produces `admission.json` with:
- SHA3-256 hashes of original and shielded circuits
- Calibration data used
- Fidelity results
- Admission status
- Self-hash for integrity

**Example:**
~~~bash
qayd-qasm review circuit.qasm --certificate admission.json
~~~

## 11. Dynamic Sufficiency (S_dyn) â€” Derived Weights

### 11.1 Dimensions (7)

| Dimension | Symbol | Weight | Source |
|---|---|---|---|
| **Self-balance/Harmony** | phi1 | 0.1727 | H (harmony) |
| **External balance** | phi2 | 0.1743 | K (compatibility) |
| **Entanglement** | phi3 | 0.1727 | 1 - D |
| **Communication** | phi4 | 0.0839 | 1 - C_x/C_max |
| **Handling** | phi5 | 0.1121 | G (gate) |
| **Synergy** | phi6 | 0.1729 | rho (repetition) |
| **Driving** | phi7 | 0.1115 | L/L_max |

**Sum of weights**: 1.0001

### 11.2 Derivation

The weights were derived from 10 circuits (GHZ 3q/5q/7q good/bad, QFT 5q/7q, VQE 5q, QAOA 5q) using Pearson correlation with `S_dyn`:

| Dimension | Correlation (r) | Weight (normalized) |
|---|---|---|
| phi1_H | 0.9859 | 0.1727 |
| phi2_K | 0.9951 | 0.1743 |
| phi3_1mD | 0.9859 | 0.1727 |
| phi4_1mCx | 0.4793 | 0.0839 |
| phi5_G | 0.6399 | 0.1121 |
| phi6_rho | 0.9869 | 0.1729 |
| phi7_L | 0.6365 | 0.1115 |

### 11.3 Phase Classification

| S_dyn | Phase |
|---|---|
| > 0.8 | FLOURISHING |
| 0.6 - 0.8 | STABILITY |
| 0.4 - 0.6 | HYBRIDITY |
| 0.2 - 0.4 | DISTORTION |
| 0 - 0.2 | EXTINCTION |
| < 0 | COLLAPSE |

### 11.4 Validation

| Circuit | S_dyn | Phase |
|---|---|---|
| GHZ 7q (good) | 0.7955 | STABILITY |
| GHZ 7q (bad) | 0.2973 | DISTORTION |

## 12. Noise Fingerprint

### 12.1 Definition

The **noise fingerprint** \(\mathcal{F}_{\text{noise}}\) is a measurable vector that identifies the noise characteristics of a QPU profile:

\[
\mathcal{F}_{\text{noise}} = \left( T_1, \ T_2, \ \sigma_\phi^2, \ \text{noise\_type}, \ \frac{T_1}{T_2} \right)
\]

### 12.2 Components

| Component | Description |
|---|---|
| \(T_1\) | Longitudinal relaxation time (Âµs) |
| \(T_2\) | Transverse coherence time (Âµs) |
| \(\sigma_\phi^2\) | Phase variance at a given duration (from `compute_phase_variance`) |
| noise_type | Dominant noise type ("1/f", "multi", "T1") |
| \(T_1/T_2\) | Ratio (indicates thermal vs dephasing dominance) |

### 12.3 Examples

| Profile | T1 | T2 | ÏƒÂ² | noise_type | ratio |
|---|---|---|---|---|---|
| IBM Brisbane | 210 | 140 | 8.04e-5 | multi | 1.5 |
| Bad device | 5 | 2 | 2.30e-3 | T1 | 2.5 |

### 12.4 Interpretation

- The noise fingerprint distinguishes devices by their noise characteristics.
- It is a **measurable vector** â€” not a metaphor.
- It is part of the **Effect (A)** in CGT â€” the noise is an effect of the system.

## 13. Quantum Algorithm Generators

### 13.1 QFT

- 4-qubit QFT: Hadamard + controlled phase + bit-reversal swap.
- Complexity: \(O(n^2)\) gates vs \(O(n \cdot 2^n)\) classically.
- Reference: Coppersmith (1994).

### 13.2 VQE

**HEA (Hardware-Efficient Ansatz)** — practical for NISQ:
- \(R_y(\theta)\), \(R_z(\theta)\) + CNOT entangling.
- Less noise-sensitive than UCCSD (ACS 2025).

**UCCSD** — higher accuracy on statevector, but more noise-sensitive (ACS 2025):
- Simplified for small molecules (H₂, LiH, BeH₂).
- Requires Jordan-Wigner mapping for full implementation.

**Resource estimates (ACS 2023)**:

| Molecule | Ansatz | Qubits | Depth | 2Q Gates | Parameters |
|---|---|---|---|---|---|
| H₂ | Simplified UCCD | 2 | 5 | 1 | 1 |
| LiH | HEA | 4 | 9 | 6 | 8 |
| LiH | UCCSD | 4 | 275 | 172 | 8 |
| BeH₂ | UCCSD | 6 | 1480 | 1096 | 26 |

### 13.3 QAOA

- MaxCut: cost layer (ZZ) + mixer layer (Rx).
- Edges parameterizable.

### 13.4 Limitations

- NISQ VQE does not yet surpass DFT/coupled cluster (Taylor & Francis 2026).
- UCCSD is more sensitive to noise than HEA (ACS 2025).
- Quantum computing remains "hypothesis-generating" for drug discovery.
