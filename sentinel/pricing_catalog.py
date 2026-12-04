"""
Multi-Cloud FinOps Unit Pricing Catalog (Azure & AWS)
Centralizes deterministic monthly unit rates for managed disks, EBS volumes,
snapshots, public IPs, load balancers, NAT gateways, and compute SKUs.
Author: Shruti Bawase
"""

from typing import Dict, Any


STORAGE_GB_MONTHLY_RATES: Dict[str, float] = {
    # Azure Managed Disks
    "Premium_LRS": 0.154,
    "StandardSSD_LRS": 0.075,
    "Standard_LRS": 0.045,
    "UltraSSD_LRS": 0.240,
    # AWS EBS Volumes
    "gp3": 0.080,
    "gp2": 0.100,
    "io2": 0.125,
    "st1": 0.045,
}

SNAPSHOT_GB_MONTHLY_RATES: Dict[str, float] = {
    "azure_standard_snapshot": 0.050,
    "azure_premium_snapshot": 0.120,
    "aws_ebs_snapshot": 0.050,
    "aws_ebs_snapshot_archive": 0.0125,
}

NETWORK_HOURLY_RATES: Dict[str, float] = {
    "azure_static_pip": 0.005,         # ~$3.65/month
    "azure_nat_gateway": 0.045,        # ~$32.85/month
    "azure_standard_lb": 0.025,        # ~$18.25/month
    "azure_app_gateway_v2": 0.246,     # ~$179.58/month
    "aws_eip_unattached": 0.005,       # ~$3.65/month
    "aws_nat_gateway": 0.045,          # ~$32.85/month
    "aws_alb": 0.0225,                 # ~$16.43/month
}

COMPUTE_MONTHLY_RATES: Dict[str, Dict[str, Any]] = {
    "Standard_D8s_v5": {"vcpus": 8, "ram_gb": 32, "monthly_usd": 292.00, "cloud": "azure"},
    "Standard_D4s_v5": {"vcpus": 4, "ram_gb": 16, "monthly_usd": 146.00, "cloud": "azure"},
    "Standard_D2s_v5": {"vcpus": 2, "ram_gb": 8, "monthly_usd": 73.00, "cloud": "azure"},
    "Standard_E4s_v5": {"vcpus": 4, "ram_gb": 32, "monthly_usd": 184.00, "cloud": "azure"},
    "Standard_B2ms": {"vcpus": 2, "ram_gb": 8, "monthly_usd": 60.70, "cloud": "azure"},
    "m6i.2xlarge": {"vcpus": 8, "ram_gb": 32, "monthly_usd": 280.32, "cloud": "aws"},
    "m6i.xlarge": {"vcpus": 4, "ram_gb": 16, "monthly_usd": 140.16, "cloud": "aws"},
    "m6i.large": {"vcpus": 2, "ram_gb": 8, "monthly_usd": 70.08, "cloud": "aws"},
    "t3.medium": {"vcpus": 2, "ram_gb": 4, "monthly_usd": 30.37, "cloud": "aws"},
}

HOURS_PER_MONTH = 730


class MultiCloudPricingCatalog:
    """Computes deterministic monthly OPEX estimates across Azure and AWS primitives."""

    @staticmethod
    def get_storage_monthly_cost(tier: str, size_gb: int) -> float:
        rate = STORAGE_GB_MONTHLY_RATES.get(tier, 0.075)
        return round(rate * max(0, size_gb), 2)

    @staticmethod
    def get_snapshot_monthly_cost(snapshot_type: str, size_gb: int) -> float:
        rate = SNAPSHOT_GB_MONTHLY_RATES.get(snapshot_type, 0.050)
        return round(rate * max(0, size_gb), 2)

    @staticmethod
    def get_network_monthly_cost(resource_key: str, hours: int = HOURS_PER_MONTH) -> float:
        rate = NETWORK_HOURLY_RATES.get(resource_key, 0.0)
        return round(rate * hours, 2)

    @staticmethod
    def get_compute_sku_info(sku_name: str) -> Dict[str, Any]:
        return COMPUTE_MONTHLY_RATES.get(
            sku_name,
            {"vcpus": 0, "ram_gb": 0, "monthly_usd": 0.0, "cloud": "unknown"}
        )
