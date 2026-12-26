# Physics Specification â€” qayd-qasm

**Version:** v0.5.1  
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
| External (Qiskit Aer) | 3/3 PASS, Î” < 1% |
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
