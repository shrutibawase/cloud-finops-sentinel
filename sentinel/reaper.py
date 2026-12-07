"""
FinOps Sentinel Reaper Engine
Automates cleanup of identified waste with safe dry-run simulation, SkipReap tag
exemptions, production-environment safety guards, and SHA-256 audit receipts.
Author: Shruti Bawase
"""

import hashlib
import json
from datetime import datetime, timezone
from typing import List, Dict, Any


class SentinelReaper:
    """
    Executes or simulates resource reclamation while enforcing strict FinOps governance tags.
    """

    PROTECTED_TAGS = {"SkipReap": "true", "Compliance": "SOC2-Immutable"}

    def __init__(self, dry_run: bool = True, protect_prod: bool = True):
        self.dry_run = dry_run
        self.protect_prod = protect_prod

    @staticmethod
    def _receipt_hash(payload: Dict[str, Any]) -> str:
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    def is_exempt(self, resource: Dict[str, Any]) -> tuple[bool, str]:
        tags = resource.get("tags", {})
        if str(tags.get("SkipReap", "")).lower() == "true":
            return True, "Tag SkipReap=true present"
        if self.protect_prod and str(tags.get("Environment", "")).lower() == "prod" and not self.dry_run:
            return True, "Live deletion blocked on Environment=prod without explicit override"
        return False, ""

    def reap_resources(self, resources: List[Dict[str, Any]], resource_type: str) -> List[Dict[str, Any]]:
        reaped: List[Dict[str, Any]] = []
        now_iso = datetime.now(timezone.utc).isoformat()

        for res in resources:
            exempt, reason = self.is_exempt(res)
            if exempt:
                continue

            action = "[SIMULATED DELETE]" if self.dry_run else "[DELETED]"
            entry = {
                "resource_name": res.get("name"),
                "resource_id": res.get("resource_id"),
                "resource_type": resource_type,
                "cloud": res.get("cloud", "azure"),
                "monthly_saved": round(float(res.get("monthly_cost", 0.0)), 2),
                "action": action,
                "timestamp": now_iso,
            }
            entry["audit_sha256"] = self._receipt_hash(entry)
            reaped.append(entry)

        return reaped

    def summarize_reap_plan(self, resources: List[Dict[str, Any]], resource_type: str) -> Dict[str, Any]:
        actions = self.reap_resources(resources, resource_type)
        skipped = []
        for res in resources:
            exempt, reason = self.is_exempt(res)
            if exempt:
                skipped.append({"resource_name": res.get("name"), "reason": reason})

        total_monthly = round(sum(a["monthly_saved"] for a in actions), 2)
        return {
            "dry_run": self.dry_run,
            "resource_type": resource_type,
            "reap_count": len(actions),
            "skipped_count": len(skipped),
            "total_monthly_savings": total_monthly,
            "total_annual_savings": round(total_monthly * 12, 2),
            "actions": actions,
            "skipped": skipped,
        }
