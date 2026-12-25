# Physical & Mathematical Specification (`qayd-qasm` v0.5.1)

## 1. Analytical Filter-Function Phase Variance
Under $1/f^\alpha$ dephasing noise power spectral density $S_\phi(\omega) = A / \omega^\alpha$, accumulated phase variance over an idle window $\tau$ is integrated as:
$$\sigma_\phi^2(\tau) = \int_{\omega_{\min}}^{\omega_{\max}} S_\phi(\omega) \, F(\omega, \tau) \, \frac{d\omega}{2\pi}$$
* **Free Evolution:** $F_{\text{FREE}}(\omega, \tau) = \frac{\sin^2(\omega\tau / 2)}{(\omega / 2)^2}$
* **Symmetric XY4 Sequence:** $F_{\text{XY4}}(\omega, \tau) = 16 \sin^4(\omega\tau / 8)\cos^2(\omega\tau / 4)$
* **Break-Even Admission:** Pulses are synthesized only if net phase-variance reduction exceeds $4\epsilon_{1q}$ single-qubit gate error overhead.

## 2. Exact Density-Matrix Kraus-Channel Evaluator ($N \le 7$)
For circuits up to $N = 7$ qubits, the state $\rho \in \mathbb{C}^{2^N \times 2^N}$ evolves under:
* **Amplitude Damping ($T_1$):** $\gamma_1 = 1 - \exp(-\Delta t / T_1)$
* **Filter-Derived Pure Dephasing:** $\gamma_\phi = 1 - \exp(-\sigma_\phi^2(\Delta t))$
* **Gate Depolarization:** Single-qubit ($\epsilon_{1q}$) and two-qubit ($\epsilon_{2q}$) Pauli channels across `h, x, y, z, s, t, rx, ry, rz, cx, cz, ecr`.
* **Scalability Note ($N > 7$):** Circuits with $8 \le N \le 12$ use an analytical exponential fidelity bound combined with exact per-window filter-function advantages rather than full $2^N \times 2^N$ density-matrix propagation.

## 3. Structural Admission Metric ($\Psi$)
Logarithmic fidelity loss $\Lambda = -\ln(F_{\text{shielded}})$ is mapped to a bounded heuristic admission metric $\Psi = \frac{1}{1 + \Lambda} \in (0, 1]$ used strictly as an engineering pre-execution gate (`APPROVED_FOR_QPU` vs. `BLOCKED_STRUCTURAL_COLLAPSE_RISK`).
