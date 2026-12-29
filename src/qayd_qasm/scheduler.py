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
    """ÙŠÙˆÙ„Ù‘Ø¯ ØªØ³Ù„Ø³Ù„ XY4 Ù…ØªÙ†Ø§Ø¸Ø± (tau/2 - X - tau - Y - tau - X - tau - Y - tau/2) Ù…Ø¹ ØªØ¹Ù„ÙŠÙ…Ø§Øª delay ØµØ±ÙŠØ­Ø©"""
    free_delay = idle_duration_ns - (4.0 * gate_1q_ns)
    if free_delay < 20.0:
        return []
    q_ref = f"{reg_name}[{qubit}]"
    d_edge = max(1, round(free_delay * 0.125))
    d_mid = max(1, round(free_delay * 0.25))
    return [
        f"// [QA(YD+SM)-XY4] Verified Idle Window on {q_ref} ({round(idle_duration_ns)}ns, net_gain={advantage})",
        f"delay[{d_edge}ns] {q_ref};",
        f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};",
        f"y {q_ref};",
        f"delay[{d_mid}ns] {q_ref};",
        f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};",
        f"y {q_ref};",
        f"delay[{d_edge}ns] {q_ref};",
    ]

def schedule_and_shield(parsed: ParsedCircuit, profile: QPUCalibrationProfile, dd_scheme: str = "XY4") -> tuple[list[str], list[IdleWindow], float]:
    """ÙŠØ¬Ø¯ÙˆÙ„ Ø§Ù„Ø¯Ø§Ø¦Ø±Ø© Ø²Ù…Ù†ÙŠØ§Ù‹ (ASAP) ÙˆÙŠØ­Ù‚Ù† XY4 ÙÙ‚Ø· ÙÙŠ Ù†ÙˆØ§ÙØ° Ø§Ù„Ø®Ù…ÙˆÙ„ Ø§Ù„ØªÙŠ ØªØ¬ØªØ§Ø² Ø§Ø®ØªØ¨Ø§Ø± Ø¯Ø§Ù„Ø© Ø§Ù„Ù…Ø±Ø´Ø­"""
    qubit_clocks = [0.0] * parsed.num_qubits
    emitted_lines = list(parsed.header_lines)
    idle_windows: list[IdleWindow] = []

    for inst in parsed.instructions:
        if not inst.qubits:
            emitted_lines.append(inst.raw)
            continue

        if inst.is_directive:
            sync_time = max(qubit_clocks[q] for q in inst.qubits)
            if inst.op == "delay" and len(inst.qubits) == 1:
            q = inst.qubits[0]
            m = __import__("re").search(r"delay\[(\d+(?:\.\d+)?)(ns|us)\]", inst.raw)
            dur = float(m.group(1)) * (1000.0 if m.group(2) == "us" else 1.0) if m else 0.0
            beneficial, adv = is_dd_physically_beneficial(dur, profile, dd_scheme)
            if beneficial:
                synth = synthesize_xy8_sequence if dd_scheme.upper() == "XY8" else (synthesize_cpmg_sequence if dd_scheme.upper() == "CPMG" else synthesize_xy4_sequence)
                dd_ops = synth(parsed.reg_name, q, dur, profile.gate_time_1q_ns, adv)
                if dd_ops:
                    emitted_lines.extend(dd_ops)
                    idle_windows.append(IdleWindow(q, qubit_clocks[q], qubit_clocks[q] + dur, dur, adv))
                    qubit_clocks[q] += dur
                    continue
            emitted_lines.append(inst.raw)
            qubit_clocks[q] += dur
            continue
        for q in inst.qubits:
                gap = sync_time - qubit_clocks[q]
                beneficial, adv = is_dd_physically_beneficial(gap, profile)
                if beneficial and inst.op == "barrier":
                    dd_ops = synthesize_xy4_sequence(parsed.reg_name, q, gap, profile.gate_time_1q_ns, adv)
                    if dd_ops:
                        emitted_lines.extend(dd_ops)
                        idle_windows.append(IdleWindow(q, qubit_clocks[q], sync_time, gap, adv))
                qubit_clocks[q] = sync_time
            emitted_lines.append(inst.raw)
            continue

        gate_dur = profile.gate_time_2q_ns if inst.is_two_qubit else profile.gate_time_1q_ns
        start_t = max(qubit_clocks[q] for q in inst.qubits)

        if inst.op == "delay" and len(inst.qubits) == 1:
            q = inst.qubits[0]
            m = __import__("re").search(r"delay\[(\d+(?:\.\d+)?)(ns|us)\]", inst.raw)
            dur = float(m.group(1)) * (1000.0 if m.group(2) == "us" else 1.0) if m else 0.0
            beneficial, adv = is_dd_physically_beneficial(dur, profile, dd_scheme)
            if beneficial:
                synth = synthesize_xy8_sequence if dd_scheme.upper() == "XY8" else (synthesize_cpmg_sequence if dd_scheme.upper() == "CPMG" else synthesize_xy4_sequence)
                dd_ops = synth(parsed.reg_name, q, dur, profile.gate_time_1q_ns, adv)
                if dd_ops:
                    emitted_lines.extend(dd_ops)
                    idle_windows.append(IdleWindow(q, qubit_clocks[q], qubit_clocks[q] + dur, dur, adv))
                    qubit_clocks[q] += dur
                    continue
            emitted_lines.append(inst.raw)
            qubit_clocks[q] += dur
            continue
        for q in inst.qubits:
            idle_gap = start_t - qubit_clocks[q]
            beneficial, adv = is_dd_physically_beneficial(idle_gap, profile)
            if beneficial:
                dd_ops = synthesize_xy4_sequence(parsed.reg_name, q, idle_gap, profile.gate_time_1q_ns, adv)
                if dd_ops:
                    emitted_lines.extend(dd_ops)
                    idle_windows.append(IdleWindow(q, qubit_clocks[q], start_t, idle_gap, adv))

        emitted_lines.append(inst.raw)
        end_t = start_t + gate_dur
        if inst.op == "delay" and len(inst.qubits) == 1:
            q = inst.qubits[0]
            m = __import__("re").search(r"delay\[(\d+(?:\.\d+)?)(ns|us)\]", inst.raw)
            dur = float(m.group(1)) * (1000.0 if m.group(2) == "us" else 1.0) if m else 0.0
            beneficial, adv = is_dd_physically_beneficial(dur, profile, dd_scheme)
            if beneficial:
                synth = synthesize_xy8_sequence if dd_scheme.upper() == "XY8" else (synthesize_cpmg_sequence if dd_scheme.upper() == "CPMG" else synthesize_xy4_sequence)
                dd_ops = synth(parsed.reg_name, q, dur, profile.gate_time_1q_ns, adv)
                if dd_ops:
                    emitted_lines.extend(dd_ops)
                    idle_windows.append(IdleWindow(q, qubit_clocks[q], qubit_clocks[q] + dur, dur, adv))
                    qubit_clocks[q] += dur
                    continue
            emitted_lines.append(inst.raw)
            qubit_clocks[q] += dur
            continue
        for q in inst.qubits:
            qubit_clocks[q] = end_t

    total_circuit_time_ns = max(qubit_clocks) if qubit_clocks else 0.0
    return emitted_lines, idle_windows, total_circuit_time_ns

