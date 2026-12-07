"""
Multi-Cloud Compute Rightsizing Engine (Azure VMs & AWS EC2)
Analyzes 30-day CPU/RAM utilization time-series via P95/P99 percentiles,
maps safe SKU downgrades from MultiCloudPricingCatalog, and scores risk.
Author: Shruti Bawase
"""

from typing import List, Dict, Any, Optional
from sentinel.pricing_catalog import MultiCloudPricingCatalog
from sentinel.telemetry.percentile_analyzer import PercentileAnalyzer


SKU_DOWNGRADE_PATH: Dict[str, List[str]] = {
    "Standard_D8s_v5": ["Standard_D4s_v5", "Standard_D2s_v5"],
    "Standard_D4s_v5": ["Standard_D2s_v5"],
    "Standard_E4s_v5": ["Standard_B2ms"],
    "m6i.2xlarge": ["m6i.xlarge", "m6i.large"],
    "m6i.xlarge": ["m6i.large", "t3.medium"],
}


class ComputeRightsizer:
    """
    Identifies over-provisioned compute instances with sustained P95 utilization headroom.
    """

    def __init__(self, cpu_p95_threshold: float = 35.0, mem_p95_threshold: float = 45.0):
        self.cpu_p95_threshold = cpu_p95_threshold
        self.mem_p95_threshold = mem_p95_threshold

    def _raw_compute_inventory(self) -> List[Dict[str, Any]]:
        return [
            {
                "vm_name": "vm-batch-processor-prod",
                "cloud": "azure",
                "sku_name": "Standard_D8s_v5",
                "cpu_samples": [9.0, 11.4, 12.1, 13.8, 14.2, 10.5, 11.9, 14.0, 13.1, 14.5],
                "mem_samples": [18.0, 19.5, 20.1, 21.4, 22.8, 19.9, 21.0, 22.2, 22.5, 23.0],
                "tags": {"Environment": "prod"},
            },
            {
                "vm_name": "vm-uat-api-gateway",
                "cloud": "azure",
                "sku_name": "Standard_E4s_v5",
                "cpu_samples": [5.2, 6.1, 7.3, 8.0, 8.5, 6.8, 7.1, 8.2, 8.4, 8.7],
                "mem_samples": [14.0, 15.2, 16.0, 17.5, 18.0, 16.4, 17.1, 17.8, 18.1, 18.3],
                "tags": {"Environment": "uat"},
            },
            {
                "vm_name": "ec2-etl-worker-staging",
                "cloud": "aws",
                "sku_name": "m6i.2xlarge",
                "cpu_samples": [10.0, 12.0, 13.5, 15.0, 18.2, 11.4, 14.1, 16.5, 17.0, 18.5],
                "mem_samples": [22.0, 24.0, 25.5, 27.1, 29.0, 25.0, 26.2, 27.5, 28.0, 29.4],
                "tags": {"Environment": "staging"},
            },
            {
                "vm_name": "vm-highload-db-prod",
                "cloud": "azure",
                "sku_name": "Standard_D4s_v5",
                "cpu_samples": [62.0, 68.5, 71.0, 74.2, 79.0, 65.0, 70.1, 75.0, 78.4, 82.0],
                "mem_samples": [70.0, 72.0, 75.0, 78.0, 81.5, 74.0, 76.0, 79.0, 80.0, 83.0],
                "tags": {"Environment": "prod"},
            },
        ]

    @staticmethod
    def _format_sku_label(sku_name: str) -> str:
        info = MultiCloudPricingCatalog.get_compute_sku_info(sku_name)
        return f"{sku_name} ({info['vcpus']} vCPUs, {info['ram_gb']}GB RAM)"

    def evaluate_rightsizing(self, cloud_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        recommendations: List[Dict[str, Any]] = []

        for vm in self._raw_compute_inventory():
            if cloud_filter and vm["cloud"].lower() != cloud_filter.lower():
                continue

            cpu_stats = PercentileAnalyzer.summarize_series(vm["cpu_samples"])
            mem_stats = PercentileAnalyzer.summarize_series(vm["mem_samples"])

            # Only downsize if both P95 CPU & RAM are safely below thresholds
            if cpu_stats.p95_pct > self.cpu_p95_threshold or mem_stats.p95_pct > self.mem_p95_threshold:
                continue

            current_sku = vm["sku_name"]
            candidates = SKU_DOWNGRADE_PATH.get(current_sku, [])
            if not candidates:
                continue

            # Conservative 1-step downgrade when P99 > 20%, aggressive 2-step if P99 <= 15%
            target_sku = candidates[-1] if (len(candidates) > 1 and cpu_stats.p99_pct <= 15.0 and mem_stats.p99_pct <= 25.0) else candidates[0]

            cur_info = MultiCloudPricingCatalog.get_compute_sku_info(current_sku)
            rec_info = MultiCloudPricingCatalog.get_compute_sku_info(target_sku)

            cur_cost = float(cur_info["monthly_usd"])
            opt_cost = float(rec_info["monthly_usd"])
            savings = round(max(0.0, cur_cost - opt_cost), 2)

            risk = "LOW" if cpu_stats.p99_pct < 25.0 else "MEDIUM"

            recommendations.append({
                "vm_name": vm["vm_name"],
                "cloud": vm["cloud"],
                "current_sku_id": current_sku,
                "recommended_sku_id": target_sku,
                "current_sku": self._format_sku_label(current_sku),
                "recommended_sku": self._format_sku_label(target_sku),
                "p95_cpu_percent": cpu_stats.p95_pct,
                "p99_cpu_percent": cpu_stats.p99_pct,
                "p95_memory_percent": mem_stats.p95_pct,
                "p99_memory_percent": mem_stats.p99_pct,
                "current_monthly_cost": cur_cost,
                "optimized_monthly_cost": opt_cost,
                "monthly_savings": savings,
                "risk_level": risk,
            })

        return recommendations
