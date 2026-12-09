"""
FinOps Automated Environment Scheduler
Calculates off-business-hours compute savings and evaluates safe START/STOP
schedule actions honoring production isolation, freeze windows, and override tags.
Author: Shruti Bawase
"""

from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from scheduler.cron_calendar import BusinessCalendar


class EnvironmentScheduler:
    BUSINESS_HOURS_PER_WEEK = 50  # Mon-Fri, 8 AM - 6 PM
    TOTAL_HOURS_PER_WEEK = 168
    PROTECTED_ENVIRONMENTS = {"prod", "production"}

    def __init__(self, calendar: Optional[BusinessCalendar] = None):
        self.calendar = calendar or BusinessCalendar(start_hour_local=8, end_hour_local=18)

    def calculate_off_hours_savings(self, monthly_non_prod_compute_spend: float) -> Dict[str, Any]:
        utilization_ratio = self.BUSINESS_HOURS_PER_WEEK / self.TOTAL_HOURS_PER_WEEK
        potential_savings_ratio = 1.0 - utilization_ratio
        monthly_savings = monthly_non_prod_compute_spend * potential_savings_ratio

        return {
            "current_monthly_spend": monthly_non_prod_compute_spend,
            "running_hours_per_week": self.BUSINESS_HOURS_PER_WEEK,
            "savings_percentage": round(potential_savings_ratio * 100, 1),
            "estimated_monthly_savings": round(monthly_savings, 2),
            "annualized_savings": round(monthly_savings * 12, 2),
        }

    def evaluate_schedule_plan(
        self,
        workloads: List[Dict[str, Any]],
        evaluated_at_utc: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Determines START / STOP / HOLD actions per compute instance or AKS node pool.
        """
        ts = evaluated_at_utc or datetime.now(timezone.utc)
        in_business_hours = self.calendar.is_business_hours(ts)
        decisions: List[Dict[str, Any]] = []

        for item in workloads:
            name = item.get("name", "unknown")
            env = str(item.get("environment", "dev")).lower()
            tags = item.get("tags", {})
            power_state = str(item.get("power_state", "running")).lower()

            if env in self.PROTECTED_ENVIRONMENTS:
                action = "HOLD_RUNNING"
                reason = "Production environment strictly exempt from automated shutdown"
            elif str(tags.get("AutoShutdown", "true")).lower() == "false":
                action = "HOLD_RUNNING"
                reason = "Explicit AutoShutdown=false opt-out tag present"
            else:
                freeze_name = self.calendar.active_freeze_window(ts, env)
                if freeze_name:
                    action = "HOLD_RUNNING"
                    reason = f"Blocked by active change freeze window '{freeze_name}'"
                elif in_business_hours:
                    action = "START" if power_state == "stopped" else "NOOP_RUNNING"
                    reason = "Within configured business hours"
                else:
                    action = "STOP" if power_state == "running" else "NOOP_STOPPED"
                    reason = "Outside business hours (off-hours OPEX reduction window)"

            decisions.append({
                "name": name,
                "environment": env,
                "current_state": power_state,
                "recommended_action": action,
                "reason": reason,
            })

        return decisions
