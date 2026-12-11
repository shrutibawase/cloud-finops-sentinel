"""
End-to-End FinOps Integration & Packaging Security Test Suite
Tests live HTTP /healthz, /audit, and Prometheus /metrics endpoints alongside
Dockerfile and Helm Chart Zero-Trust security invariants.
Author: Shruti Bawase
"""

import os
import json
import threading
import unittest
import urllib.request

from sentinel.metrics_exporter import serve_finops_http


BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class TestEndToEndFinOps(unittest.TestCase):

    def test_live_http_finops_health_audit_and_metrics(self):
        server = serve_finops_http(host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        try:
            # 1. Health endpoint
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                health = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(health["status"], "healthy")

            # 2. JSON /audit endpoint
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/audit", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                audit = json.loads(resp.read().decode("utf-8"))
                self.assertGreater(audit["total_monthly_savings_usd"], 10000.0)
                self.assertGreater(audit["forecast_12_month"]["opex_reduction_pct"], 25.0)

            # 3. Prometheus /metrics endpoint
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/metrics", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                metrics_text = resp.read().decode("utf-8")
                self.assertIn("finops_total_monthly_savings_usd", metrics_text)
                self.assertIn('finops_monthly_waste_by_cloud_usd{cloud="azure"}', metrics_text)
                self.assertIn("finops_anomaly_zscore", metrics_text)
        finally:
            server.shutdown()
            server.server_close()

    def test_dockerfile_nonroot_and_healthcheck(self):
        with open(os.path.join(BASE_DIR, "Dockerfile"), "r", encoding="utf-8") as f:
            dockerfile = f.read()
        self.assertIn("FROM python:3.13-slim AS builder", dockerfile)
        self.assertIn("USER 10001:10001", dockerfile)
        self.assertIn("EXPOSE 9105", dockerfile)
        self.assertIn("HEALTHCHECK", dockerfile)

    def test_helm_chart_zero_trust_and_cronjob(self):
        chart_dir = os.path.join(BASE_DIR, "deploy", "helm", "finops-sentinel")
        with open(os.path.join(chart_dir, "Chart.yaml"), "r", encoding="utf-8") as f:
            self.assertIn("version: 1.0.0", f.read())

        with open(os.path.join(chart_dir, "values.yaml"), "r", encoding="utf-8") as f:
            vals = f.read()
            self.assertIn("runAsNonRoot: true", vals)
            self.assertIn("readOnlyRootFilesystem: true", vals)
            self.assertIn("allowPrivilegeEscalation: false", vals)

        with open(os.path.join(chart_dir, "templates", "cronjob.yaml"), "r", encoding="utf-8") as f:
            cron = f.read()
            self.assertIn("kind: CronJob", cron)
            self.assertIn('"python", "cli.py", "--json"', cron)


if __name__ == "__main__":
    unittest.main()
