"""Check 1: are DATAROBOT_API_TOKEN and DATAROBOT_ENDPOINT actually set?

Docs: "Create `.env` file with `DATAROBOT_API_TOKEN` and `DATAROBOT_ENDPOINT`."
https://docs.datarobot.com/latest/en/docs/agentic-ai/agentic-develop/agentic-troubleshooting.html
"""

from __future__ import annotations

import re

from ..context import ProjectContext
from ..models import CheckResult, Status
from ..regions import REGIONS, api_base

# Values people forget to replace after copying a .env template.
_PLACEHOLDER = re.compile(r"^<.*>$|your[_-]?(api)?[_-]?(key|token)|changeme|xxx+|^todo$", re.I)


def _looks_placeholder(value: str) -> bool:
    return bool(_PLACEHOLDER.search(value.strip()))


def check_credentials(ctx: ProjectContext) -> list[CheckResult]:
    target = ctx.dotenv_path.name if ctx.dotenv_path.is_file() else f"{ctx.dotenv_path} (create it)"
    results: list[CheckResult] = []

    token = ctx.token
    if token is None:
        results.append(
            CheckResult(
                id="credentials.token",
                title="API token",
                status=Status.FAIL,
                detail="DATAROBOT_API_TOKEN is not set in the environment, .env or drconfig.yaml.",
                fix=(
                    f"Add DATAROBOT_API_TOKEN=<key> to {target}. Create a key in DataRobot under "
                    "Account settings > API keys and tools, or run `dr auth login`."
                ),
            )
        )
    elif _looks_placeholder(token.value):
        results.append(
            CheckResult(
                id="credentials.token",
                title="API token",
                status=Status.FAIL,
                detail=f"Token from {token.source} is still a placeholder.",
                fix=f"Replace the placeholder in {token.source} with a real API key.",
            )
        )
    else:
        results.append(
            CheckResult(
                id="credentials.token",
                title="API token",
                status=Status.OK,
                detail=f"Found in {token.source}.",
            )
        )

    endpoint = ctx.endpoint
    us = api_base(REGIONS["US"])
    if endpoint is None:
        results.append(
            CheckResult(
                id="credentials.endpoint",
                title="Endpoint",
                status=Status.FAIL,
                detail="DATAROBOT_ENDPOINT is not set in the environment, .env or drconfig.yaml.",
                fix=f"Add DATAROBOT_ENDPOINT={us} to {target} (use the URL of your region).",
            )
        )
    elif not endpoint.value.startswith(("https://", "http://")) or _looks_placeholder(
        endpoint.value
    ):
        results.append(
            CheckResult(
                id="credentials.endpoint",
                title="Endpoint",
                status=Status.FAIL,
                detail=f"{endpoint.value!r} from {endpoint.source} is not a URL.",
                fix=f"Set it to a full URL, for example {us}",
            )
        )
    else:
        results.append(
            CheckResult(
                id="credentials.endpoint",
                title="Endpoint",
                status=Status.OK,
                detail=f"{endpoint.value}, from {endpoint.source}.",
            )
        )
    return results
