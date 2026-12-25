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
    """
    يحسب التوفير في عدد المحاولات (Shots) استناداً إلى قانون التباين الإحصائي للمتوقعات الكمومية:
    الخطأ الإحصائي يتناسب عكسياً مع (F * sqrt(N))، وبالتالي فإن رفع الدقة من F_raw إلى F_sh
    يقلص عدد المحاولات المطلوبة لنفس دقة القياس بنسبة: 1 - (F_raw / F_sh)^2
    """
    f_raw = max(0.01, report.raw_fidelity_pct / 100.0)
    f_sh = max(f_raw, report.shielded_fidelity_pct / 100.0)
    shots_saved_ratio = max(0.0, 1.0 - ((f_raw / f_sh) ** 2))
    shots_saved_pct = round(shots_saved_ratio * 100.0, 2)

    cost_before = round((baseline_shots / 1000.0) * cost_per_1k_shots_usd, 2)
    cost_after = round(cost_before * (1.0 - shots_saved_ratio), 2)
    return BenchmarkMetrics(
        fidelity_gain_pct=report.net_fidelity_gain_pct,
        qpu_shots_saved_pct=shots_saved_pct,
        estimated_cost_before_usd=cost_before,
        estimated_cost_after_usd=cost_after,
        net_savings_usd=round(cost_before - cost_after, 2),
    )