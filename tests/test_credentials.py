from dr_preflight.checks.credentials import check_credentials
from dr_preflight.models import Status


def by_id(results):
    return {r.id: r for r in results}


def test_missing_everything_fails_with_fixes(make_ctx):
    results = by_id(check_credentials(make_ctx()))
    assert results["credentials.token"].status is Status.FAIL
    assert results["credentials.endpoint"].status is Status.FAIL
    assert "DATAROBOT_API_TOKEN" in results["credentials.token"].fix
    assert "app.datarobot.com/api/v2" in results["credentials.endpoint"].fix


def test_dotenv_values_pass(make_ctx):
    ctx = make_ctx(
        dotenv="DATAROBOT_API_TOKEN=abc123\nDATAROBOT_ENDPOINT=https://app.datarobot.com/api/v2\n"
    )
    results = by_id(check_credentials(ctx))
    assert results["credentials.token"].status is Status.OK
    assert ".env" in results["credentials.token"].detail
    assert results["credentials.endpoint"].status is Status.OK


def test_placeholder_token_from_template_is_caught(make_ctx):
    ctx = make_ctx(dotenv="DATAROBOT_API_TOKEN=<your_api_key>\n")
    assert by_id(check_credentials(ctx))["credentials.token"].status is Status.FAIL


def test_environment_wins_over_dotenv(make_ctx):
    ctx = make_ctx(
        dotenv="DATAROBOT_API_TOKEN=from-file\n",
        environ={"DATAROBOT_API_TOKEN": "from-env"},
    )
    assert ctx.token.value == "from-env"
    assert "environment" in ctx.token.source


def test_drconfig_is_last_fallback(make_ctx):
    ctx = make_ctx(drconfig="endpoint: https://app.eu.datarobot.com/api/v2\ntoken: k\n")
    results = by_id(check_credentials(ctx))
    assert results["credentials.token"].status is Status.OK
    assert "drconfig.yaml" in results["credentials.endpoint"].detail


def test_endpoint_must_be_a_url(make_ctx):
    ctx = make_ctx(dotenv="DATAROBOT_API_TOKEN=a\nDATAROBOT_ENDPOINT=app.datarobot.com\n")
    assert by_id(check_credentials(ctx))["credentials.endpoint"].status is Status.FAIL
