"""
FinOps Sentinel Reaper Engine
Automates cleanup of identified waste with safe dry-run simulation and retention tag exemptions.
Author: Shruti Bawase
"""

from typing import List, Dict, Any

class SentinelReaper:
    def __init__(self, dry_run: bool = True):
        self.dry_run = dry_run

    def reap_resources(self, resources: List[Dict[str, Any]], resource_type: str) -> List[Dict[str, Any]]:
        reaped = []
        for res in resources:
            tags = res.get("tags", {})
            if tags.get("SkipReap", "").lower() == "true":
                continue

            action = "[SIMULATED DELETE]" if self.dry_run else "[DELETED]"
            reaped.append({
                "resource_name": res.get("name"),
                "resource_id": res.get("resource_id"),
                "resource_type": resource_type,
                "monthly_saved": res.get("monthly_cost", 0.0),
                "action": action
            })
        return reaped
