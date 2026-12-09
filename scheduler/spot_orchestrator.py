"""
Spot & Preemptible Capacity Savings Allocator
Identifies stateless batch, CI runner, and worker node pools eligible for
Azure Spot / AWS EC2 Spot placement with On-Demand fallback guardrails.
Author: Shruti Bawase
"""

from typing import List, Dict, Any


SPOT_DISCOUNT_BY_CLOUD = {
    "azure": 0.72,  # Average 72% discount vs Pay-As-You-Go
    "aws": 0.68,    # Average 68% discount vs On-Demand
}


class SpotAllocator:
    """Evaluates workload fault-tolerance and eviction risk for Spot migration."""

    def __init__(self, max_eviction_rate_pct: float = 10.0):
        self.max_eviction_rate_pct = max_eviction_rate_pct

    def evaluate_spot_candidates(self, workloads: List[Dict[str, Any]]) -> Dict[str, Any]:
        eligible: List[Dict[str, Any]] = []
        excluded: List[Dict[str, Any]] = []
        total_monthly_savings = 0.0

        for wl in workloads:
            name = wl.get("name", "unknown")
            cloud = str(wl.get("cloud", "azure")).lower()
            stateless = bool(wl.get("stateless", False))
            eviction_rate = float(wl.get("region_eviction_rate_pct", 5.0))
            on_demand_cost = float(wl.get("monthly_cost", 0.0))

            if not stateless:
                excluded.append({"name": name, "reason": "Stateful workload requires guaranteed On-Demand SLA"})
                continue
            if eviction_rate > self.max_eviction_rate_pct:
                excluded.append({
                    "name": name,
                    "reason": f"Regional Spot eviction rate ({eviction_rate}%) exceeds cap ({self.max_eviction_rate_pct}%)"
                })
                continue

            discount = SPOT_DISCOUNT_BY_CLOUD.get(cloud, 0.65)
            # Reserve 20% On-Demand base capacity for high availability fallback
            spot_fraction = 0.80
            monthly_saved = round(on_demand_cost * spot_fraction * discount, 2)
            total_monthly_savings += monthly_saved

            eligible.append({
                "name": name,
                "cloud": cloud,
                "spot_mix": "80% Spot / 20% On-Demand Base",
                "eviction_rate_pct": eviction_rate,
                "current_monthly_cost": on_demand_cost,
                "estimated_monthly_savings": monthly_saved,
            })

        return {
            "eligible_count": len(eligible),
            "excluded_count": len(excluded),
            "total_monthly_savings": round(total_monthly_savings, 2),
            "total_annual_savings": round(total_monthly_savings * 12, 2),
            "eligible": eligible,
            "excluded": excluded,
        }
