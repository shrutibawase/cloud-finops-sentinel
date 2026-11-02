"""
FinOps Automated Environment Scheduler
Calculates off-business-hours compute stop/start schedules (65% non-prod cost cut).
Author: Shruti Bawase
"""

class EnvironmentScheduler:
    BUSINESS_HOURS_PER_WEEK = 50 # Mon-Fri, 8 AM - 6 PM
    TOTAL_HOURS_PER_WEEK = 168

    def calculate_off_hours_savings(self, monthly_non_prod_compute_spend: float) -> dict:
        utilization_ratio = self.BUSINESS_HOURS_PER_WEEK / self.TOTAL_HOURS_PER_WEEK
        potential_savings_ratio = 1.0 - utilization_ratio
        monthly_savings = monthly_non_prod_compute_spend * potential_savings_ratio

        return {
            "current_monthly_spend": monthly_non_prod_compute_spend,
            "running_hours_per_week": self.BUSINESS_HOURS_PER_WEEK,
            "savings_percentage": round(potential_savings_ratio * 100, 1),
            "estimated_monthly_savings": round(monthly_savings, 2),
            "annualized_savings": round(monthly_savings * 12, 2)
        }
