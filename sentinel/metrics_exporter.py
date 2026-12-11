"""
FinOps Sentinel Prometheus OpenMetrics Exporter & HTTP Audit Server
Exposes /metrics (Prometheus text v0.0.4), /audit (live JSON summary),
and /healthz endpoints for continuous Kubernetes & Grafana monitoring.
Author: Shruti Bawase
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, Any, Optional

from cli import collect_finops_audit
from sentinel.governance.tag_compliance import TagComplianceAuditor


def render_finops_prometheus_metrics(report: Optional[Dict[str, Any]] = None) -> str:
    """Renders FinOps ROI, cloud waste, anomaly Z-scores, and compliance metrics."""
    data = report or collect_finops_audit()
    discovery = data["discovery"]
    forecast = data["forecast_12_month"]
    anomaly = data["spend_anomaly"]

    # Calculate tag compliance across all discovered findings
    all_findings = []
    for bucket in discovery["findings"].values():
        all_findings.extend(bucket)
    tag_audit = TagComplianceAuditor().audit_resources(all_findings)

    lines = [
        "# HELP finops_total_monthly_savings_usd Identified recurring monthly OPEX savings across all engines",
        "# TYPE finops_total_monthly_savings_usd gauge",
        f'finops_total_monthly_savings_usd {data["total_monthly_savings_usd"]}',
        "# HELP finops_12m_cumulative_savings_usd Projected 12-month cumulative FinOps savings",
        "# TYPE finops_12m_cumulative_savings_usd gauge",
        f'finops_12m_cumulative_savings_usd {forecast["cumulative_savings_usd"]}',
        "# HELP finops_opex_reduction_pct Projected percentage reduction in monthly cloud OPEX",
        "# TYPE finops_opex_reduction_pct gauge",
        f'finops_opex_reduction_pct {forecast["opex_reduction_pct"]}',
        "# HELP finops_monthly_waste_by_cloud_usd Orphaned storage and gateway waste by cloud provider",
        "# TYPE finops_monthly_waste_by_cloud_usd gauge",
    ]

    for cloud, amt in sorted(discovery["monthly_waste_by_cloud"].items()):
        lines.append(f'finops_monthly_waste_by_cloud_usd{{cloud="{cloud}"}} {amt}')

    lines.extend([
        "# HELP finops_anomaly_zscore Latest Z-score from daily spend anomaly detector",
        "# TYPE finops_anomaly_zscore gauge",
        f'finops_anomaly_zscore{{service="{anomaly["service"]}",severity="{anomaly["severity"]}"}} {anomaly["z_score"]}',
        "# HELP finops_tag_compliance_pct Percentage of discovered resources carrying required FinOps tags",
        "# TYPE finops_tag_compliance_pct gauge",
        f'finops_tag_compliance_pct {tag_audit["compliance_rate_pct"]}',
    ])

    return "\n".join(lines) + "\n"


def create_metrics_handler(cloud_filter: Optional[str] = None):
    class FinOpsHTTPHandler(BaseHTTPRequestHandler):
        def _send(self, code: int, content_type: str, body: bytes):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/healthz":
                payload = json.dumps({"status": "healthy", "service": "cloud-finops-sentinel"}).encode("utf-8")
                self._send(200, "application/json", payload)
            elif self.path == "/metrics":
                report = collect_finops_audit(cloud_filter=cloud_filter)
                prom = render_finops_prometheus_metrics(report).encode("utf-8")
                self._send(200, "text/plain; version=0.0.4; charset=utf-8", prom)
            elif self.path == "/audit":
                report = collect_finops_audit(cloud_filter=cloud_filter)
                self._send(200, "application/json", json.dumps(report, indent=2).encode("utf-8"))
            else:
                self._send(404, "application/json", b'{"error": "Not found"}')

        def log_message(self, format, *args):
            return

    return FinOpsHTTPHandler


def serve_finops_http(host: str = "127.0.0.1", port: int = 9105, cloud_filter: Optional[str] = None) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), create_metrics_handler(cloud_filter=cloud_filter))
