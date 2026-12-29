import math
import re
from dataclasses import dataclass
from .calibration import QPUCalibrationProfile
from .parser import ParsedCircuit
from .filter_function import is_dd_physically_beneficial

@dataclass
class IdleWindow:
    qubit: int
    start_ns: float
    end_ns: float
    duration_ns: float
    net_filter_advantage: float

def synthesize_xy4_sequence(reg_name: str, qubit: int, idle_duration_ns: float, gate_1q_ns: float, advantage: float) -> list[str]:
    free_delay = idle_duration_ns - (4.0 * gate_1q_ns)
    if free_delay < 20.0:
        return []
    q_ref = f"{reg_name}[{qubit}]"
    d_edge = max(1, round(free_delay * 0.125))
    d_mid = max(1, round(free_delay * 0.25))
    return [
        f"// [QA(YD+SM)-XY4] Verified Idle Window on {q_ref} ({round(idle_duration_ns)}ns, net_gain={advantage})",
        f"delay[{d_edge}ns] {q_ref};", f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};", f"y {q_ref};",
        f"delay[{d_mid}ns] {q_ref};", f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};", f"y {q_ref};",
        f"delay[{d_edge}ns] {q_ref};",
    ]

def synthesize_xy8_sequence(reg_name: str, qubit: int, idle_duration_ns: float, gate_1q_ns: float, advantage: float) -> list[str]:
    free_delay = idle_duration_ns - (8.0 * gate_1q_ns)
    if free_delay < 40.0:
        return []
    q_ref = f"{reg_name}[{qubit}]"
    d_edge = max(1, round(free_delay * 0.0625))
    d_mid = max(1, round(free_delay * 0.125))
    return [
        f"// [QA(YD+SM)-XY8] Verified Idle Window on {q_ref} ({round(idle_duration_ns)}ns, net_gain={advantage})",
        f"delay[{d_edge}ns] {q_ref};", f"x {q_ref};", f"delay[{d_mid}ns] {q_ref};", f"y {q_ref};",
        f"delay[{d_mid}ns] {q_ref};", f"x {q_ref};", f"delay[{d_mid}ns] {q_ref};", f"y {q_ref};",
        f"delay[{d_mid}ns] {q_ref};", f"y {q_ref};", f"delay[{d_mid}ns] {q_ref};", f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};", f"y {q_ref};", f"delay[{d_mid}ns] {q_ref};", f"x {q_ref};",
        f"delay[{d_edge}ns] {q_ref};",
    ]

def synthesize_cpmg_sequence(reg_name: str, qubit: int, idle_duration_ns: float, gate_1q_ns: float, advantage: float) -> list[str]:
    free_delay = idle_duration_ns - (4.0 * gate_1q_ns)
    if free_delay < 20.0:
        return []
    q_ref = f"{reg_name}[{qubit}]"
    d_edge = max(1, round(free_delay * 0.125))
    d_mid = max(1, round(free_delay * 0.25))
    return [
        f"// [QA(YD+SM)-CPMG] Verified Idle Window on {q_ref} ({round(idle_duration_ns)}ns, net_gain={advantage})",
        f"delay[{d_edge}ns] {q_ref};", f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};", f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};", f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};", f"x {q_ref};",
        f"delay[{d_edge}ns] {q_ref};",
    ]

def synthesize_udd_sequence(reg_name: str, qubit: int, idle_duration_ns: float, gate_1q_ns: float, advantage: float, order: int = 4) -> list[str]:
    free_delay = idle_duration_ns - (order * gate_1q_ns)
    if free_delay < 20.0:
        return []
    q_ref = f"{reg_name}[{qubit}]"
    times = [idle_duration_ns * (math.sin(math.pi * j / (2 * order + 2)) ** 2) for j in range(1, order + 1)]
    intervals = []
    prev_end = 0.0
    for t_center in times:
        intervals.append(max(1, round((t_center - 0.5 * gate_1q_ns) - prev_end)))
        prev_end = t_center + 0.5 * gate_1q_ns
    intervals.append(max(1, round(idle_duration_ns - prev_end)))
    ops = [f"// [QA(YD+SM)-UDD] Verified Idle Window on {q_ref} ({round(idle_duration_ns)}ns, net_gain={advantage})"]
    for idx in range(order):
        ops.append(f"delay[{intervals[idx]}ns] {q_ref};")
        ops.append(f"x {q_ref};")
    ops.append(f"delay[{intervals[-1]}ns] {q_ref};")
    return ops

