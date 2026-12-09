"""
Cloud FinOps Sentinel Interactive & Automation CLI
Orchestrates Multi-Cloud Waste Discovery, P95 Compute & K8s Rightsizing,
Off-Hours Scheduling, Spot Allocation, Spend Anomaly Alerts & OPEX Forecasting.
Author: Shruti Bawase
"""

import argparse
import json
from typing import Optional

from sentinel.discovery_engine import MultiCloudDiscoveryEngine
from sentinel.scanners.compute_rightsizing import ComputeRightsizer
from sentinel.scanners.k8s_rightsizing import KubernetesRightsizer
from sentinel.scanners.commitment_analyzer import CommitmentAnalyzer
from sentinel.telemetry.anomaly_detector import SpendAnomalyDetector
from sentinel.forecasting import CostForecastSimulator
from scheduler.auto_stop_start import EnvironmentScheduler
from scheduler.spot_orchestrator import SpotAllocator

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    HAS_RICH = True
    console = Console()
except ImportError:
    HAS_RICH = False


def collect_finops_audit(cloud_filter: Optional[str] = None) -> dict:
    discovery = MultiCloudDiscoveryEngine().run_discovery(cloud_filter=cloud_filter)
    rightsizer = ComputeRightsizer().evaluate_rightsizing(cloud_filter=cloud_filter)
    k8s_recs = KubernetesRightsizer().evaluate_workloads()
    schedule_stats = EnvironmentScheduler().calculate_off_hours_savings(12500.00)
    spot_summary = SpotAllocator().evaluate_spot_candidates([
        {"name": "aks-batch-pool", "cloud": "azure", "stateless": True, "region_eviction_rate_pct": 4.2, "monthly_cost": 2200.00},
        {"name": "eks-ci-runners", "cloud": "aws", "stateless": True, "region_eviction_rate_pct": 3.1, "monthly_cost": 1400.00},
    ])
    commitment = CommitmentAnalyzer().analyze_commitments(6000.00, 4000.00)
    anomaly = SpendAnomalyDetector().evaluate_daily_spend(
        "AKS-GPU-Inference-Pool",
        [410.0, 415.0, 422.0, 408.0, 419.0, 425.0, 412.0],
        1390.0
    )

    total_monthly_savings = round(
        discovery.total_monthly_waste_usd
        + sum(r["monthly_savings"] for r in rightsizer)
        + sum(k["monthly_savings"] for k in k8s_recs)
        + schedule_stats["estimated_monthly_savings"]
        + spot_summary["total_monthly_savings"]
        + commitment["projected_monthly_savings"],
        2
    )

    forecast = CostForecastSimulator().simulate_12_month_trajectory(
        current_monthly_baseline_usd=48000.00,
        identified_monthly_savings_usd=total_monthly_savings
    )

    return {
        "discovery": discovery.to_dict(),
        "vm_rightsizing": rightsizer,
        "kubernetes_rightsizing": k8s_recs,
        "schedule_savings": schedule_stats,
        "spot_allocation": spot_summary,
        "commitment_coverage": commitment,
        "spend_anomaly": anomaly,
        "total_monthly_savings_usd": total_monthly_savings,
        "total_annualized_savings_usd": round(total_monthly_savings * 12, 2),
        "forecast_12_month": forecast,
    }


