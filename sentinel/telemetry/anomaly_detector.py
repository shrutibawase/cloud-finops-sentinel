"""
FinOps Daily Cloud Spend Anomaly Detector
Uses rolling baseline mean/standard deviation (Z-Score) and Exponentially Weighted
Moving Average (EWMA) to catch runaway OPEX spikes before end-of-month invoices arrive.
Author: Shruti Bawase
"""

import math
from typing import List, Dict, Any


class SpendAnomalyDetector:
    """Detects statistically significant daily spend spikes across cloud services."""

    def __init__(self, z_score_threshold: float = 2.5, min_delta_usd: float = 100.0):
        self.z_score_threshold = z_score_threshold
        self.min_delta_usd = min_delta_usd

    @staticmethod
    def compute_ewma(series: List[float], alpha: float = 0.3) -> float:
        if not series:
            return 0.0
        ewma = float(series[0])
        for val in series[1:]:
            ewma = alpha * float(val) + (1.0 - alpha) * ewma
        return round(ewma, 2)

    def evaluate_daily_spend(
        self,
        service_name: str,
        historical_daily_usd: List[float],
        latest_daily_usd: float
    ) -> Dict[str, Any]:
        if len(historical_daily_usd) < 3:
            raise ValueError("At least 3 historical daily samples are required for anomaly detection.")

        n = len(historical_daily_usd)
        mean = sum(historical_daily_usd) / n
        variance = sum((x - mean) ** 2 for x in historical_daily_usd) / n
        stddev = math.sqrt(variance)
        ewma = self.compute_ewma(historical_daily_usd)

        delta_usd = round(latest_daily_usd - mean, 2)
        if stddev > 0:
            z_score = round((latest_daily_usd - mean) / stddev, 2)
        else:
            z_score = 10.0 if delta_usd > self.min_delta_usd else 0.0

        is_anomaly = (z_score >= self.z_score_threshold) and (delta_usd >= self.min_delta_usd)
        severity = "CRITICAL" if z_score >= 4.0 else ("HIGH" if is_anomaly else "NORMAL")

        return {
            "service": service_name,
            "baseline_mean_usd": round(mean, 2),
            "baseline_ewma_usd": ewma,
            "stddev_usd": round(stddev, 2),
            "latest_daily_usd": round(latest_daily_usd, 2),
            "delta_usd": delta_usd,
            "z_score": z_score,
            "is_anomaly": is_anomaly,
            "severity": severity,
        }
