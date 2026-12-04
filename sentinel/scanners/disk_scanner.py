"""
FinOps Unattached Disk & AWS EBS Volume Scanner
Detects orphaned storage resources across Azure and AWS using centralized
pricing catalog rates, idle thresholds, and SkipReap tag exemptions.
Author: Shruti Bawase
"""

from typing import List, Dict, Any, Optional
from sentinel.pricing_catalog import MultiCloudPricingCatalog


class DiskScanner:
    def __init__(self, min_idle_days: int = 30):
        self.min_idle_days = min_idle_days

    def _raw_inventory(self) -> List[Dict[str, Any]]:
        return [
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-prod-data/providers/Microsoft.Compute/disks/disk-analytics-legacy-01",
                "name": "disk-analytics-legacy-01",
                "cloud": "azure",
                "size_gb": 512,
                "tier": "Premium_LRS",
                "created_days_ago": 142,
                "tags": {"Environment": "prod", "OrphanedSince": "2026-06-12"},
            },
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-dev-sandbox/providers/Microsoft.Compute/disks/disk-test-bench-temp",
                "name": "disk-test-bench-temp",
                "cloud": "azure",
                "size_gb": 256,
                "tier": "StandardSSD_LRS",
                "created_days_ago": 88,
                "tags": {"Environment": "dev"},
            },
            {
                "resource_id": "arn:aws:ec2:us-east-1:123456789012:volume/vol-04b2a9d1e8c771001",
                "name": "ebs-ml-feature-cache-orphaned",
                "cloud": "aws",
                "size_gb": 1000,
                "tier": "gp3",
                "created_days_ago": 74,
                "tags": {"Environment": "staging"},
            },
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-dr-standby/providers/Microsoft.Compute/disks/disk-dr-replica-hold",
                "name": "disk-dr-replica-hold",
                "cloud": "azure",
                "size_gb": 512,
                "tier": "StandardSSD_LRS",
                "created_days_ago": 120,
                "tags": {"SkipReap": "true", "Purpose": "DR-Standby"},
            },
        ]

    def scan_unattached_disks(
        self,
        include_exempted: bool = False,
        cloud_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        findings: List[Dict[str, Any]] = []
        for disk in self._raw_inventory():
            if cloud_filter and disk["cloud"].lower() != cloud_filter.lower():
                continue
            if disk["created_days_ago"] < self.min_idle_days:
                continue

            is_exempt = disk.get("tags", {}).get("SkipReap", "").lower() == "true"
            if is_exempt and not include_exempted:
                continue

            enriched = dict(disk)
            enriched["monthly_cost"] = MultiCloudPricingCatalog.get_storage_monthly_cost(
                disk["tier"], disk["size_gb"]
            )
            enriched["reap_eligible"] = not is_exempt
            findings.append(enriched)
        return findings
