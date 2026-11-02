"""
FinOps Unassociated Public IP & Idle Gateway Scanner
Author: Shruti Bawase
"""

from typing import List, Dict, Any

STATIC_PIP_MONTHLY_RATE = 3.65

class IPScanner:
    def scan_idle_public_ips(self) -> List[Dict[str, Any]]:
        return [
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-enterprise-network-prod/providers/Microsoft.Network/publicIPAddresses/pip-old-gateway-ingress",
                "name": "pip-old-gateway-ingress",
                "ip_address": "20.120.45.19",
                "allocation_method": "Static",
                "monthly_cost": STATIC_PIP_MONTHLY_RATE,
                "idle_duration_days": 64
            },
            {
                "resource_id": "/subscriptions/sub-101/resourceGroups/rg-staging/providers/Microsoft.Network/publicIPAddresses/pip-staging-bastion-temp",
                "name": "pip-staging-bastion-temp",
                "ip_address": "52.180.12.7",
                "allocation_method": "Static",
                "monthly_cost": STATIC_PIP_MONTHLY_RATE,
                "idle_duration_days": 41
            }
        ]
