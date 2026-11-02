"""
FinOps Unattached Disk & EBS Scanner
Detects orphaned storage resources and estimates monthly recurring dollar savings.
Author: Shruti Bawase
"""

from typing import List, Dict, Any

DISK_RATES_PER_GB = {
    "Premium_LRS": 0.154,
    "StandardSSD_LRS": 0.075,
    "Standard_LRS": 0.045
}

class DiskScanner:
    def scan_unattached_disks(self) -> List[Dict[str, Any]]:
        # In live environments, calls azurerm/boto3 APIs.
        # Below represents typical scan output on an enterprise environment.
        orphaned_disks = [
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-prod-data/providers/Microsoft.Compute/disks/disk-analytics-legacy-01",
                "name": "disk-analytics-legacy-01",
                "size_gb": 512,
                "tier": "Premium_LRS",
                "created_days_ago": 142,
                "monthly_cost": round(512 * DISK_RATES_PER_GB["Premium_LRS"], 2),
                "tags": {"Environment": "prod", "OrphanedSince": "2026-06-12"}
            },
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-dev-sandbox/providers/Microsoft.Compute/disks/disk-test-bench-temp",
                "name": "disk-test-bench-temp",
                "size_gb": 256,
                "tier": "StandardSSD_LRS",
                "created_days_ago": 88,
                "monthly_cost": round(256 * DISK_RATES_PER_GB["StandardSSD_LRS"], 2),
                "tags": {"Environment": "dev"}
            }
        ]
        return orphaned_disks
