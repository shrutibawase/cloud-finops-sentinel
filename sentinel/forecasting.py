"""
FinOps Multi-Scenario Cloud OPEX Cost Forecaster
Projects 12-month cloud run-rate trajectories comparing Unmitigated Organic Growth
against Active Sentinel Optimization across waste reaping, rightsizing, and scheduling.
Author: Shruti Bawase
"""

from typing import Dict, Any, List


class CostForecastSimulator:
    """Projects monthly and 12-month cumulative cloud OPEX under FinOps governance."""

    def simulate_12_month_trajectory(
        self,
        current_monthly_baseline_usd: float,
        identified_monthly_savings_usd: float,
        organic_monthly_growth_rate: float = 0.025,
        months: int = 12
    ) -> Dict[str, Any]:
        """
        Compares unmitigated compounded monthly run-rate vs FinOps-optimized trajectory.
        """
        if current_monthly_baseline_usd <= 0:
            raise ValueError("Baseline monthly spend must be positive.")

        savings_ratio = min(0.85, max(0.0, identified_monthly_savings_usd / current_monthly_baseline_usd))
        monthly_breakdown: List[Dict[str, Any]] = []
        cumulative_baseline = 0.0
        cumulative_optimized = 0.0

        for m in range(1, months + 1):
            unmitigated = current_monthly_baseline_usd * ((1.0 + organic_monthly_growth_rate) ** (m - 1))
            optimized = unmitigated * (1.0 - savings_ratio)
            cumulative_baseline += unmitigated
            cumulative_optimized += optimized

            monthly_breakdown.append({
                "month": m,
                "unmitigated_usd": round(unmitigated, 2),
                "optimized_usd": round(optimized, 2),
                "monthly_saved_usd": round(unmitigated - optimized, 2),
            })

        total_saved = round(cumulative_baseline - cumulative_optimized, 2)
        return {
            "months": months,
            "organic_monthly_growth_pct": round(organic_monthly_growth_rate * 100, 2),
            "opex_reduction_pct": round(savings_ratio * 100, 1),
            "cumulative_unmitigated_usd": round(cumulative_baseline, 2),
            "cumulative_optimized_usd": round(cumulative_optimized, 2),
            "cumulative_savings_usd": total_saved,
            "trajectory": monthly_breakdown,
        }