def synthesize_xy8_sequence(reg_name: str, qubit: int, idle_duration_ns: float, gate_1q_ns: float, advantage: float) -> list[str]:
    """Generate XY8 sequence (8 pulses: X-Y-X-Y-Y-X-Y-X) with explicit delays."""
    free_delay = idle_duration_ns - (8.0 * gate_1q_ns)
    if free_delay < 20.0:
        return []
    q_ref = f"{reg_name}[{qubit}]"
    d_edge = max(1, round(free_delay * 0.0625))
    d_mid = max(1, round(free_delay * 0.125))
    return [
        f"// [QA(YD+SM)-XY8] Verified Idle Window on {q_ref} ({round(idle_duration_ns)}ns, net_gain={advantage})",
        f"delay[{d_edge}ns] {q_ref};",
        f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};",
        f"y {q_ref};",
        f"delay[{d_mid}ns] {q_ref};",
        f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};",
        f"y {q_ref};",
        f"delay[{d_mid}ns] {q_ref};",
        f"y {q_ref};",
        f"delay[{d_mid}ns] {q_ref};",
        f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};",
        f"y {q_ref};",
        f"delay[{d_mid}ns] {q_ref};",
        f"x {q_ref};",
        f"delay[{d_edge}ns] {q_ref};",
    ]


def synthesize_cpmg_sequence(reg_name: str, qubit: int, idle_duration_ns: float, gate_1q_ns: float, advantage: float) -> list[str]:
    """Generate CPMG sequence (4 pulses: X-X-X-X) with explicit delays."""
    free_delay = idle_duration_ns - (4.0 * gate_1q_ns)
    if free_delay < 20.0:
        return []
    q_ref = f"{reg_name}[{qubit}]"
    d_edge = max(1, round(free_delay * 0.125))
    d_mid = max(1, round(free_delay * 0.25))
    return [
        f"// [QA(YD+SM)-CPMG] Verified Idle Window on {q_ref} ({round(idle_duration_ns)}ns, net_gain={advantage})",
        f"delay[{d_edge}ns] {q_ref};",
        f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};",
        f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};",
        f"x {q_ref};",
        f"delay[{d_mid}ns] {q_ref};",
        f"x {q_ref};",
        f"delay[{d_edge}ns] {q_ref};",
    ]


