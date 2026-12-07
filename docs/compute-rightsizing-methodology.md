# P95/P99 Compute Rightsizing, Kubernetes Slack & Commitment Coverage Guide

**Author**: Shruti Bawase  
**Scope**: Statistical Utilization Engine (`sentinel/telemetry/percentile_analyzer.py`), Multi-Cloud VM & K8s Rightsizing (`sentinel/scanners/`), & Savings Plan Coverage (`commitment_analyzer.py`)  

---

## 1. Why Statistical Percentiles Beat Average CPU Metrics

Relying on 30-day **mean (average)** CPU/RAM utilization causes dangerous production blind spots: a service spiking to 92% CPU for 20 minutes daily might average only 14% CPU across 24 hours. Downsizing purely on averages triggers throttling and OOMKills.

Our `PercentileAnalyzer` computes **linear-interpolated P50, P95, and P99 percentiles** across hourly samples:
- **P95 Threshold Gate**: Instances are only considered for downsizing when **both** CPU P95 $\le 35\%$ and Memory P95 $\le 45\%$.
- **Conservative vs. Aggressive SKU Stepping**:
  - **2-Step Downgrade** (e.g., `Standard_D8s_v5` $\rightarrow$ `Standard_D2s_v5`): Unlocked only when CPU P99 $\le 15\%$ and Memory P99 $\le 25\%$.
  - **1-Step Downgrade** (e.g., `m6i.2xlarge` $\rightarrow$ `m6i.xlarge`): Applied for workloads with occasional P99 bursts.

---

## 2. Kubernetes Request Slack Elimination (`k8s_rightsizing.py`)

Kubernetes cluster autoscalers provision worker nodes based on pod **requests**, not actual usage. Over-declared pod requests lock expensive VM capacity even when pods sit idle:

$$\text{Recommended Request} = \lceil \text{P95 Actual Usage} \times 1.25 \rceil$$

CPU is quantized to `50m` increments (floor `100m`) and Memory to `64Mi` increments (floor `128Mi`), preserving a **25% headroom safety buffer**.

---

## 3. Reserved Instances & Savings Plan Coverage (`commitment_analyzer.py`)

Before purchasing 1-Year (`36%` discount) or 3-Year (`56%` discount) Savings Plans:
1. Run `ComputeRightsizer` first so commitments are sized to the **optimized** post-rightsizing baseline rather than wasted over-provisioned SKUs.
2. Assert existing RI utilization exceeds **85%** (if below, `CommitmentAnalyzer` emits an underutilization warning before new purchases).
3. Target **80% steady-state commitment coverage**, leaving 20% elastic headroom on On-Demand / Spot tiers.
