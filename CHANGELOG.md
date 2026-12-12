# Changelog

All notable engineering milestones for **Cloud FinOps Sentinel** (`shrutibawase/cloud-finops-sentinel`) are documented in this file.

## [1.0.0] - 2026-12-11

### Added — Day 5: Production Packaging, Helm Chart & E2E Release
- Prometheus OpenMetrics HTTP server (`sentinel/metrics_exporter.py`) serving `/metrics`, `/audit`, and `/healthz`.
- Multi-stage non-root `Dockerfile` (`USER 10001:10001`) and `.dockerignore`.
- Enterprise Helm Chart (`deploy/helm/finops-sentinel/`) with hardened `Deployment`, `Service`, and nightly `02:00 UTC` audit `CronJob`.
- Grafana Executive OPEX Dashboard JSON (`deploy/grafana_finops_dashboard.json`).
- End-to-end integration test suite (`tests/test_e2e_finops.py`) and Production Deployment Guide (`docs/production-deployment-and-operations.md`).

### Added — Day 4: Shift-Left Governance, PR Budget Gates & Chargeback
- Declarative FinOps policy spec (`policies/finops_guardrails.json`) with `PASS` / `WARN` / `BLOCK` budget delta rules and prohibited non-prod GPU SKUs.
- `BudgetGateEvaluator`, `TagComplianceAuditor`, `ChargebackLedger`, and `PRCostCommentBuilder` (`sentinel/governance/`).
- Enhanced Infracost CI gate (`.github/workflows/infracost-gate.yml`).

### Added — Day 3: Automated Off-Hours Scheduling, Spot & Spend Anomaly Detection
- `BusinessCalendar` & `FreezeWindow` engine (`scheduler/cron_calendar.py`), upgraded `EnvironmentScheduler`, and `SpotAllocator` (`scheduler/spot_orchestrator.py`).
- Rolling Z-Score & EWMA daily spend anomaly detector (`sentinel/telemetry/anomaly_detector.py`) and 12-month cost forecaster (`sentinel/forecasting.py`).
- Nightly scheduled CI dry-run audit workflow and upgraded `--json` / `--cloud` CLI (`cli.py`).

### Added — Day 2: Statistical P95/P99 Compute & Kubernetes Rightsizing
- `PercentileAnalyzer` (`sentinel/telemetry/percentile_analyzer.py`) and multi-cloud VM/EC2 rightsizing (`compute_rightsizing.py`).
- Kubernetes CPU/Memory request slack analyzer (`k8s_rightsizing.py`), Savings Plan coverage analyzer (`commitment_analyzer.py`), and SHA-256 audited `SentinelReaper` (`sentinel/reaper.py`).

### Added — Day 1: Multi-Cloud Discovery Engine & Pricing Catalog
- Normalized Azure & AWS pricing catalog (`sentinel/pricing_catalog.py`), `SnapshotScanner`, `LoadBalancerScanner`, upgraded `DiskScanner` / `IPScanner`, and `MultiCloudDiscoveryEngine` (`sentinel/discovery_engine.py`).
