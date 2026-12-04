from dr_preflight.checks.auth_context import check_auth_context
from dr_preflight.models import Status

GOOD = """
from datarobot_genai.core.chat import resolve_authorization_context

def chat(completion_create_params, load_model_result, **kwargs):
    completion_create_params["authorization_context"] = resolve_authorization_context(
        completion_create_params, **kwargs
    )
    return run_agent(completion_create_params)
"""

MISSING = """
def chat(completion_create_params, load_model_result, **kwargs):
    return run_agent(completion_create_params)
"""

STALE = """
from somewhere import initialize_authorization_context

def chat(completion_create_params, load_model_result, **kwargs):
    initialize_authorization_context(completion_create_params)
"""

OUTSIDE = """
import datarobot_genai.core.chat as dg

CTX = dg.resolve_authorization_context({})

def chat(completion_create_params, load_model_result, **kwargs):
    return CTX
"""


def one(ctx):
    [result] = check_auth_context(ctx)
    return result


def test_no_entrypoint_is_skipped(make_ctx):
    assert one(make_ctx()).status is Status.SKIP


def test_correct_agent_passes(make_ctx):
    result = one(make_ctx(files={"agent/custom.py": GOOD}))
    assert result.status is Status.OK
    assert "agent/custom.py" in result.detail


def test_missing_call_fails_with_snippet(make_ctx):
    result = one(make_ctx(files={"agent/custom.py": MISSING}))
    assert result.status is Status.FAIL
    assert "from datarobot_genai.core.chat import resolve_authorization_context" in result.fix


def test_stale_function_name_is_flagged(make_ctx):
    result = one(make_ctx(files={"custom.py": STALE}))
    assert result.status is Status.FAIL
    assert "does not exist" in result.detail


def test_call_outside_chat_warns(make_ctx):
    assert one(make_ctx(files={"custom.py": OUTSIDE})).status is Status.WARN


def test_async_chat_supported(make_ctx):
    code = GOOD.replace("def chat", "async def chat")
    assert one(make_ctx(files={"custom.py": code})).status is Status.OK


def test_no_chat_function_warns(make_ctx):
    assert one(make_ctx(files={"custom.py": "x = 1\n"})).status is Status.WARN


def test_syntax_error_fails(make_ctx):
    assert one(make_ctx(files={"custom.py": "def chat(:\n"})).status is Status.FAIL


def test_virtualenv_is_ignored(make_ctx):
    ctx = make_ctx(files={".venv/lib/custom.py": MISSING, "venv/custom.py": MISSING})
    assert one(ctx).status is Status.SKIP
