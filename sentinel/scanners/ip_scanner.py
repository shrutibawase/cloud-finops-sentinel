"""
FinOps Unassociated Public IP & Elastic IP Scanner
Detects idle public IPv4 addresses across Azure and AWS using centralized
network pricing and retention tag awareness.
Author: Shruti Bawase
"""

from typing import List, Dict, Any, Optional
from sentinel.pricing_catalog import MultiCloudPricingCatalog


class IPScanner:
    def __init__(self, min_idle_days: int = 14):
        self.min_idle_days = min_idle_days

    def _raw_inventory(self) -> List[Dict[str, Any]]:
        return [
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-enterprise-network-prod/providers/Microsoft.Network/publicIPAddresses/pip-old-gateway-ingress",
                "name": "pip-old-gateway-ingress",
                "cloud": "azure",
                "resource_key": "azure_static_pip",
                "ip_address": "20.120.45.19",
                "allocation_method": "Static",
                "idle_duration_days": 64,
                "tags": {"Environment": "prod"},
            },
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-staging/providers/Microsoft.Network/publicIPAddresses/pip-staging-bastion-temp",
                "name": "pip-staging-bastion-temp",
                "cloud": "azure",
                "resource_key": "azure_static_pip",
                "ip_address": "52.180.12.7",
                "allocation_method": "Static",
                "idle_duration_days": 41,
                "tags": {"Environment": "staging"},
            },
            {
                "resource_id": "arn:aws:ec2:us-east-1:123456789012:elastic-ip/eipalloc-0f8c12a34b56c7890",
                "name": "eip-unused-eks-ingress",
                "cloud": "aws",
                "resource_key": "aws_eip_unattached",
                "ip_address": "54.210.88.14",
                "allocation_method": "Static",
                "idle_duration_days": 33,
                "tags": {"Environment": "dev"},
            },
        ]

    def scan_idle_public_ips(self, cloud_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        findings: List[Dict[str, Any]] = []
        for ip in self._raw_inventory():
            if cloud_filter and ip["cloud"].lower() != cloud_filter.lower():
                continue
            if ip["idle_duration_days"] < self.min_idle_days:
                continue

            is_exempt = ip.get("tags", {}).get("SkipReap", "").lower() == "true"
            enriched = dict(ip)
            enriched["monthly_cost"] = MultiCloudPricingCatalog.get_network_monthly_cost(
                ip["resource_key"]
            )
            enriched["reap_eligible"] = not is_exempt
            findings.append(enriched)
        return findings
