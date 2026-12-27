# Community Edition vs Pro Edition

## Community Edition (Apache-2.0)

| Feature | Limit |
|---|---|
| Qubits | ≤ 12 |
| DD schemes | XY4, XY8, CPMG |
| `generator.py` | Ramsey, Hahn-Echo, DD Sweep, Randomized, Interleaved, QFT, VQE (HEA/UCCSD), QAOA |
| `prism.py` | Spectral Noise Prism, Causal Light-Cone |
| `deep_inspection_v2` | 7 dimensions, derived weights |
| `noise_fingerprint` | Measurable noise vector |
| `noise_attribution.py` | Basic (intrinsic/hardware/readout) |
| `certificate.py` | SHA3-256 admission certificate |

## Pro Edition (qayd_qasm_pro)

| Feature | Limit |
|---|---|
| Qubits | > 12 |
| DD schemes | + UDD |
| Topology-aware | Yes |
| Noise attribution | Advanced |
| Certificate | SHA3-256 + audit |

## Boundary

| Feature | Community | Pro |
|---|---|---|
| Qubits | ≤ 12 | > 12 |
| DD schemes | XY4, XY8, CPMG | + UDD |
| Topology-aware | No | Yes |
| Noise attribution | Basic | Advanced |
| Certificate | SHA3-256 | SHA3-256 + audit |
| Quantum algorithms | QFT, VQE (HEA/UCCSD), QAOA | + advanced |
