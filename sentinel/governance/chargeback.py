"""
Multi-Tenant Cost-Center Showback & Chargeback Engine
Attributes direct cloud OPEX by CostCenter tag and distributes shared platform
costs proportionally, producing auditable departmental chargeback ledgers.
Author: Shruti Bawase
"""

from typing import List, Dict, Any


class ChargebackLedger:
    """Computes departmental showback/chargeback allocations from tagged cloud billing lines."""

    def generate_chargeback_report(
        self,
        billing_records: List[Dict[str, Any]],
        shared_platform_cost_usd: float = 0.0
    ) -> Dict[str, Any]:
        direct_by_cc: Dict[str, float] = {}
        unallocated_usd = 0.0
        total_direct_tagged = 0.0

        for rec in billing_records:
            cost = float(rec.get("monthly_cost", 0.0))
            tags = rec.get("tags", {}) or {}
            cc = str(tags.get("CostCenter", "")).strip()

            if not cc:
                unallocated_usd += cost
            else:
                direct_by_cc[cc] = round(direct_by_cc.get(cc, 0.0) + cost, 2)
                total_direct_tagged += cost

        # Allocate shared platform pool + unallocated shadow pool proportionally
        allocatable_shared = shared_platform_cost_usd + unallocated_usd
        departments: List[Dict[str, Any]] = []

        for cc, direct in sorted(direct_by_cc.items()):
            share_ratio = (direct / total_direct_tagged) if total_direct_tagged > 0 else 0.0
            shared_portion = round(allocatable_shared * share_ratio, 2)
            total_billed = round(direct + shared_portion, 2)
            departments.append({
                "cost_center": cc,
                "direct_spend_usd": round(direct, 2),
                "shared_overhead_usd": shared_portion,
                "total_chargeback_usd": total_billed,
                "share_pct": round(share_ratio * 100.0, 2),
            })

        return {
            "total_direct_tagged_usd": round(total_direct_tagged, 2),
            "unallocated_pool_usd": round(unallocated_usd, 2),
            "shared_platform_pool_usd": round(shared_platform_cost_usd, 2),
            "grand_total_usd": round(total_direct_tagged + allocatable_shared, 2),
            "departments": departments,
        }
