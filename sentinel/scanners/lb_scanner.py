"""
FinOps Idle Load Balancer & NAT Gateway Scanner
Detects Azure Standard Load Balancers, Application Gateways v2, and AWS ALBs/NAT Gateways
with zero healthy backend pool targets or zero active flows over 14+ days.
Author: Shruti Bawase
"""

from typing import List, Dict, Any, Optional
from sentinel.pricing_catalog import MultiCloudPricingCatalog


class LoadBalancerScanner:
    """Identifies unutilized ingress load balancers and NAT gateways incurring fixed hourly charges."""

    def __init__(self, min_idle_days: int = 14):
        self.min_idle_days = min_idle_days

    def _raw_inventory(self) -> List[Dict[str, Any]]:
        return [
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-uat-ingress/providers/Microsoft.Network/applicationGateways/appgw-uat-retired",
                "name": "appgw-uat-retired",
                "cloud": "azure",
                "resource_key": "azure_app_gateway_v2",
                "backend_targets_count": 0,
                "active_connections_7d": 0,
                "idle_days": 45,
                "tags": {"Environment": "uat"},
            },
            {
                "resource_id": "arn:aws:elasticloadbalancing:us-east-1:123456789012:loadbalancer/app/alb-sandbox-demo/1234567890abcdef",
                "name": "alb-sandbox-demo",
                "cloud": "aws",
                "resource_key": "aws_alb",
                "backend_targets_count": 0,
                "active_connections_7d": 0,
                "idle_days": 29,
                "tags": {"Environment": "sandbox"},
            },
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-dev-net/providers/Microsoft.Network/natGateways/natgw-dev-abandoned",
                "name": "natgw-dev-abandoned",
                "cloud": "azure",
                "resource_key": "azure_nat_gateway",
                "backend_targets_count": 0,
                "active_connections_7d": 0,
                "idle_days": 38,
                "tags": {"Environment": "dev"},
            },
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-prod-ingress/providers/Microsoft.Network/applicationGateways/appgw-prod-core",
                "name": "appgw-prod-core",
                "cloud": "azure",
                "resource_key": "azure_app_gateway_v2",
                "backend_targets_count": 6,
                "active_connections_7d": 1_842_900,
                "idle_days": 0,
                "tags": {"Environment": "prod"},
            },
        ]

    def scan_idle_gateways(self, cloud_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns load balancers and NAT gateways with zero backend targets beyond min_idle_days."""
        idle_findings: List[Dict[str, Any]] = []
        for gw in self._raw_inventory():
            if cloud_filter and gw["cloud"].lower() != cloud_filter.lower():
                continue
            if gw["backend_targets_count"] > 0 or gw["idle_days"] < self.min_idle_days:
                continue

            monthly_cost = MultiCloudPricingCatalog.get_network_monthly_cost(gw["resource_key"])
            record = dict(gw)
            record["monthly_cost"] = monthly_cost
            record["reap_eligible"] = gw.get("tags", {}).get("SkipReap", "").lower() != "true"
            record["recommendation"] = (
                f"Decommission idle {gw['resource_key']} (0 backend targets for {gw['idle_days']} days)"
            )
            idle_findings.append(record)
        return idle_findings
