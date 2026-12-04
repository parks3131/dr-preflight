"""All pre-flight checks. Each check is a plain function: context in, results out."""

from __future__ import annotations

import httpx

from ..context import ProjectContext
from ..models import CheckResult
from .auth_context import check_auth_context
from .config_file import check_config_permissions
from .credentials import check_credentials
from .region import check_region


def run_all(
    ctx: ProjectContext,
    *,
    offline: bool = False,
    transport: httpx.BaseTransport | None = None,
) -> list[CheckResult]:
    results: list[CheckResult] = []
    results += check_credentials(ctx)
    results += check_config_permissions(ctx)
    results += check_region(ctx, offline=offline, transport=transport)
    results += check_auth_context(ctx)
    return results


__all__ = ["run_all"]
