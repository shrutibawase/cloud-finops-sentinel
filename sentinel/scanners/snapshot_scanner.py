"""
FinOps Stale Snapshot Waste Scanner (Azure Disk Snapshots & AWS EBS Snapshots)
Identifies aged snapshots exceeding governance retention thresholds while honoring
explicit SkipReap retention tags and compliance holds.
Author: Shruti Bawase
"""

from typing import List, Dict, Any, Optional
from sentinel.pricing_catalog import MultiCloudPricingCatalog


class SnapshotScanner:
    """Scans cloud subscriptions/accounts for aged and orphaned volume snapshots."""

    def __init__(self, retention_days_threshold: int = 90):
        self.retention_days_threshold = retention_days_threshold

    def _raw_inventory(self) -> List[Dict[str, Any]]:
        return [
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-prod-db/providers/Microsoft.Compute/snapshots/snap-sql-pre-upgrade-20260401",
                "name": "snap-sql-pre-upgrade-20260401",
                "cloud": "azure",
                "snapshot_type": "azure_standard_snapshot",
                "size_gb": 1024,
                "age_days": 248,
                "source_disk_exists": False,
                "tags": {"Environment": "prod", "Owner": "dba-team"},
            },
            {
                "resource_id": "arn:aws:ec2:us-east-1:123456789012:snapshot/snap-0a1b2c3d4e5f67890",
                "name": "snap-legacy-etl-worker",
                "cloud": "aws",
                "snapshot_type": "aws_ebs_snapshot",
                "size_gb": 2048,
                "age_days": 195,
                "source_disk_exists": False,
                "tags": {"Environment": "staging"},
            },
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-compliance/providers/Microsoft.Compute/snapshots/snap-audit-golden-image",
                "name": "snap-audit-golden-image",
                "cloud": "azure",
                "snapshot_type": "azure_premium_snapshot",
                "size_gb": 512,
                "age_days": 310,
                "source_disk_exists": True,
                "tags": {"SkipReap": "true", "Compliance": "SOC2-Immutable"},
            },
            {
                "resource_id": "arn:aws:ec2:us-east-1:123456789012:snapshot/snap-0987654321fedcba",
                "name": "snap-daily-backup-recent",
                "cloud": "aws",
                "snapshot_type": "aws_ebs_snapshot",
                "size_gb": 500,
                "age_days": 14,
                "source_disk_exists": True,
                "tags": {"Environment": "prod"},
            },
        ]

    def scan_stale_snapshots(
        self,
        include_exempted: bool = False,
        cloud_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Returns snapshots older than retention_days_threshold with computed monthly waste.
        """
        findings: List[Dict[str, Any]] = []
        for snap in self._raw_inventory():
            if cloud_filter and snap["cloud"].lower() != cloud_filter.lower():
                continue
            if snap["age_days"] < self.retention_days_threshold:
                continue

            is_exempt = snap.get("tags", {}).get("SkipReap", "").lower() == "true"
            if is_exempt and not include_exempted:
                continue

            cost = MultiCloudPricingCatalog.get_snapshot_monthly_cost(
                snap["snapshot_type"], snap["size_gb"]
            )
            enriched = dict(snap)
            enriched["monthly_cost"] = cost
            enriched["reap_eligible"] = not is_exempt
            enriched["recommendation"] = (
                "Retained due to SkipReap=true tag"
                if is_exempt
                else f"Archive or delete snapshot ({snap['age_days']} days old; orphaned={not snap['source_disk_exists']})"
            )
            findings.append(enriched)
        return findings