def _synthesize_for_scheme(scheme: str, reg_name: str, qubit: int, idle_duration_ns: float, gate_1q_ns: float, advantage: float) -> list[str]:
    s = scheme.upper()
    if s == "NONE": return []
    if s == "XY8": return synthesize_xy8_sequence(reg_name, qubit, idle_duration_ns, gate_1q_ns, advantage)
    if s == "CPMG": return synthesize_cpmg_sequence(reg_name, qubit, idle_duration_ns, gate_1q_ns, advantage)
    if s == "UDD": return synthesize_udd_sequence(reg_name, qubit, idle_duration_ns, gate_1q_ns, advantage)
    return synthesize_xy4_sequence(reg_name, qubit, idle_duration_ns, gate_1q_ns, advantage)

def schedule_and_shield(parsed: ParsedCircuit, profile: QPUCalibrationProfile, dd_scheme: str = "XY4") -> tuple[list[str], list[IdleWindow], float]:
    qubit_clocks = [0.0] * parsed.num_qubits
    emitted_lines = list(parsed.header_lines)
    idle_windows: list[IdleWindow] = []
    scheme_upper = (dd_scheme or "XY4").upper()
    dd_enabled = scheme_upper != "NONE"

    for inst in parsed.instructions:
        if inst.op == "delay" and len(inst.qubits) == 1:
            q = inst.qubits[0]
            m = re.search(r"delay\[(\d+(?:\.\d+)?)(ns|us)\]", inst.raw)
            dur = float(m.group(1)) * (1000.0 if m.group(2) == "us" else 1.0) if m else 0.0
            if dd_enabled:
                beneficial, adv = is_dd_physically_beneficial(dur, profile, scheme_upper)
                if beneficial:
                    dd_ops = _synthesize_for_scheme(scheme_upper, parsed.reg_name, q, dur, profile.gate_time_1q_ns, adv)
                    if dd_ops:
                        emitted_lines.extend(dd_ops)
                        idle_windows.append(IdleWindow(q, qubit_clocks[q], qubit_clocks[q] + dur, dur, adv))
                        qubit_clocks[q] += dur
                        continue
            emitted_lines.append(inst.raw)
            qubit_clocks[q] += dur
            continue

        if not inst.qubits:
            emitted_lines.append(inst.raw)
            continue

        if inst.is_directive:
            sync_time = max(qubit_clocks[q] for q in inst.qubits)
            for q in inst.qubits:
                gap = sync_time - qubit_clocks[q]
                if dd_enabled and inst.op == "barrier":
                    beneficial, adv = is_dd_physically_beneficial(gap, profile, scheme_upper)
                    if beneficial:
                        dd_ops = _synthesize_for_scheme(scheme_upper, parsed.reg_name, q, gap, profile.gate_time_1q_ns, adv)
                        if dd_ops:
                            emitted_lines.extend(dd_ops)
                            idle_windows.append(IdleWindow(q, qubit_clocks[q], sync_time, gap, adv))
                qubit_clocks[q] = sync_time
            emitted_lines.append(inst.raw)
            continue

        gate_dur = profile.gate_time_2q_ns if inst.is_two_qubit else profile.gate_time_1q_ns
        start_t = max(qubit_clocks[q] for q in inst.qubits)

        for q in inst.qubits:
            idle_gap = start_t - qubit_clocks[q]
            if dd_enabled:
                beneficial, adv = is_dd_physically_beneficial(idle_gap, profile, scheme_upper)
                if beneficial:
                    dd_ops = _synthesize_for_scheme(scheme_upper, parsed.reg_name, q, idle_gap, profile.gate_time_1q_ns, adv)
                    if dd_ops:
                        emitted_lines.extend(dd_ops)
                        idle_windows.append(IdleWindow(q, qubit_clocks[q], start_t, idle_gap, adv))

        emitted_lines.append(inst.raw)
        end_t = start_t + gate_dur
        for q in inst.qubits:
            qubit_clocks[q] = end_t

    total_circuit_time_ns = max(qubit_clocks) if qubit_clocks else 0.0
    return emitted_lines, idle_windows, total_circuit_time_ns
