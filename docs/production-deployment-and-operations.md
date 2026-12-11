# Production Deployment & FinOps Operations Guide

**Author**: Shruti Bawase  
**Release Version**: `v1.0.0`  
**Deployment Targets**: Multi-Stage Docker, Kubernetes Helm (`Deployment` + `CronJob`), Prometheus & Grafana  

---

## 1. Containerized Deployment (Docker)

Build and launch the non-root Prometheus & Audit HTTP server (`USER 10001:10001`):

```bash
docker build -t cloud-finops-sentinel:1.0.0 .
docker run -d --name finops-sentinel \
  -p 9105:9105 \
  --read-only \
  --security-opt no-new-privileges:true \
  cloud-finops-sentinel:1.0.0
```

Verify liveness and live metrics endpoints:
- `http://127.0.0.1:9105/healthz` -> JSON health check
- `http://127.0.0.1:9105/audit` -> Full multi-cloud FinOps audit JSON
- `http://127.0.0.1:9105/metrics` -> Prometheus OpenMetrics gauges

---

## 2. Kubernetes Production Installation via Helm

Install the **FinOps Sentinel Helm Chart** (`deploy/helm/finops-sentinel/`), provisioning both the always-on Prometheus exporter `Deployment` and the nightly `02:00 UTC` dry-run sweep `CronJob`:

```bash
helm upgrade --install finops-sentinel ./deploy/helm/finops-sentinel \
  --namespace finops-ops \
  --create-namespace \
  --set replicaCount=2 \
  --set cronjob.enabled=true
```

---

## 3. Observability & Executive Dashboards

Import `deploy/grafana_finops_dashboard.json` into Grafana to track:
- **Total Recurring Monthly Savings (`finops_total_monthly_savings_usd`)**
- **12-Month Cumulative OPEX Savings (`finops_12m_cumulative_savings_usd`)**
- **Projected OPEX Cut % (`finops_opex_reduction_pct`)**
- **Runaway Spend Anomaly Z-Scores (`finops_anomaly_zscore`)**
- **Cloud-by-Cloud Orphaned Waste (`finops_monthly_waste_by_cloud_usd`)**
