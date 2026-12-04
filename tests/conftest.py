from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import httpx
import pytest

from dr_preflight.context import ProjectContext


@pytest.fixture
def make_ctx(tmp_path: Path) -> Callable[..., ProjectContext]:
    """Build a throwaway project folder (and drconfig.yaml) and load it.

    The real environment is never read: tests pass ``environ`` explicitly.
    """

    def _make(
        dotenv: str | None = None,
        drconfig: str | None = None,
        drconfig_mode: int = 0o600,
        files: dict[str, str] | None = None,
        environ: dict[str, str] | None = None,
    ) -> ProjectContext:
        project = tmp_path / "project"
        project.mkdir(exist_ok=True)
        if dotenv is not None:
            (project / ".env").write_text(dotenv)
        for rel, content in (files or {}).items():
            target = project / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
        cfg = tmp_path / "drconfig.yaml"
        if drconfig is not None:
            cfg.write_text(drconfig)
            cfg.chmod(drconfig_mode)
        return ProjectContext.load(project, environ=environ or {}, drconfig_path=cfg)

    return _make


def fake_datarobot(valid_keys: dict[str, str]) -> httpx.MockTransport:
    """A pretend DataRobot cloud. ``valid_keys`` maps host -> the one key that host accepts."""

    def handler(request: httpx.Request) -> httpx.Response:
        host = request.url.host
        if host not in valid_keys:
            raise httpx.ConnectError("unknown host", request=request)
        if request.url.path != "/api/v2/version/":
            return httpx.Response(404)
        if request.headers.get("Authorization") == f"Token {valid_keys[host]}":
            return httpx.Response(200, json={"major": 2, "minor": 40})
        return httpx.Response(401, json={"message": "Invalid credentials"})

    return httpx.MockTransport(handler)


ALL_REGIONS_UP = {"app.datarobot.com": "us-key", "app.eu.datarobot.com": "eu-key",
                  "app.jp.datarobot.com": "jp-key"}  # fmt: skip
