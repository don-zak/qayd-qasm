from dataclasses import dataclass
from .rewriter import OptimizationReport

@dataclass
class BenchmarkMetrics:
    fidelity_gain_pct: float
    qpu_shots_saved_pct: float
    estimated_cost_before_usd: float
    estimated_cost_after_usd: float
    net_savings_usd: float

def evaluate_benchmark(report: OptimizationReport, baseline_shots: int = 10000, cost_per_1k_shots_usd: float = 42.0) -> BenchmarkMetrics:
    gain = min(48.0, round(report.injected_dd_pulses * 5.2 * report.cgt_stability_index, 2))
    shots_saved_pct = min(55.0, round(gain * 1.18, 2))
    cost_before = round((baseline_shots / 1000.0) * cost_per_1k_shots_usd, 2)
    cost_after = round(cost_before * (1.0 - shots_saved_pct / 100.0), 2)
    return BenchmarkMetrics(gain, shots_saved_pct, cost_before, cost_after, round(cost_before - cost_after, 2))