"""
Automated Unit Test Suite for Scheduling, Spot Allocation, Spend Anomaly Detection & Forecasting
Author: Shruti Bawase
"""

import unittest
from datetime import datetime, date, timezone

from scheduler.cron_calendar import BusinessCalendar, FreezeWindow
from scheduler.auto_stop_start import EnvironmentScheduler
from scheduler.spot_orchestrator import SpotAllocator
from sentinel.telemetry.anomaly_detector import SpendAnomalyDetector
from sentinel.forecasting import CostForecastSimulator


class TestSchedulerAndForecasting(unittest.TestCase):

    def test_business_calendar_holidays_weekends_and_freeze(self):
        fw = FreezeWindow(
            name="Release-Freeze-Q4",
            start_utc=datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc),
            end_utc=datetime(2026, 12, 12, 23, 59, tzinfo=timezone.utc),
            environments={"uat", "prod"}
        )
        cal = BusinessCalendar(
            start_hour_local=8,
            end_hour_local=18,
            utc_offset_hours=0.0,
            holidays={date(2026, 12, 25)},
            freeze_windows=[fw]
        )

        # Wednesday 10:00 UTC -> active business hours
        self.assertTrue(cal.is_business_hours(datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)))
        # Wednesday 21:00 UTC -> outside business hours
        self.assertFalse(cal.is_business_hours(datetime(2026, 12, 9, 21, 0, tzinfo=timezone.utc)))
        # Saturday -> weekend
        self.assertFalse(cal.is_business_hours(datetime(2026, 12, 5, 11, 0, tzinfo=timezone.utc)))
        # Holiday -> closed
        self.assertFalse(cal.is_business_hours(datetime(2026, 12, 25, 11, 0, tzinfo=timezone.utc)))
        # Active freeze check
        self.assertEqual(cal.active_freeze_window(datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc), "uat"), "Release-Freeze-Q4")
        self.assertIsNone(cal.active_freeze_window(datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc), "dev"))

    def test_environment_scheduler_guardrails_and_actions(self):
        fw = FreezeWindow(
            name="UAT-Perf-Run",
            start_utc=datetime(2026, 12, 9, 20, 0, tzinfo=timezone.utc),
            end_utc=datetime(2026, 12, 9, 23, 59, tzinfo=timezone.utc),
            environments={"uat"}
        )
        sched = EnvironmentScheduler(BusinessCalendar(freeze_windows=[fw]))

        workloads = [
            {"name": "dev-vm-01", "environment": "dev", "power_state": "running"},
            {"name": "dev-vm-optout", "environment": "dev", "power_state": "running", "tags": {"AutoShutdown": "false"}},
            {"name": "uat-api-01", "environment": "uat", "power_state": "running"},
            {"name": "prod-db-01", "environment": "prod", "power_state": "running"},
        ]

        # Off-hours evaluation (22:00 UTC)
        off_hours_plan = sched.evaluate_schedule_plan(workloads, datetime(2026, 12, 9, 22, 0, tzinfo=timezone.utc))
        actions = {d["name"]: d["recommended_action"] for d in off_hours_plan}

        self.assertEqual(actions["dev-vm-01"], "STOP")
        self.assertEqual(actions["dev-vm-optout"], "HOLD_RUNNING")
        self.assertEqual(actions["uat-api-01"], "HOLD_RUNNING")  # Blocked by freeze window
        self.assertEqual(actions["prod-db-01"], "HOLD_RUNNING")  # Production protected

    def test_spot_allocator_filters_stateful_and_high_eviction(self):
        allocator = SpotAllocator(max_eviction_rate_pct=10.0)
        res = allocator.evaluate_spot_candidates([
            {"name": "ci-runners", "cloud": "azure", "stateless": True, "region_eviction_rate_pct": 3.5, "monthly_cost": 1000.0},
            {"name": "spark-risky", "cloud": "aws", "stateless": True, "region_eviction_rate_pct": 18.0, "monthly_cost": 1000.0},
            {"name": "postgres-primary", "cloud": "aws", "stateless": False, "region_eviction_rate_pct": 2.0, "monthly_cost": 2000.0},
        ])
        self.assertEqual(res["eligible_count"], 1)
        self.assertEqual(res["excluded_count"], 2)
        self.assertEqual(res["total_monthly_savings"], 576.0)

    def test_spend_anomaly_detector_zscore_and_ewma(self):
        detector = SpendAnomalyDetector(z_score_threshold=2.5, min_delta_usd=100.0)
        baseline = [400.0, 410.0, 405.0, 415.0, 398.0, 412.0, 408.0]

        normal = detector.evaluate_daily_spend("AzureSQL", baseline, 418.0)
        self.assertFalse(normal["is_anomaly"])
        self.assertEqual(normal["severity"], "NORMAL")

        spike = detector.evaluate_daily_spend("AKS-GPU-Pool", baseline, 1450.0)
        self.assertTrue(spike["is_anomaly"])
        self.assertEqual(spike["severity"], "CRITICAL")
        self.assertGreater(spike["z_score"], 10.0)

    def test_cost_forecast_simulator_trajectory(self):
        sim = CostForecastSimulator()
        res = sim.simulate_12_month_trajectory(
            current_monthly_baseline_usd=20000.0,
            identified_monthly_savings_usd=5600.0,
            organic_monthly_growth_rate=0.02,
            months=12
        )
        self.assertEqual(res["opex_reduction_pct"], 28.0)
        self.assertEqual(len(res["trajectory"]), 12)
        self.assertGreater(res["cumulative_savings_usd"], 70000.0)


if __name__ == "__main__":
    unittest.main()
