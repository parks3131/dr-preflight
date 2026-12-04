"""Check 2: is ~/.config/datarobot/drconfig.yaml private (mode 600)?

The file holds your API key in plain text. The CLI docs ask for 0600 and note that
older CLI versions created it as 0644 (readable by every user on the machine).
https://cli.datarobot.com/dev-docs/commands/auth/
"""

from __future__ import annotations

import os
import stat

from ..context import ProjectContext
from ..models import CheckResult, Status

ID = "config.permissions"
TITLE = "drconfig.yaml is private"


def check_config_permissions(ctx: ProjectContext) -> list[CheckResult]:
    path = ctx.drconfig_path
    if path is None or not path.is_file():
        return [
            CheckResult(
                id=ID,
                title=TITLE,
                status=Status.SKIP,
                detail=f"No config at {path}. Only needed if you use the `dr` CLI.",
            )
        ]

    if ctx.drconfig_error:
        return [
            CheckResult(
                id=ID,
                title=TITLE,
                status=Status.FAIL,
                detail=f"{path} could not be read: {ctx.drconfig_error}",
                fix="Fix the YAML by hand, or delete the file and run `dr auth login` again.",
            )
        ]

    if os.name == "nt":
        return [
            CheckResult(
                id=ID,
                title=TITLE,
                status=Status.SKIP,
                detail="Unix file modes do not apply on Windows.",
            )
        ]

    mode = stat.S_IMODE(path.stat().st_mode)
    if mode & 0o077:
        return [
            CheckResult(
                id=ID,
                title=TITLE,
                status=Status.FAIL,
                detail=f"{path} has mode {mode:o}; other users can read your API key.",
                fix=f"chmod 600 {path}",
            )
        ]
    return [
        CheckResult(
            id=ID,
            title=TITLE,
            status=Status.OK,
            detail=f"{path} has mode {mode:o}.",
        )
    ]
