"""
utils/logger.py -- Rich-based colored console logging.
"""

import sys

from rich.console import Console
from rich.table import Table

# force_terminal=True bypasses Rich's legacy Windows cp1252 renderer so
# Unicode characters don't cause UnicodeEncodeError on Windows terminals.
console = Console(force_terminal=True, legacy_windows=False, highlight=False)


def log_info(msg: str) -> None:
    """Print informational message in white."""
    console.print(f"  {msg}", style="white")


def log_success(msg: str) -> None:
    """Print success message in green with checkmark."""
    console.print(f"[green]>> {msg}[/green]")


def log_warning(msg: str) -> None:
    """Print warning message in yellow with warning prefix."""
    console.print(f"[yellow]!! {msg}[/yellow]")


def log_error(msg: str) -> None:
    """Print error message in red with X prefix."""
    console.print(f"[red]XX {msg}[/red]")


def log_job_start(category: str, city: str, job_num: int, total_jobs: int) -> None:
    """Print a blue divider line with job info."""
    console.print(
        f"\n[blue]{'-' * 60}[/blue]\n"
        f"[blue]Job {job_num}/{total_jobs} | {category} in {city}[/blue]\n"
        f"[blue]{'-' * 60}[/blue]"
    )


def log_summary_table(results: list[dict]) -> None:
    """
    Print a Rich table summarizing all completed jobs.

    Each dict in results should have keys:
        category, city, leads_found, status
    """
    table = Table(title="Scrape Summary", show_lines=True)
    table.add_column("Category", style="cyan", no_wrap=False)
    table.add_column("City", style="cyan", no_wrap=True)
    table.add_column("Leads Found", justify="right", style="green")
    table.add_column("Status", style="white")

    for row in results:
        status = row.get("status", "")
        status_color = "green" if status == "ok" else "red"
        table.add_row(
            row.get("category", ""),
            row.get("city", ""),
            str(row.get("leads_found", 0)),
            f"[{status_color}]{status}[/{status_color}]",
        )

    console.print(table)
