"""Collect everything the checks need, in one place, without touching the network.

Precedence follows the DataRobot CLI docs: environment variables win over the
project ``.env`` file, which wins over ``drconfig.yaml``.
Source: https://cli.datarobot.com/dev-docs/user-guide/configuration/
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from dotenv import dotenv_values

ENDPOINT_VARS = ("DATAROBOT_ENDPOINT", "DATAROBOT_API_ENDPOINT")
TOKEN_VAR = "DATAROBOT_API_TOKEN"


def default_drconfig_path(environ: Mapping[str, str]) -> Path:
    """Where the DataRobot CLI keeps its config.

    ``DATAROBOT_CONFIG`` is set by the CLI when it runs us as a plugin;
    ``DATAROBOT_CLI_CONFIG`` is the documented user override.
    """
    for var in ("DATAROBOT_CONFIG", "DATAROBOT_CLI_CONFIG"):
        if environ.get(var):
            return Path(environ[var]).expanduser()
    return Path.home() / ".config" / "datarobot" / "drconfig.yaml"


@dataclass
class Setting:
    """A value plus where it came from, so error messages can say *which file* is wrong."""

    value: str
    source: str


@dataclass
class ProjectContext:
    project_dir: Path
    environ: Mapping[str, str]
    dotenv_path: Path
    dotenv: dict[str, str] = field(default_factory=dict)
    drconfig_path: Path | None = None
    drconfig: dict[str, Any] = field(default_factory=dict)
    drconfig_error: str | None = None

    @classmethod
    def load(
        cls,
        project_dir: Path,
        environ: Mapping[str, str] | None = None,
        drconfig_path: Path | None = None,
    ) -> ProjectContext:
        environ = dict(os.environ if environ is None else environ)
        project_dir = project_dir.resolve()
        dotenv_path = project_dir / ".env"
        dotenv = (
            {k: v or "" for k, v in dotenv_values(dotenv_path).items()}
            if dotenv_path.is_file()
            else {}
        )

        cfg_path = drconfig_path or default_drconfig_path(environ)
        drconfig: dict[str, Any] = {}
        error = None
        if cfg_path.is_file():
            try:
                loaded = yaml.safe_load(cfg_path.read_text()) or {}
                if isinstance(loaded, dict):
                    drconfig = loaded
                else:
                    error = "top level is not a mapping"
            except yaml.YAMLError as exc:
                error = f"invalid YAML: {exc}"

        return cls(
            project_dir=project_dir,
            environ=environ,
            dotenv_path=dotenv_path,
            dotenv=dotenv,
            drconfig_path=cfg_path,
            drconfig=drconfig,
            drconfig_error=error,
        )

    # -- resolved settings -------------------------------------------------

    def _lookup(self, names: tuple[str, ...], drconfig_key: str) -> Setting | None:
        for name in names:
            if self.environ.get(name):
                return Setting(self.environ[name], f"environment variable {name}")
        for name in names:
            if self.dotenv.get(name):
                return Setting(self.dotenv[name], f"{self.dotenv_path.name} ({name})")
        value = self.drconfig.get(drconfig_key)
        if isinstance(value, str) and value:
            return Setting(value, f"{self.drconfig_path} ({drconfig_key})")
        return None

    @property
    def endpoint(self) -> Setting | None:
        return self._lookup(ENDPOINT_VARS, "endpoint")

    @property
    def token(self) -> Setting | None:
        return self._lookup((TOKEN_VAR,), "token")
