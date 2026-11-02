"""
FinOps Sentinel CLI
Author: Shruti Bawase
"""

import sys
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from sentinel.scanners.disk_scanner import DiskScanner
from sentinel.scanners.ip_scanner import IPScanner
from sentinel.scanners.compute_rightsizing import ComputeRightsizer
from scheduler.auto_stop_start import EnvironmentScheduler

console = Console()

def run_finops_scan():
    console.print(Panel.fit(
        "[bold cyan]💰 Cloud FinOps Sentinel[/bold cyan]\n"
        "[dim]Automated Waste Reaper, Rightsizing & Schedule Optimization[/dim]\n"
        "[italic green]Designed by Shruti Bawase[/italic green]",
        border_style="cyan"
    ))

    disk_scanner = DiskScanner()
    ip_scanner = IPScanner()
    rightsizer = ComputeRightsizer()
    scheduler = EnvironmentScheduler()

    disks = disk_scanner.scan_unattached_disks()
    ips = ip_scanner.scan_idle_public_ips()
    rightsizing = rightsizer.evaluate_rightsizing()
    schedule_stats = scheduler.calculate_off_hours_savings(12500.00)

    # Orphaned Disk Table
    t1 = Table(title="💽 Orphaned Managed Disks (Unattached)", show_lines=True)
    t1.add_column("Disk Name", style="white")
    t1.add_column("Size", style="cyan")
    t1.add_column("Tier", style="yellow")
    t1.add_column("Monthly Waste", style="bold red")

    total_disk_waste = sum(d["monthly_cost"] for d in disks)
    for d in disks:
        t1.add_row(d["name"], f"{d['size_gb']} GB", d["tier"], f"${d['monthly_cost']:.2f}")

    console.print(t1)

    # Rightsizing Recommendations Table
    t2 = Table(title="⚡ Compute Rightsizing Opportunities (P95 Telemetry)", show_lines=True)
    t2.add_column("VM Name", style="white")
    t2.add_column("Current SKU", style="dim")
    t2.add_column("Recommended SKU", style="bold green")
    t2.add_column("Monthly Savings", style="bold green")

    total_rightsizing_savings = sum(r["monthly_savings"] for r in rightsizing)
    for r in rightsizing:
        t2.add_row(r["vm_name"], r["current_sku"], r["recommended_sku"], f"${r['monthly_savings']:.2f}")

    console.print(t2)

    # Summary Panel
    total_recurring_savings = total_disk_waste + sum(ip["monthly_cost"] for ip in ips) + total_rightsizing_savings + schedule_stats["estimated_monthly_savings"]
    console.print(Panel(
        f"[bold white]Total Monthly Recurring Savings Identified:[/bold white] [bold green]${total_recurring_savings:,.2f} / month[/bold green]\n"
        f"[bold white]Annualized Impact:[/bold white] [bold yellow]${total_recurring_savings * 12:,.2f} / year[/bold yellow]\n"
        f"[dim]Non-Prod Auto-Shutdown Potential: {schedule_stats['savings_percentage']}% reduction (${schedule_stats['estimated_monthly_savings']:,.2f}/mo)[/dim]",
        title="📊 Executive FinOps ROI Summary",
        border_style="green"
    ))

if __name__ == "__main__":
    run_finops_scan()
