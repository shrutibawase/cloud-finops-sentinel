"""
Statistical Telemetry Percentile Calculator (P50 / P95 / P99)
Computes deterministic utilization percentiles over hourly CPU and RAM time-series
to distinguish brief traffic bursts from sustained capacity demand.
Author: Shruti Bawase
"""

import math
from dataclasses import dataclass
from typing import List, Dict, Any


@dataclass
class UtilizationStats:
    sample_count: int
    min_pct: float
    p50_pct: float
    p95_pct: float
    p99_pct: float
    max_pct: float
    mean_pct: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sample_count": self.sample_count,
            "min_pct": self.min_pct,
            "p50_pct": self.p50_pct,
            "p95_pct": self.p95_pct,
            "p99_pct": self.p99_pct,
            "max_pct": self.max_pct,
            "mean_pct": self.mean_pct,
        }


class PercentileAnalyzer:
    """Computes linear-interpolated percentiles for cloud utilization metrics."""

    @staticmethod
    def percentile(values: List[float], pct: float) -> float:
        if not values:
            return 0.0
        if not 0.0 <= pct <= 100.0:
            raise ValueError(f"Percentile must be between 0 and 100, got {pct}.")

        sorted_vals = sorted(float(v) for v in values)
        if len(sorted_vals) == 1:
            return round(sorted_vals[0], 2)

        rank = (pct / 100.0) * (len(sorted_vals) - 1)
        lower_idx = int(math.floor(rank))
        upper_idx = int(math.ceil(rank))
        weight = rank - lower_idx

        interpolated = sorted_vals[lower_idx] + weight * (sorted_vals[upper_idx] - sorted_vals[lower_idx])
        return round(interpolated, 2)

    @classmethod
    def summarize_series(cls, samples: List[float]) -> UtilizationStats:
        if not samples:
            return UtilizationStats(0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

        clean = [max(0.0, min(100.0, float(x))) for x in samples]
        mean_val = round(sum(clean) / len(clean), 2)

        return UtilizationStats(
            sample_count=len(clean),
            min_pct=round(min(clean), 2),
            p50_pct=cls.percentile(clean, 50.0),
            p95_pct=cls.percentile(clean, 95.0),
            p99_pct=cls.percentile(clean, 99.0),
            max_pct=round(max(clean), 2),
            mean_pct=mean_val,
        )
