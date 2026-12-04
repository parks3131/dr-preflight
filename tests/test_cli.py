import json
import subprocess
import sys

from typer.testing import CliRunner

from dr_preflight.cli import MANIFEST, app

runner = CliRunner()


def test_plugin_manifest_is_pure_json():
    """The `dr` CLI runs `dr-preflight --dr-plugin-manifest` and parses stdout as JSON."""
    out = subprocess.run(
        [sys.executable, "-m", "dr_preflight.cli", "--dr-plugin-manifest"],
        capture_output=True,
        text=True,
        check=True,
    )
    manifest = json.loads(out.stdout)
    assert manifest == MANIFEST
    assert manifest["name"] == "preflight"


def test_broken_project_exits_1_and_json_lists_failures(tmp_path):
    (tmp_path / "custom.py").write_text("def chat(p, m, **kw):\n    return 1\n")
    result = runner.invoke(
        app,
        [str(tmp_path), "--offline", "--json", "--config", str(tmp_path / "none.yaml")],
        env={"DATAROBOT_API_TOKEN": "", "DATAROBOT_ENDPOINT": ""},
    )
    assert result.exit_code == 1
    data = json.loads(result.stdout)
    statuses = {d["id"]: d["status"] for d in data}
    assert statuses["credentials.token"] == "fail"
    assert statuses["agent.auth_context"] == "fail"


def test_human_output_has_checklist(tmp_path):
    result = runner.invoke(
        app,
        [str(tmp_path), "--offline", "--config", str(tmp_path / "none.yaml")],
        env={"DATAROBOT_API_TOKEN": "", "DATAROBOT_ENDPOINT": ""},
    )
    assert "Not cleared for take-off" in result.stdout
    assert "How to fix" in result.stdout
