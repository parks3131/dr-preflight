from conftest import ALL_REGIONS_UP, fake_datarobot

from dr_preflight.checks.region import check_region
from dr_preflight.models import Status

US = "https://app.datarobot.com"
EU = "https://app.eu.datarobot.com"


def env(endpoint: str, token: str) -> str:
    return f"DATAROBOT_ENDPOINT={endpoint}\nDATAROBOT_API_TOKEN={token}\n"


def run(ctx, keys=ALL_REGIONS_UP):
    return {r.id: r for r in check_region(ctx, transport=fake_datarobot(keys))}


def test_matching_region_passes(make_ctx):
    result = run(make_ctx(dotenv=env(US + "/api/v2", "us-key")))["endpoint.region"]
    assert result.status is Status.OK
    assert "US" in result.detail


def test_endpoint_without_api_suffix_still_works(make_ctx):
    assert run(make_ctx(dotenv=env(US, "us-key")))["endpoint.region"].status is Status.OK


def test_wrong_region_names_the_right_url(make_ctx):
    """The story from the README: US endpoint, EU key."""
    result = run(make_ctx(dotenv=env(US, "eu-key")))["endpoint.region"]
    assert result.status is Status.FAIL
    assert "belongs to EU" in result.detail
    assert f"DATAROBOT_ENDPOINT={EU}/api/v2" in result.fix
    assert "dr auth set-url 2" in result.fix


def test_unknown_key_everywhere_is_invalid(make_ctx):
    result = run(make_ctx(dotenv=env(US, "nope")))["endpoint.region"]
    assert result.status is Status.FAIL
    assert "invalid, expired or revoked" in result.detail


def test_self_managed_401_does_not_probe_cloud(make_ctx):
    keys = {"dr.corp.example.com": "corp-key", **ALL_REGIONS_UP}
    result = run(make_ctx(dotenv=env("https://dr.corp.example.com", "us-key")), keys)
    assert result["endpoint.region"].status is Status.FAIL
    assert "Wrong region" not in result["endpoint.region"].detail


def test_unreachable_server_warns(make_ctx):
    result = run(make_ctx(dotenv=env("https://nowhere.invalid", "k")))["endpoint.region"]
    assert result.status is Status.WARN


def test_offline_skips(make_ctx):
    [result] = check_region(make_ctx(dotenv=env(US, "us-key")), offline=True)
    assert result.status is Status.SKIP


def test_missing_credentials_skip(make_ctx):
    [result] = check_region(make_ctx(), transport=fake_datarobot({}))
    assert result.status is Status.SKIP


def test_env_and_drconfig_disagree_warns(make_ctx):
    ctx = make_ctx(dotenv=env(US, "us-key"), drconfig=f"endpoint: {EU}/api/v2\ntoken: eu-key\n")
    result = run(ctx)["endpoint.consistency"]
    assert result.status is Status.WARN
    assert "app.eu.datarobot.com" in result.detail
