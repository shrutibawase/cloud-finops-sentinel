"""
FinOps Tag Compliance Auditor
Validates cloud resource estates against mandatory allocation tags
(CostCenter, Environment, Owner) and quantifies unallocated shadow spend.
Author: Shruti Bawase
"""

from typing import List, Dict, Any, Optional


DEFAULT_REQUIRED_TAGS = ("CostCenter", "Environment", "Owner")


class TagComplianceAuditor:
    """Audits multi-cloud resources for FinOps cost allocation tag hygiene."""

    def __init__(self, required_tags: Optional[List[str]] = None, max_untagged_spend_pct: float = 5.0):
        self.required_tags = list(required_tags or DEFAULT_REQUIRED_TAGS)
        self.max_untagged_spend_pct = max_untagged_spend_pct

    def audit_resources(self, resources: List[Dict[str, Any]]) -> Dict[str, Any]:
        compliant_count = 0
        non_compliant: List[Dict[str, Any]] = []
        total_spend = 0.0
        unallocated_spend = 0.0

        for res in resources:
            cost = float(res.get("monthly_cost", 0.0))
            total_spend += cost
            tags = res.get("tags", {}) or {}

            missing = [t for t in self.required_tags if not str(tags.get(t, "")).strip()]
            if not missing:
                compliant_count += 1
            else:
                unallocated_spend += cost
                non_compliant.append({
                    "name": res.get("name", "unknown"),
                    "resource_id": res.get("resource_id", ""),
                    "cloud": res.get("cloud", "unknown"),
                    "monthly_cost": round(cost, 2),
                    "missing_tags": missing,
                })

        total_count = len(resources)
        compliance_rate_pct = round((compliant_count / total_count) * 100.0, 2) if total_count else 100.0
        untagged_spend_pct = round((unallocated_spend / total_spend) * 100.0, 2) if total_spend > 0 else 0.0

        return {
            "total_resources": total_count,
            "compliant_resources": compliant_count,
            "non_compliant_count": len(non_compliant),
            "compliance_rate_pct": compliance_rate_pct,
            "total_monthly_spend_usd": round(total_spend, 2),
            "unallocated_spend_usd": round(unallocated_spend, 2),
            "untagged_spend_pct": untagged_spend_pct,
            "policy_passed": untagged_spend_pct <= self.max_untagged_spend_pct,
            "non_compliant_resources": non_compliant,
        }
