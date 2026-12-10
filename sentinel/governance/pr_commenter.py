"""
GitHub Pull Request FinOps Breakdown & Guardrail Comment Renderer
Formats BudgetGateEvaluator results into structured GitHub PR Markdown comments
highlighting monthly delta, annualized impact, policy violations, and resource diffs.
Author: Shruti Bawase
"""

from typing import Dict, Any, List


class PRCostCommentBuilder:
    """Builds executive GitHub Pull Request FinOps review comments."""

    STATUS_BADGES = {
        "PASS": "✅ PASSED",
        "WARN": "⚠️ WARNING (Approaching Budget Cap)",
        "BLOCK": "🛑 BLOCKED (Policy Violation)",
    }

    @classmethod
    def render_markdown_comment(cls, gate_result: Dict[str, Any]) -> str:
        verdict = gate_result.get("verdict", "PASS")
        badge = cls.STATUS_BADGES.get(verdict, verdict)
        monthly_delta = gate_result.get("monthly_delta_usd", 0.0)
        annual_delta = gate_result.get("annual_delta_usd", 0.0)
        sign = "+" if monthly_delta >= 0 else ""

        lines: List[str] = [
            "## 💰 Cloud FinOps Sentinel — Pull Request Budget Gate",
            "",
            f"**Gate Verdict:** {badge} (`env: {gate_result.get('environment', 'nonprod')}`)",
            "",
            "| Metric | Baseline | Proposed | Delta |",
            "|---|---|---|---|",
            f"| **Monthly OPEX** | ${gate_result.get('past_monthly_usd', 0.0):,.2f} | "
            f"${gate_result.get('proposed_monthly_usd', 0.0):,.2f} | "
            f"**{sign}${monthly_delta:,.2f}/mo** ({sign}${annual_delta:,.2f}/yr) |",
            "",
        ]

        violations = gate_result.get("violations", [])
        if violations:
            lines.append("### 🚨 Blocking Policy Violations")
            for v in violations:
                lines.append(f"- ❌ {v}")
            lines.append("")

        warnings = gate_result.get("warnings", [])
        if warnings:
            lines.append("### ⚠️ FinOps Advisory Warnings")
            for w in warnings:
                lines.append(f"- ⚠️ {w}")
            lines.append("")

        resources = gate_result.get("resources", [])
        if resources:
            lines.append("### 📦 Resource Cost Breakdown")
            lines.append("| Resource | SKU | Monthly Delta |")
            lines.append("|---|---|---|")
            for res in resources:
                sku_txt = res.get("sku") or "-"
                lines.append(f"| `{res['name']}` | `{sku_txt}` | ${res['monthly_delta_usd']:,.2f} |")
            lines.append("")

        lines.append("*Automated Shift-Left Guardrail by Cloud FinOps Sentinel (Shruti Bawase)*")
        return "\n".join(lines)
