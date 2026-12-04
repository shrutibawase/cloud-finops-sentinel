"""
Automated Unit Test Suite for Cloud FinOps Sentinel Scanners & Pricing Catalog
Author: Shruti Bawase
"""

import unittest
from sentinel.pricing_catalog import MultiCloudPricingCatalog
from sentinel.scanners.disk_scanner import DiskScanner
from sentinel.scanners.ip_scanner import IPScanner
from sentinel.scanners.snapshot_scanner import SnapshotScanner
from sentinel.scanners.lb_scanner import LoadBalancerScanner
from sentinel.discovery_engine import MultiCloudDiscoveryEngine


class TestFinOpsScanners(unittest.TestCase):

    def test_pricing_catalog_calculations(self):
        self.assertEqual(MultiCloudPricingCatalog.get_storage_monthly_cost("Premium_LRS", 512), 78.85)
        self.assertEqual(MultiCloudPricingCatalog.get_storage_monthly_cost("gp3", 1000), 80.00)
        self.assertEqual(MultiCloudPricingCatalog.get_snapshot_monthly_cost("aws_ebs_snapshot", 2048), 102.40)
        self.assertEqual(MultiCloudPricingCatalog.get_network_monthly_cost("azure_static_pip"), 3.65)
        sku = MultiCloudPricingCatalog.get_compute_sku_info("Standard_D4s_v5")
        self.assertEqual(sku["vcpus"], 4)
        self.assertEqual(sku["monthly_usd"], 146.00)

    def test_disk_scanner_respects_skip_reap_and_cloud_filter(self):
        scanner = DiskScanner()
        default_disks = scanner.scan_unattached_disks()
        self.assertEqual(len(default_disks), 3)
        self.assertTrue(all(d["reap_eligible"] for d in default_disks))

        with_exempted = scanner.scan_unattached_disks(include_exempted=True)
        self.assertEqual(len(with_exempted), 4)
        exempt = [d for d in with_exempted if not d["reap_eligible"]]
        self.assertEqual(len(exempt), 1)
        self.assertEqual(exempt[0]["name"], "disk-dr-replica-hold")

        aws_only = scanner.scan_unattached_disks(cloud_filter="aws")
        self.assertEqual(len(aws_only), 1)
        self.assertEqual(aws_only[0]["tier"], "gp3")

    def test_ip_scanner_multicloud_findings(self):
        scanner = IPScanner()
        ips = scanner.scan_idle_public_ips()
        self.assertEqual(len(ips), 3)
        clouds = {ip["cloud"] for ip in ips}
        self.assertEqual(clouds, {"azure", "aws"})
        self.assertTrue(all(ip["monthly_cost"] == 3.65 for ip in ips))

    def test_snapshot_scanner_age_threshold_and_exemptions(self):
        scanner = SnapshotScanner(retention_days_threshold=90)
        stale = scanner.scan_stale_snapshots()
        self.assertEqual(len(stale), 2)
        names = {s["name"] for s in stale}
        self.assertNotIn("snap-daily-backup-recent", names)
        self.assertNotIn("snap-audit-golden-image", names)

        all_aged = scanner.scan_stale_snapshots(include_exempted=True)
        self.assertEqual(len(all_aged), 3)

    def test_lb_scanner_excludes_active_gateways(self):
        scanner = LoadBalancerScanner(min_idle_days=14)
        idle = scanner.scan_idle_gateways()
        self.assertEqual(len(idle), 3)
        names = {g["name"] for g in idle}
        self.assertNotIn("appgw-prod-core", names)
        self.assertIn("appgw-uat-retired", names)
        self.assertIn("natgw-dev-abandoned", names)

    def test_discovery_engine_aggregation_and_serialization(self):
        engine = MultiCloudDiscoveryEngine()
        report = engine.run_discovery()
        data = report.to_dict()

        self.assertEqual(data["counts"]["total_resources"], 11)
        self.assertAlmostEqual(report.total_monthly_waste_usd, 571.46, places=2)
        self.assertAlmostEqual(report.total_annualized_waste_usd, round(571.46 * 12, 2), places=2)
        self.assertIn("azure", report.monthly_waste_by_cloud)
        self.assertIn("aws", report.monthly_waste_by_cloud)

        aws_report = engine.run_discovery(cloud_filter="aws")
        self.assertEqual(set(aws_report.monthly_waste_by_cloud.keys()), {"aws"})


if __name__ == "__main__":
    unittest.main()
