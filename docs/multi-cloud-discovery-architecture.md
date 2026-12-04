# Multi-Cloud FinOps Discovery & Pricing Architecture

**Author**: Shruti Bawase  
**Scope**: Multi-Cloud Resource Discovery Engine (`sentinel/scanners/`, `sentinel/pricing_catalog.py`, `sentinel/discovery_engine.py`)  

---

## 1. Architecture Overview

Cloud infrastructure waste typically accumulates across four silent resource categories:
1. **Unattached Managed Disks & EBS Volumes**: Storage orphaned after VM/EC2 instance termination (`created_days_ago >= 30`).
2. **Unassociated Public IPs & Elastic IPs**: Static IPv4 allocations reserved without active NIC bindings (`idle_duration_days >= 14`).
3. **Aged Disk & EBS Snapshots**: Point-in-time snapshots kept indefinitely after their source disks were decommissioned (`age_days >= 90`).
4. **Idle Load Balancers & NAT Gateways**: Provisioned L4/L7 ingress gateways (`Application Gateway v2`, `AWS ALB`, `NAT Gateway`) with zero backend targets or zero flows.

The `MultiCloudDiscoveryEngine` aggregates findings across **Microsoft Azure** and **AWS**, applying centralized unit pricing (`MultiCloudPricingCatalog`) and strict governance tag filtering (`SkipReap=true`).

```mermaid
flowchart LR
    subgraph SCANNERS["🔍 Multi-Cloud Scanners"]
        DISK["DiskScanner\n(Azure Disks & AWS EBS)"]
        IP["IPScanner\n(Azure PIP & AWS EIP)"]
        SNAP["SnapshotScanner\n(Age > 90d Threshold)"]
        LB["LoadBalancerScanner\n(0 Backend Targets)"]
    end

    CATALOG["💲 MultiCloudPricingCatalog\n(Normalized Monthly USD Rates)"]
    ENGINE["⚙️ MultiCloudDiscoveryEngine\n(SkipReap Tag Guard & Cloud Breakdown)"]
    REPORT["📊 DiscoveryReport\n(Monthly & Annualized OPEX Waste)"]

    DISK --> ENGINE
    IP --> ENGINE
    SNAP --> ENGINE
    LB --> ENGINE
    CATALOG --> SCANNERS
    ENGINE --> REPORT
```

---

## 2. Governance & Safety Guardrails

- **Exemption Tagging (`SkipReap=true`)**: Any disk or snapshot carrying `SkipReap=true` (such as DR replicas or SOC 2 golden images) is excluded from reap-eligible waste totals by default.
- **Age & Idle Thresholds**: Newly created volumes or snapshots within grace periods (`< 30d` disks, `< 14d` IPs/gateways, `< 90d` snapshots) are never flagged prematurely.
- **Multi-Cloud Parity**: Resources use standardized schemas (`resource_id`, `cloud`, `monthly_cost`, `reap_eligible`) so downstream reaping, rightsizing, and reporting engines treat Azure and AWS resources uniformly.
