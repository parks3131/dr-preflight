"""DataRobot managed-cloud regions.

Source: `dr auth set-url` options in https://cli.datarobot.com/dev-docs/commands/auth/
"""

from __future__ import annotations

from urllib.parse import urlparse

REGIONS: dict[str, str] = {
    "US": "https://app.datarobot.com",
    "EU": "https://app.eu.datarobot.com",
    "JP": "https://app.jp.datarobot.com",
}

API_SUFFIX = "/api/v2"


def host_of(url: str) -> str:
    return (urlparse(url).hostname or "").lower()


def region_for(url: str) -> str | None:
    """Return "US"/"EU"/"JP" for a managed-cloud URL, or None for self-managed installs."""
    host = host_of(url)
    for name, base in REGIONS.items():
        if host == host_of(base):
            return name
    return None


def api_base(url: str) -> str:
    """Normalise ``https://app.datarobot.com`` and ``.../api/v2/`` to ``.../api/v2``."""
    url = url.rstrip("/")
    return url if url.endswith(API_SUFFIX) else url + API_SUFFIX
