"""
FinOps Reserved Instance (RI) & Savings Plan Coverage Analyzer
Evaluates compute baseline stability, current RI utilization, Effective Savings Rate (ESR),
and optimal 1-year / 3-year commitment purchase recommendations across Azure & AWS.
Author: Shruti Bawase
"""

from typing import Dict, Any, List


COMMITMENT_DISCOUNTS = {
    "1yr_no_upfront": 0.36,
    "3yr_no_upfront": 0.56,
}


class CommitmentAnalyzer:
    """Evaluates Reserved Instance utilization and on-demand coverage gaps."""

    def analyze_commitments(
        self,
        steady_state_on_demand_monthly: float,
        existing_ri_committed_monthly: float,
        existing_ri_utilization_pct: float = 96.0,
        term: str = "1yr_no_upfront",
        target_coverage_pct: float = 80.0
    ) -> Dict[str, Any]:
        """
        Computes net savings opportunities when converting steady-state on-demand compute
        into 1-year or 3-year Savings Plans / Reserved Instances.
        """
        if term not in COMMITMENT_DISCOUNTS:
            raise ValueError(f"Unsupported commitment term '{term}'. Choose from {list(COMMITMENT_DISCOUNTS.keys())}.")

        discount = COMMITMENT_DISCOUNTS[term]
        total_compute_footprint = steady_state_on_demand_monthly + existing_ri_committed_monthly
        current_coverage_pct = (
            round((existing_ri_committed_monthly / total_compute_footprint) * 100.0, 2)
            if total_compute_footprint > 0 else 0.0
        )

        # Target committed spend = target_coverage_pct% of total compute footprint
        desired_committed_spend = total_compute_footprint * (target_coverage_pct / 100.0)
        uncovered_gap_monthly = max(0.0, desired_committed_spend - existing_ri_committed_monthly)

        projected_monthly_savings = round(uncovered_gap_monthly * discount, 2)
        projected_annual_savings = round(projected_monthly_savings * 12, 2)

        waste_warnings: List[str] = []
        if existing_ri_utilization_pct < 85.0:
            waste_warnings.append(
                f"Existing RI utilization is {existing_ri_utilization_pct}% (<85% threshold); "
                "reallocate or exchange unused reservations before purchasing new commitments."
            )

        return {
            "term": term,
            "discount_rate_pct": round(discount * 100, 1),
            "current_coverage_pct": current_coverage_pct,
            "target_coverage_pct": target_coverage_pct,
            "existing_ri_utilization_pct": existing_ri_utilization_pct,
            "recommended_additional_commitment_monthly": round(uncovered_gap_monthly, 2),
            "projected_monthly_savings": projected_monthly_savings,
            "projected_annual_savings": projected_annual_savings,
            "waste_warnings": waste_warnings,
        }
