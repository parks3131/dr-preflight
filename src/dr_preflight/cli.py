"""Command-line entry point.

Runs two ways:
  dr-preflight [PATH]          standalone, after `pipx install dr-preflight`
  dr preflight [PATH]          as a DataRobot CLI plugin (the `dr-` prefix on PATH is enough)
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from . import __version__
from .checks import run_all
from .context import ProjectContext
from .models import Status
from .render import render

PLUGIN_MANIFEST_FLAG = "--dr-plugin-manifest"

# Printed when the DataRobot CLI discovers us. Must be fast, offline and JSON-only.
# https://cli.datarobot.com/dev-docs/development/plugins/
MANIFEST = {
    "name": "preflight",
    "version": __version__,
    "description": "Pre-flight checks: credentials, region, config safety, agent auth context",
    "authentication": False,
}

app = typer.Typer(add_completion=False, rich_markup_mode="rich")


@app.command()
def preflight(
    path: Annotated[
        Path,
        typer.Argument(help="Project folder to check.", exists=True, file_okay=False),
    ] = Path("."),
    offline: Annotated[
        bool, typer.Option("--offline", help="Skip checks that call DataRobot.")
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Machine-readable output.")] = False,
    config: Annotated[
        Path | None,
        typer.Option("--config", help="Path to drconfig.yaml (default: the CLI's own)."),
    ] = None,
    version: Annotated[bool, typer.Option("--version", help="Show version and exit.")] = False,
) -> None:
    """Catch DataRobot setup mistakes in seconds, before a slow deploy fails."""
    if version:
        typer.echo(__version__)
        raise typer.Exit()

    started = time.perf_counter()
    ctx = ProjectContext.load(path, drconfig_path=config)
    results = run_all(ctx, offline=offline)
    elapsed = time.perf_counter() - started

    if as_json:
        typer.echo(json.dumps([r.to_dict() for r in results], indent=2))
    else:
        render(results, Console(), elapsed)

    if any(r.status == Status.FAIL for r in results):
        raise typer.Exit(code=1)


def main() -> None:
    if sys.argv[1:] == [PLUGIN_MANIFEST_FLAG]:
        sys.stdout.write(json.dumps(MANIFEST))
        sys.stdout.flush()
        return
    app()


if __name__ == "__main__":
    main()
