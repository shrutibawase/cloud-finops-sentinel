"""
Kubernetes Container Resource Slack & Rightsizing Engine
Compares pod CPU (millicores) and Memory (MiB) requests against P95 telemetry
with configurable safety headroom multipliers to eliminate cluster bin-packing waste.
Author: Shruti Bawase
"""

from typing import List, Dict, Any
from sentinel.telemetry.percentile_analyzer import PercentileAnalyzer


# Reference AKS / EKS worker node amortized monthly costs per vCPU & GiB RAM
COST_PER_VCPU_MONTH_USD = 24.50
COST_PER_GIB_MONTH_USD = 3.20


class KubernetesRightsizer:
    """Computes container CPU/Memory request rightsizing and dollar slack savings."""

    def __init__(self, safety_multiplier: float = 1.25, min_cpu_m: int = 100, min_mem_mi: int = 128):
        self.safety_multiplier = safety_multiplier
        self.min_cpu_m = min_cpu_m
        self.min_mem_mi = min_mem_mi

    def _raw_workloads(self) -> List[Dict[str, Any]]:
        return [
            {
                "namespace": "production",
                "deployment": "checkout-worker",
                "replicas": 6,
                "requested_cpu_m": 2000,
                "requested_mem_mi": 4096,
                "cpu_usage_m_samples": [280, 310, 340, 390, 420, 350, 365, 405, 415, 430],
                "mem_usage_mi_samples": [820, 860, 910, 950, 980, 890, 920, 940, 960, 990],
            },
            {
                "namespace": "staging",
                "deployment": "fraud-scoring-api",
                "replicas": 4,
                "requested_cpu_m": 1000,
                "requested_mem_mi": 2048,
                "cpu_usage_m_samples": [120, 135, 140, 155, 180, 145, 150, 165, 175, 182],
                "mem_usage_mi_samples": [450, 480, 500, 520, 540, 490, 510, 530, 535, 550],
            },
            {
                "namespace": "production",
                "deployment": "core-auth-gateway",
                "replicas": 3,
                "requested_cpu_m": 500,
                "requested_mem_mi": 512,
                "cpu_usage_m_samples": [390, 410, 430, 450, 470, 420, 440, 460, 465, 475],
                "mem_usage_mi_samples": [380, 400, 420, 435, 450, 410, 425, 440, 445, 460],
            },
        ]

    @staticmethod
    def _round_up(value: float, step: int) -> int:
        return int(((value + step - 1) // step) * step)

    def evaluate_workloads(self) -> List[Dict[str, Any]]:
        recommendations: List[Dict[str, Any]] = []

        for wl in self._raw_workloads():
            p95_cpu = PercentileAnalyzer.percentile(wl["cpu_usage_m_samples"], 95.0)
            p95_mem = PercentileAnalyzer.percentile(wl["mem_usage_mi_samples"], 95.0)

            target_cpu = max(self.min_cpu_m, self._round_up(p95_cpu * self.safety_multiplier, 50))
            target_mem = max(self.min_mem_mi, self._round_up(p95_mem * self.safety_multiplier, 64))

            cpu_saved_m = max(0, wl["requested_cpu_m"] - target_cpu)
            mem_saved_mi = max(0, wl["requested_mem_mi"] - target_mem)

            if cpu_saved_m < 100 and mem_saved_mi < 256:
                continue

            replicas = wl["replicas"]
            cpu_dollars = ((cpu_saved_m * replicas) / 1000.0) * COST_PER_VCPU_MONTH_USD
            mem_dollars = ((mem_saved_mi * replicas) / 1024.0) * COST_PER_GIB_MONTH_USD
            total_savings = round(cpu_dollars + mem_dollars, 2)

            recommendations.append({
                "namespace": wl["namespace"],
                "deployment": wl["deployment"],
                "replicas": replicas,
                "current_requests": {"cpu": f"{wl['requested_cpu_m']}m", "memory": f"{wl['requested_mem_mi']}Mi"},
                "recommended_requests": {"cpu": f"{target_cpu}m", "memory": f"{target_mem}Mi"},
                "p95_cpu_m": p95_cpu,
                "p95_mem_mi": p95_mem,
                "monthly_savings": total_savings,
            })

        return recommendations
