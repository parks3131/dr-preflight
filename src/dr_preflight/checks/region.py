"""Check 3: does the API token actually work on the endpoint it is paired with?

DataRobot's managed cloud has separate US, EU and JP servers. A key from one region is
unknown to the others, so a US endpoint with an EU key fails with HTTP 401 — often only
after a long deploy. We ask the server directly with the same call the official Python
SDK uses to validate a client: ``GET {endpoint}/api/v2/version/`` with
``Authorization: Token <key>`` (datarobot/client.py, datarobot 3.21.0).

If the configured server says 401, we try the other regions. If one of them accepts the
key, we know exactly which URL to switch to.
"""

from __future__ import annotations

import httpx

from ..context import ProjectContext
from ..models import CheckResult, Status
from ..regions import REGIONS, api_base, host_of, region_for

ID = "endpoint.region"
TITLE = "Token works on this endpoint"
TIMEOUT = httpx.Timeout(5.0)


def _probe(client: httpx.Client, base_url: str, token: str) -> int | None:
    """Return the HTTP status of the version call, or None if the server was unreachable."""
    try:
        resp = client.get(
            f"{api_base(base_url)}/version/",
            headers={"Authorization": f"Token {token}"},
        )
    except httpx.HTTPError:
        return None
    return resp.status_code


def check_region(
    ctx: ProjectContext,
    *,
    offline: bool = False,
    transport: httpx.BaseTransport | None = None,
) -> list[CheckResult]:
    results = _check_consistency(ctx)

    endpoint, token = ctx.endpoint, ctx.token
    if endpoint is None or token is None:
        results.append(
            CheckResult(ID, TITLE, Status.SKIP, "Needs both a token and an endpoint (see above).")
        )
        return results
    if offline:
        results.append(CheckResult(ID, TITLE, Status.SKIP, "Skipped because of --offline."))
        return results

    region = region_for(endpoint.value)
    label = f"{region} ({host_of(endpoint.value)})" if region else host_of(endpoint.value)

    with httpx.Client(timeout=TIMEOUT, transport=transport, follow_redirects=True) as client:
        status = _probe(client, endpoint.value, token.value)

        if status is None:
            results.append(
                CheckResult(
                    ID,
                    TITLE,
                    Status.WARN,
                    f"Could not reach {endpoint.value}.",
                    fix="Check the URL, your VPN/proxy, or run again with --offline.",
                )
            )
        elif status == 200:
            results.append(CheckResult(ID, TITLE, Status.OK, f"Key accepted by {label}."))
        elif status == 403:
            results.append(
                CheckResult(
                    ID,
                    TITLE,
                    Status.FAIL,
                    f"{label} knows the key but refused it (HTTP 403).",
                    fix="Your account may lack API access. Ask your DataRobot admin.",
                )
            )
        elif status == 401:
            results.append(_explain_401(client, ctx, region, label))
        else:
            results.append(
                CheckResult(
                    ID,
                    TITLE,
                    Status.WARN,
                    f"{endpoint.value} answered HTTP {status}; is this a DataRobot URL?",
                    fix="Use your DataRobot URL, e.g. https://app.datarobot.com/api/v2",
                )
            )
    return results


def _explain_401(
    client: httpx.Client, ctx: ProjectContext, region: str | None, label: str
) -> CheckResult:
    assert ctx.endpoint is not None and ctx.token is not None
    if region is not None:
        for other, base in REGIONS.items():
            if other == region:
                continue
            if _probe(client, base, ctx.token.value) == 200:
                new_url = api_base(base)
                set_url_choice = list(REGIONS).index(other) + 1
                return CheckResult(
                    ID,
                    TITLE,
                    Status.FAIL,
                    f"Wrong region: endpoint is {label}, but this key belongs to {other}.",
                    fix=(
                        f"Set DATAROBOT_ENDPOINT={new_url} in {ctx.endpoint.source}"
                        f" (or run `dr auth set-url {set_url_choice}`)."
                    ),
                )
    return CheckResult(
        ID,
        TITLE,
        Status.FAIL,
        f"{label} rejected the key (HTTP 401): invalid, expired or revoked.",
        fix="Create a new key under Account settings > API keys and tools, or `dr auth login`.",
    )


def _check_consistency(ctx: ProjectContext) -> list[CheckResult]:
    """Warn when .env and drconfig.yaml point at different servers.

    The `dr` CLI and your app then talk to different places: one works, the other doesn't.
    """
    env_url = ctx.environ.get("DATAROBOT_ENDPOINT") or ctx.dotenv.get("DATAROBOT_ENDPOINT")
    cfg_url = ctx.drconfig.get("endpoint")
    if not env_url or not isinstance(cfg_url, str) or not cfg_url:
        return []
    if host_of(env_url) == host_of(cfg_url):
        return []
    return [
        CheckResult(
            "endpoint.consistency",
            "Project and CLI use the same server",
            Status.WARN,
            f"Project uses {host_of(env_url)} but drconfig.yaml uses {host_of(cfg_url)}.",
            fix="Make them match, or run `dr auth set-url` to update drconfig.yaml.",
        )
    ]
