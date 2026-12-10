"""
Automated Unit Test Suite for Shift-Left PR Budget Gates,
Tag Compliance Auditing, Cost-Center Chargeback & Markdown Commenting
Author: Shruti Bawase
"""

import unittest

from sentinel.governance.tag_compliance import TagComplianceAuditor
from sentinel.governance.budget_gate import BudgetGateEvaluator
from sentinel.governance.chargeback import ChargebackLedger
from sentinel.governance.pr_commenter import PRCostCommentBuilder


class TestFinOpsGovernance(unittest.TestCase):

    def test_tag_compliance_auditor_and_policy_threshold(self):
        auditor = TagComplianceAuditor(max_untagged_spend_pct=5.0)
        resources = [
            {
                "name": "aks-prod-node",
                "cloud": "azure",
                "monthly_cost": 950.0,
                "tags": {"CostCenter": "CC-PAY-01", "Environment": "prod", "Owner": "sre@company.dev"}
            },
            {
                "name": "shadow-dev-vm",
                "cloud": "aws",
                "monthly_cost": 50.0,
                "tags": {"Environment": "dev"}
            },
        ]
        res = auditor.audit_resources(resources)
        self.assertEqual(res["total_resources"], 2)
        self.assertEqual(res["compliant_resources"], 1)
        self.assertEqual(res["unallocated_spend_usd"], 50.0)
        self.assertEqual(res["untagged_spend_pct"], 5.0)
        self.assertTrue(res["policy_passed"])

        # Missing tag on larger cost violates 5% threshold
        resources[1]["monthly_cost"] = 100.0
        fail_res = auditor.audit_resources(resources)
        self.assertFalse(fail_res["policy_passed"])
        self.assertEqual(fail_res["non_compliant_resources"][0]["missing_tags"], ["CostCenter", "Owner"])

    def test_budget_gate_pass_warn_and_block_verdicts(self):
        gate = BudgetGateEvaluator()

        pass_res = gate.evaluate_infracost_payload({"diffTotalMonthlyCost": "120", "totalMonthlyCost": "820"}, "nonprod")
        self.assertEqual(pass_res["verdict"], "PASS")
        self.assertTrue(pass_res["allowed_to_merge"])

        warn_res = gate.evaluate_infracost_payload({"diffTotalMonthlyCost": "310", "totalMonthlyCost": "1010"}, "nonprod")
        self.assertEqual(warn_res["verdict"], "WARN")
        self.assertTrue(warn_res["allowed_to_merge"])

        block_res = gate.evaluate_infracost_payload({"diffTotalMonthlyCost": "550", "totalMonthlyCost": "1250"}, "nonprod")
        self.assertEqual(block_res["verdict"], "BLOCK")
        self.assertFalse(block_res["allowed_to_merge"])

    def test_budget_gate_blocks_disallowed_nonprod_gpu_sku(self):
        gate = BudgetGateEvaluator()
        payload = {
            "diffTotalMonthlyCost": "180",
            "totalMonthlyCost": "380",
            "projects": [{
                "diff": {
                    "resources": [{
                        "name": "azurerm_linux_virtual_machine.gpu_dev",
                        "monthlyCost": "180",
                        "metadata": {"sku": "Standard_NC24ads_A100_v4"}
                    }]
                }
            }]
        }
        nonprod_res = gate.evaluate_infracost_payload(payload, environment="nonprod")
        self.assertEqual(nonprod_res["verdict"], "BLOCK")
        self.assertFalse(nonprod_res["allowed_to_merge"])

        # Allowed in prod if under dollar cap
        prod_res = gate.evaluate_infracost_payload(payload, environment="prod")
        self.assertEqual(prod_res["verdict"], "PASS")

    def test_chargeback_ledger_proportional_shared_allocation(self):
        ledger = ChargebackLedger()
        report = ledger.generate_chargeback_report(
            billing_records=[
                {"monthly_cost": 700.0, "tags": {"CostCenter": "Payments"}},
                {"monthly_cost": 300.0, "tags": {"CostCenter": "DataScience"}},
                {"monthly_cost": 100.0, "tags": {}},
            ],
            shared_platform_cost_usd=900.0
        )
        # Allocatable overhead = 900 shared + 100 unallocated = 1000
        # Payments = 70% -> 700 direct + 700 overhead = 1400
        depts = {d["cost_center"]: d for d in report["departments"]}
        self.assertEqual(report["grand_total_usd"], 2000.0)
        self.assertEqual(depts["Payments"]["total_chargeback_usd"], 1400.0)
        self.assertEqual(depts["DataScience"]["total_chargeback_usd"], 600.0)

    def test_pr_comment_builder_markdown_formatting(self):
        gate = BudgetGateEvaluator()
        res = gate.evaluate_infracost_payload({"diffTotalMonthlyCost": "620", "totalMonthlyCost": "1220"}, "nonprod")
        md = PRCostCommentBuilder.render_markdown_comment(res)
        self.assertIn("BLOCKED", md)
        self.assertIn("+$620.00/mo", md)
        self.assertIn("Blocking Policy Violations", md)


if __name__ == "__main__":
    unittest.main()
