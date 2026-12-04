"""Turn results into the aviation-style checklist people see in the terminal."""

from __future__ import annotations

from rich.console import Console
from rich.table import Table
from rich.text import Text

from .models import CheckResult, Status

ICONS = {
    Status.OK: ("✅", "green"),
    Status.WARN: ("⚠️ ", "yellow"),
    Status.FAIL: ("❌", "red"),
    Status.SKIP: ("⏭️ ", "dim"),
}


def render(results: list[CheckResult], console: Console, elapsed: float) -> None:
    table = Table(show_header=True, header_style="bold", box=None, padding=(0, 1))
    table.add_column("", no_wrap=True)
    table.add_column("Check", style="bold", no_wrap=True)
    table.add_column("Result")
    for r in results:
        icon, style = ICONS[r.status]
        table.add_row(icon, r.title, Text(r.detail, style=style if r.status != Status.OK else ""))

    console.print()
    console.print("[bold]dr-preflight[/bold]  pre-flight checks for your DataRobot project")
    console.print()
    console.print(table)

    fixes = [r for r in results if r.fix and r.status in (Status.FAIL, Status.WARN)]
    if fixes:
        console.print()
        console.print("[bold]How to fix[/bold]")
        for i, r in enumerate(fixes, 1):
            icon, style = ICONS[r.status]
            console.print(f" {i}. [{style}]{r.title}[/{style}]")
            for line in r.fix.splitlines():  # type: ignore[union-attr]
                console.print(f"    {line}", highlight=False, soft_wrap=True)

    counts = {s: sum(r.status == s for r in results) for s in Status}
    summary = (
        f"{counts[Status.OK]} passed, {counts[Status.FAIL]} failed, "
        f"{counts[Status.WARN]} warnings, {counts[Status.SKIP]} skipped in {elapsed:.1f}s"
    )
    console.print()
    if counts[Status.FAIL]:
        console.print(f"[bold red]✈  Not cleared for take-off.[/bold red] {summary}")
    else:
        console.print(f"[bold green]✈  Cleared for take-off.[/bold green] {summary}")
    console.print()
