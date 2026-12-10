"""
Shift-Left Infracost PR Budget Gate & Policy-as-Code Enforcer
Evaluates proposed infrastructure cost deltas and prohibited non-prod SKUs
against declarative FinOps policy guardrails before Terraform apply.
Author: Shruti Bawase
"""

import os
import sys
import json
import argparse
from typing import Dict, Any, List, Optional


DEFAULT_POLICY_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "policies", "finops_guardrails.json")
)


class BudgetGateEvaluator:
    """Evaluates PR cost impact and returns PASS, WARN, or BLOCK verdicts."""

    def __init__(self, policy_path: Optional[str] = None):
        path = policy_path or DEFAULT_POLICY_PATH
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                self.policy = json.load(f)
        else:
            self.policy = {
                "pr_monthly_delta_warn_usd": 250.0,
                "pr_monthly_delta_block_usd": 500.0,
                "disallowed_nonprod_skus": ["Standard_NC24ads_A100_v4", "p4d.24xlarge"],
            }

    def evaluate_infracost_payload(
        self,
        infracost_data: Dict[str, Any],
        environment: str = "nonprod"
    ) -> Dict[str, Any]:
        """
        Parses Infracost JSON summary (`diffTotalMonthlyCost`, `totalMonthlyCost`,
        and `projects[].breakdown.resources`) and evaluates policy compliance.
        """
        delta_usd = float(infracost_data.get("diffTotalMonthlyCost") or 0.0)
        total_monthly = float(infracost_data.get("totalMonthlyCost") or 0.0)
        past_total = float(infracost_data.get("pastTotalMonthlyCost") or max(0.0, total_monthly - delta_usd))

        disallowed = set(self.policy.get("disallowed_nonprod_skus", []))
        warn_cap = float(self.policy.get("pr_monthly_delta_warn_usd", 250.0))
        block_cap = float(self.policy.get("pr_monthly_delta_block_usd", 500.0))

        violations: List[str] = []
        warnings: List[str] = []
        resource_deltas: List[Dict[str, Any]] = []

        for proj in infracost_data.get("projects", []):
            diff_resources = (proj.get("diff") or {}).get("resources", [])
            breakdown_resources = (proj.get("breakdown") or {}).get("resources", [])
            for res in diff_resources or breakdown_resources:
                r_name = res.get("name", "unknown_resource")
                r_cost = float(res.get("monthlyCost") or 0.0)
                sku = str((res.get("metadata") or {}).get("sku") or res.get("sku") or "")
                resource_deltas.append({"name": r_name, "monthly_delta_usd": round(r_cost, 2), "sku": sku})

                if environment.lower() != "prod" and sku in disallowed:
                    violations.append(
                        f"Prohibited non-prod SKU '{sku}' on resource '{r_name}' violates FinOps policy."
                    )

        if delta_usd >= block_cap:
            violations.append(
                f"PR monthly cost increase (${delta_usd:,.2f}/mo) exceeds blocking threshold (${block_cap:,.2f}/mo)."
            )
        elif delta_usd >= warn_cap:
            warnings.append(
                f"PR monthly cost increase (${delta_usd:,.2f}/mo) exceeds warning threshold (${warn_cap:,.2f}/mo)."
            )

        if violations:
            verdict = "BLOCK"
        elif warnings:
            verdict = "WARN"
        else:
            verdict = "PASS"

        return {
            "verdict": verdict,
            "allowed_to_merge": verdict != "BLOCK",
            "environment": environment,
            "past_monthly_usd": round(past_total, 2),
            "proposed_monthly_usd": round(total_monthly, 2),
            "monthly_delta_usd": round(delta_usd, 2),
            "annual_delta_usd": round(delta_usd * 12, 2),
            "violations": violations,
            "warnings": warnings,
            "resources": resource_deltas,
        }


def main():
    parser = argparse.ArgumentParser(description="Evaluate Infracost JSON against FinOps Policy Guardrails")
    parser.add_argument("--infracost-json", required=True, help="Path to infracost breakdown/diff JSON file")
    parser.add_argument("--env", default="nonprod", help="Target environment (nonprod or prod)")
    args = parser.parse_args()

    with open(args.infracost_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    evaluator = BudgetGateEvaluator()
    res = evaluator.evaluate_infracost_payload(data, environment=args.env)
    print(json.dumps(res, indent=2))
    sys.exit(0 if res["allowed_to_merge"] else 1)


if __name__ == "__main__":
    main()
