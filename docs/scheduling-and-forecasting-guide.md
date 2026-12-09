# Automated Scheduling, Spot Allocation, Anomaly Detection & OPEX Forecasting Guide

**Author**: Shruti Bawase  
**Scope**: `scheduler/cron_calendar.py`, `scheduler/auto_stop_start.py`, `scheduler/spot_orchestrator.py`, `sentinel/telemetry/anomaly_detector.py`, `sentinel/forecasting.py`  

---

## 1. Off-Hours Non-Prod Auto-Scheduling (`scheduler/`)

Development, QA, and UAT clusters typically run 168 hours/week while engineering teams actively consume them ~50 hours/week (`Mon–Fri, 8 AM – 6 PM`). Stopping idle non-prod compute during nights and weekends cuts non-prod compute spend by **~70.2%** (conservative target: **65%**).

### Mandatory Guardrails
1. **Production Isolation**: Any workload tagged `environment=prod` or `production` is strictly pinned to `HOLD_RUNNING`.
2. **Tag Override (`AutoShutdown=false`)**: Long-running load tests or overnight batch jobs opt out cleanly via resource tags.
3. **Corporate Holidays & Freeze Windows (`BusinessCalendar`)**: Scheduled release freeze windows (`FreezeWindow`) temporarily hold targeted environments active outside working hours.

---

## 2. Spot & Preemptible Capacity Orchestration (`spot_orchestrator.py`)

For stateless worker node pools and CI build runners:
- **80/20 Hybrid Split**: Places **80%** on Azure Spot (`~72%` discount) / AWS EC2 Spot (`~68%` discount) while preserving **20% On-Demand baseline** to guarantee high availability during spot evictions.
- **Eviction Risk Cap**: Automatically excludes regions/SKU families whose historical 30-day eviction rate exceeds `10%`.

---

## 3. Z-Score & EWMA Cost Anomaly Detection (`anomaly_detector.py`)

Daily cloud spend is continuously evaluated against rolling baseline statistics:

$$z = \frac{x_{\text{today}} - \mu_{\text{baseline}}}{\sigma_{\text{baseline}}}$$

An alert fires only when **both** $z \ge 2.5$ **and** dollar impact $\Delta \ge \$100/\text{day}$, eliminating noisy percentage false positives on low-cost resources while catching runaway GPU auto-scaling or NAT Gateway egress loops within 24 hours.
