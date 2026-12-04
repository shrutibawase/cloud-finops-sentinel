"""
Unified Multi-Cloud FinOps Discovery Orchestrator
Aggregates unattached disks, idle public IPs, aged snapshots, and zero-target
load balancers across Azure and AWS into normalized cost-waste inventories.
Author: Shruti Bawase
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from sentinel.scanners.disk_scanner import DiskScanner
from sentinel.scanners.ip_scanner import IPScanner
from sentinel.scanners.snapshot_scanner import SnapshotScanner
from sentinel.scanners.lb_scanner import LoadBalancerScanner


@dataclass
class DiscoveryReport:
    timestamp: str
    cloud_filter: Optional[str]
    disks: List[Dict[str, Any]] = field(default_factory=list)
    public_ips: List[Dict[str, Any]] = field(default_factory=list)
    snapshots: List[Dict[str, Any]] = field(default_factory=list)
    gateways: List[Dict[str, Any]] = field(default_factory=list)
    monthly_waste_by_cloud: Dict[str, float] = field(default_factory=dict)
    total_monthly_waste_usd: float = 0.0
    total_annualized_waste_usd: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "cloud_filter": self.cloud_filter,
            "counts": {
                "disks": len(self.disks),
                "public_ips": len(self.public_ips),
                "snapshots": len(self.snapshots),
                "gateways": len(self.gateways),
                "total_resources": len(self.disks) + len(self.public_ips) + len(self.snapshots) + len(self.gateways),
            },
            "monthly_waste_by_cloud": self.monthly_waste_by_cloud,
            "total_monthly_waste_usd": self.total_monthly_waste_usd,
            "total_annualized_waste_usd": self.total_annualized_waste_usd,
            "findings": {
                "disks": self.disks,
                "public_ips": self.public_ips,
                "snapshots": self.snapshots,
                "gateways": self.gateways,
            },
        }


class MultiCloudDiscoveryEngine:
    """Coordinates full infrastructure waste discovery across Azure and AWS estates."""

    def __init__(
        self,
        disk_min_idle_days: int = 30,
        ip_min_idle_days: int = 14,
        snapshot_retention_days: int = 90,
        gw_min_idle_days: int = 14,
    ):
        self.disk_scanner = DiskScanner(min_idle_days=disk_min_idle_days)
        self.ip_scanner = IPScanner(min_idle_days=ip_min_idle_days)
        self.snapshot_scanner = SnapshotScanner(retention_days_threshold=snapshot_retention_days)
        self.lb_scanner = LoadBalancerScanner(min_idle_days=gw_min_idle_days)

    def run_discovery(
        self,
        cloud_filter: Optional[str] = None,
        include_exempted: bool = False
    ) -> DiscoveryReport:
        disks = self.disk_scanner.scan_unattached_disks(
            include_exempted=include_exempted, cloud_filter=cloud_filter
        )
        ips = self.ip_scanner.scan_idle_public_ips(cloud_filter=cloud_filter)
        snapshots = self.snapshot_scanner.scan_stale_snapshots(
            include_exempted=include_exempted, cloud_filter=cloud_filter
        )
        gateways = self.lb_scanner.scan_idle_gateways(cloud_filter=cloud_filter)

        by_cloud: Dict[str, float] = {}
        total_monthly = 0.0

        for item in disks + ips + snapshots + gateways:
            cost = float(item.get("monthly_cost", 0.0))
            cloud = str(item.get("cloud", "unknown")).lower()
            by_cloud[cloud] = round(by_cloud.get(cloud, 0.0) + cost, 2)
            total_monthly += cost

        total_monthly = round(total_monthly, 2)
        total_annual = round(total_monthly * 12, 2)

        return DiscoveryReport(
            timestamp=datetime.now(timezone.utc).isoformat(),
            cloud_filter=cloud_filter,
            disks=disks,
            public_ips=ips,
            snapshots=snapshots,
            gateways=gateways,
            monthly_waste_by_cloud=by_cloud,
            total_monthly_waste_usd=total_monthly,
            total_annualized_waste_usd=total_annual,
        )