def run_finops_scan():
    parser = argparse.ArgumentParser(description="Cloud FinOps Sentinel CLI")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON audit output for CI pipelines")
    parser.add_argument("--cloud", choices=["azure", "aws"], default=None, help="Filter discovery/rightsizing by cloud provider")
    args = parser.parse_args()

    report = collect_finops_audit(cloud_filter=args.cloud)

    if args.json:
        print(json.dumps(report, indent=2))
        return

    if HAS_RICH:
        console.print(Panel.fit(
            "[bold cyan]💰 Cloud FinOps Sentinel[/bold cyan]\n"
            "[dim]Multi-Cloud Discovery | P95 Rightsizing | Scheduling | Spot | Anomaly Detection[/dim]\n"
            "[italic green]Designed by Shruti Bawase[/italic green]",
            border_style="cyan"
        ))

        t1 = Table(title="💽 Multi-Cloud Waste Discovery", show_lines=True)
        t1.add_column("Resource", style="white")
        t1.add_column("Cloud", style="cyan")
        t1.add_column("Monthly Waste", style="bold red")
        for d in report["discovery"]["findings"]["disks"]:
            t1.add_row(f"Disk: {d['name']}", d["cloud"].upper(), f"${d['monthly_cost']:.2f}")
        for g in report["discovery"]["findings"]["gateways"]:
            t1.add_row(f"Gateway: {g['name']}", g["cloud"].upper(), f"${g['monthly_cost']:.2f}")
        console.print(t1)

        t2 = Table(title="⚡ Compute & Kubernetes Rightsizing (P95 Telemetry)", show_lines=True)
        t2.add_column("Workload", style="white")
        t2.add_column("Optimization", style="bold green")
        t2.add_column("Monthly Savings", style="bold green")
        for r in report["vm_rightsizing"]:
            t2.add_row(r["vm_name"], f"{r['current_sku_id']} -> {r['recommended_sku_id']}", f"${r['monthly_savings']:.2f}")
        for k in report["kubernetes_rightsizing"]:
            t2.add_row(f"k8s/{k['deployment']}", f"{k['current_requests']['cpu']} -> {k['recommended_requests']['cpu']}", f"${k['monthly_savings']:.2f}")
        console.print(t2)

        anom = report["spend_anomaly"]
        console.print(Panel(
            f"[bold white]Total Monthly Savings Identified:[/bold white] [bold green]${report['total_monthly_savings_usd']:,.2f} / month[/bold green]\n"
            f"[bold white]12-Month Cumulative Forecast Savings:[/bold white] [bold yellow]${report['forecast_12_month']['cumulative_savings_usd']:,.2f}[/bold yellow] "
            f"({report['forecast_12_month']['opex_reduction_pct']}% OPEX Cut)\n"
            f"[bold red]Active Anomaly Alert:[/bold red] {anom['service']} spiked to ${anom['latest_daily_usd']:.2f}/day (Z={anom['z_score']}, {anom['severity']})",
            title="📊 Executive FinOps ROI & Anomaly Summary",
            border_style="green"
        ))
    else:
        anom = report["spend_anomaly"]
        print("=" * 75)
        print("💰 Cloud FinOps Sentinel - Designed by Shruti Bawase")
        print("Multi-Cloud Discovery | P95 Rightsizing | Scheduling | Anomaly & Forecast")
        print("=" * 75)
        print(f"• Discovery Waste Identified:  ${report['discovery']['total_monthly_waste_usd']:,.2f}/mo ({report['discovery']['counts']['total_resources']} resources)")
        print(f"• VM/EC2 Rightsizing Savings:  ${sum(r['monthly_savings'] for r in report['vm_rightsizing']):,.2f}/mo")
        print(f"• K8s Slack Savings:           ${sum(k['monthly_savings'] for k in report['kubernetes_rightsizing']):,.2f}/mo")
        print(f"• Off-Hours Schedule Savings:  ${report['schedule_savings']['estimated_monthly_savings']:,.2f}/mo")
        print(f"• Spot Allocation Savings:     ${report['spot_allocation']['total_monthly_savings']:,.2f}/mo")
        print(f"• Savings Plan Coverage ROI:   ${report['commitment_coverage']['projected_monthly_savings']:,.2f}/mo")
        print("-" * 75)
        print(f"🚀 Total Monthly Savings:      ${report['total_monthly_savings_usd']:,.2f}/mo")
        print(f"📈 12-Mo Forecast Savings:     ${report['forecast_12_month']['cumulative_savings_usd']:,.2f} ({report['forecast_12_month']['opex_reduction_pct']}% OPEX Cut)")
        print(f"🚨 Spend Anomaly Alert:        {anom['service']} = ${anom['latest_daily_usd']:.2f}/day (Z={anom['z_score']}, {anom['severity']})")
        print("=" * 75)


if __name__ == "__main__":
    run_finops_scan()
