"""
Automated Unit Test Suite for Compute Rightsizing, Telemetry Percentiles,
Kubernetes Slack Analysis, Commitment Coverage & Sentinel Reaper
Author: Shruti Bawase
"""

import unittest
from sentinel.telemetry.percentile_analyzer import PercentileAnalyzer
from sentinel.scanners.compute_rightsizing import ComputeRightsizer
from sentinel.scanners.k8s_rightsizing import KubernetesRightsizer
from sentinel.scanners.commitment_analyzer import CommitmentAnalyzer
from sentinel.reaper import SentinelReaper
from sentinel.scanners.disk_scanner import DiskScanner


class TestRightsizingAndFinOpsEngines(unittest.TestCase):

    def test_percentile_analyzer_p50_p95_p99(self):
        samples = list(range(1, 101))
        stats = PercentileAnalyzer.summarize_series(samples)
        self.assertEqual(stats.sample_count, 100)
        self.assertAlmostEqual(stats.p50_pct, 50.5, places=1)
        self.assertAlmostEqual(stats.p95_pct, 95.05, places=1)
        self.assertAlmostEqual(stats.p99_pct, 99.01, places=1)

        with self.assertRaises(ValueError):
            PercentileAnalyzer.percentile([10.0, 20.0], 105.0)

    def test_compute_rightsizer_excludes_highload_and_ranks_savings(self):
        cr = ComputeRightsizer()
        recs = cr.evaluate_rightsizing()
        vm_names = {r["vm_name"] for r in recs}

        self.assertIn("vm-batch-processor-prod", vm_names)
        self.assertIn("ec2-etl-worker-staging", vm_names)
        self.assertNotIn("vm-highload-db-prod", vm_names)

        batch = [r for r in recs if r["vm_name"] == "vm-batch-processor-prod"][0]
        self.assertEqual(batch["recommended_sku_id"], "Standard_D2s_v5")
        self.assertEqual(batch["monthly_savings"], 219.00)

        aws_only = cr.evaluate_rightsizing(cloud_filter="aws")
        self.assertEqual(len(aws_only), 1)
        self.assertEqual(aws_only[0]["recommended_sku_id"], "m6i.xlarge")

    def test_kubernetes_rightsizer_calculates_slack_savings(self):
        kr = KubernetesRightsizer(safety_multiplier=1.25)
        recs = kr.evaluate_workloads()
        deps = {r["deployment"] for r in recs}

        self.assertIn("checkout-worker", deps)
        self.assertIn("fraud-scoring-api", deps)
        self.assertNotIn("core-auth-gateway", deps)

        checkout = [r for r in recs if r["deployment"] == "checkout-worker"][0]
        self.assertEqual(checkout["recommended_requests"]["cpu"], "550m")
        self.assertGreater(checkout["monthly_savings"], 200.0)

    def test_commitment_analyzer_roi_and_underutilization_warning(self):
        ca = CommitmentAnalyzer()
        healthy = ca.analyze_commitments(
            steady_state_on_demand_monthly=6000.0,
            existing_ri_committed_monthly=4000.0,
            existing_ri_utilization_pct=96.0,
            term="1yr_no_upfront",
            target_coverage_pct=80.0
        )
        self.assertEqual(healthy["current_coverage_pct"], 40.0)
        self.assertEqual(healthy["recommended_additional_commitment_monthly"], 4000.0)
        self.assertEqual(healthy["projected_monthly_savings"], 1440.0)
        self.assertEqual(len(healthy["waste_warnings"]), 0)

        underutilized = ca.analyze_commitments(5000.0, 5000.0, existing_ri_utilization_pct=72.0)
        self.assertEqual(len(underutilized["waste_warnings"]), 1)

    def test_sentinel_reaper_safety_guards_and_receipts(self):
        disks = DiskScanner().scan_unattached_disks(include_exempted=True)

        # Dry run simulates deleting 3 (skipping 1 SkipReap=true)
        dry_plan = SentinelReaper(dry_run=True, protect_prod=True).summarize_reap_plan(disks, "managed_disk")
        self.assertEqual(dry_plan["reap_count"], 3)
        self.assertEqual(dry_plan["skipped_count"], 1)
        self.assertTrue(all("audit_sha256" in a for a in dry_plan["actions"]))

        # Live run with protect_prod=True blocks prod disk as well
        live_plan = SentinelReaper(dry_run=False, protect_prod=True).summarize_reap_plan(disks, "managed_disk")
        self.assertEqual(live_plan["reap_count"], 2)
        self.assertEqual(live_plan["skipped_count"], 2)


if __name__ == "__main__":
    unittest.main()
