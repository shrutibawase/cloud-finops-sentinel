# Shift-Left FinOps Governance, PR Budget Gates & Chargeback Guide

**Author**: Shruti Bawase  
**Scope**: `policies/finops_guardrails.json`, `sentinel/governance/`, `.github/workflows/infracost-gate.yml`  

---

## 1. Shift-Left Budget Enforcement Architecture

Reactive monthly bill shock happens because Terraform configurations are reviewed solely for syntax and IAM permissions — ignoring monthly dollar impact until weeks after `terraform apply`.

The **Shift-Left Budget Gate** integrates **Infracost CLI** directly with `sentinel.governance.budget_gate`:

1. Evaluates the PR's net `diffTotalMonthlyCost` against declarative guardrails in `policies/finops_guardrails.json`:
   - **`PASS`**: Monthly delta `< $250/mo` and zero prohibited SKUs.
   - **`WARN`**: Monthly delta `$250 – $499.99/mo` (renders warning banner in PR comment).
   - **`BLOCK`**: Monthly delta `>= $500/mo` **or** non-prod deployment attempts high-cost GPU SKUs (`Standard_NC24ads_A100_v4`, `p4d.24xlarge`, `g5.12xlarge`). Exit code `1` fails the PR status check automatically.

---

## 2. Tag Compliance & Unallocated Shadow Spend (`tag_compliance.py`)

Every billable cloud resource must carry mandatory cost-allocation tags:
- `CostCenter`
- `Environment`
- `Owner`

`TagComplianceAuditor` enforces a maximum **5% untagged spend ceiling** (`max_untagged_spend_pct`), pinpointing shadow resources before financial close.

---

## 3. Proportional Multi-Tenant Chargeback (`chargeback.py`)

Shared platform infrastructure (hub firewalls, Log Analytics workspaces, Kubernetes control planes) and unallocated overhead are distributed proportionally across engineering departments based on each team's verified direct `CostCenter` spend ratio, ensuring zero unattributed cloud OPEX at month-end.
