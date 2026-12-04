import os

import pytest

from dr_preflight.checks.config_file import check_config_permissions
from dr_preflight.models import Status

pytestmark = pytest.mark.skipif(os.name == "nt", reason="Unix file modes")


def test_missing_config_is_skipped(make_ctx):
    [result] = check_config_permissions(make_ctx())
    assert result.status is Status.SKIP


def test_private_config_passes(make_ctx):
    [result] = check_config_permissions(make_ctx(drconfig="token: x\n", drconfig_mode=0o600))
    assert result.status is Status.OK


def test_world_readable_config_fails_with_chmod_fix(make_ctx):
    [result] = check_config_permissions(make_ctx(drconfig="token: x\n", drconfig_mode=0o644))
    assert result.status is Status.FAIL
    assert result.fix.startswith("chmod 600 ")
    assert "644" in result.detail


def test_broken_yaml_fails(make_ctx):
    [result] = check_config_permissions(make_ctx(drconfig="token: [unclosed\n"))
    assert result.status is Status.FAIL
    assert "invalid YAML" in result.detail
