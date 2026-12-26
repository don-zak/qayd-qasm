# Quickstart Tutorial — QA(YD+SM) (`qayd-qasm` v0.5.1)

## 1. Installation
```bash
pip install qayd-qasm
```

## 2. Basic Circuit Review (`XY4` / `XY8` / `CPMG`)
Create a file `bell_idle.qasm`:
```openqasm
OPENQASM 3.0;
include "stdgates.inc";
qubit[3] q;
h q[0];
cx q[0], q[1];
cx q[1], q[2];
cx q[0], q[1];
```
Run the pre-execution gatekeeper:
```bash
qayd-qasm review bell_idle.qasm --backend ibm_brisbane_sim --dd-scheme XY8
```

## 3. Custom Snapshot Calibration & SHA3-256 Admission Certificate
Use a local calibration JSON (`snapshot.json`) and emit an auditable admission certificate:
```bash
qayd-qasm review bell_idle.qasm --calibration-source snapshot --snapshot-path snapshot.json --certificate admission.json
```

## 4. Python API Usage
```python
from qayd_qasm import QAYDQASMCompiler, PRESET_PROFILES
from qayd_qasm.certificate import generate_admission_certificate

compiler = QAYDQASMCompiler(PRESET_PROFILES["rigetti_ankaa_sim"], dd_scheme="XY8")
report = compiler.compile(open("bell_idle.qasm").read())
print(report.admission_status, report.shielded_fidelity_pct)
```
