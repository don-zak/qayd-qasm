"""QAYDCircuitBuilder — Zero-Dependency Programmatic Quantum Circuit SDK."""
from __future__ import annotations
from .calibration import QPUCalibrationProfile, PRESET_PROFILES
from .rewriter import QAYDQASMCompiler, OptimizationReport

class QAYDCircuitBuilder:
    """Fluent OpenQASM 3.0 circuit builder with native QA(YD+SM) pre-flight integration."""

    def __init__(self, num_qubits: int, reg_name: str = "q"):
        if num_qubits < 1:
            raise ValueError("num_qubits must be >= 1")
        self.num_qubits = num_qubits
        self.reg_name = reg_name
        self._ops: list[str] = []

    def _chk(self, *qs: int):
        for q in qs:
            if not (0 <= q < self.num_qubits):
                raise IndexError(f"Qubit index {q} out of range [0, {self.num_qubits - 1}]")

    def h(self, q: int) -> QAYDCircuitBuilder:
        self._chk(q); self._ops.append(f"h {self.reg_name}[{q}];"); return self

    def x(self, q: int) -> QAYDCircuitBuilder:
        self._chk(q); self._ops.append(f"x {self.reg_name}[{q}];"); return self

    def y(self, q: int) -> QAYDCircuitBuilder:
        self._chk(q); self._ops.append(f"y {self.reg_name}[{q}];"); return self

    def z(self, q: int) -> QAYDCircuitBuilder:
        self._chk(q); self._ops.append(f"z {self.reg_name}[{q}];"); return self

    def rx(self, theta: float, q: int) -> QAYDCircuitBuilder:
        self._chk(q); self._ops.append(f"rx({theta}) {self.reg_name}[{q}];"); return self

    def ry(self, theta: float, q: int) -> QAYDCircuitBuilder:
        self._chk(q); self._ops.append(f"ry({theta}) {self.reg_name}[{q}];"); return self

    def rz(self, theta: float, q: int) -> QAYDCircuitBuilder:
        self._chk(q); self._ops.append(f"rz({theta}) {self.reg_name}[{q}];"); return self

    def cx(self, ctrl: int, targ: int) -> QAYDCircuitBuilder:
        self._chk(ctrl, targ)
        if ctrl == targ: raise ValueError("Control and target qubits must differ")
        self._ops.append(f"cx {self.reg_name}[{ctrl}], {self.reg_name}[{targ}];"); return self

    def cz(self, ctrl: int, targ: int) -> QAYDCircuitBuilder:
        self._chk(ctrl, targ)
        self._ops.append(f"cz {self.reg_name}[{ctrl}], {self.reg_name}[{targ}];"); return self

    def delay(self, duration_ns: float, q: int) -> QAYDCircuitBuilder:
        self._chk(q); self._ops.append(f"delay[{duration_ns}ns] {self.reg_name}[{q}];"); return self

    def ghz_ladder(self) -> QAYDCircuitBuilder:
        self.h(0)
        for i in range(self.num_qubits - 1):
            self.cx(i, i + 1)
        return self

    def to_qasm(self) -> str:
        header = ["OPENQASM 3.0;", 'include "stdgates.inc";', f"qubit[{self.num_qubits}] {self.reg_name};"]
        return "\n".join(header + self._ops) + "\n"

    def audit(self, backend: str = "ibm_brisbane_sim", dd_scheme: str = "XY8") -> OptimizationReport:
        profile = PRESET_PROFILES.get(backend, PRESET_PROFILES["ibm_brisbane_sim"])
        return QAYDQASMCompiler(profile=profile, dd_scheme=dd_scheme).compile(self.to_qasm())
