"""Check 4: does the agent's chat() set up the authorization context?

Docs: "Initialize authorization context in your agent's chat() function using
resolve_authorization_context() from the datarobot-genai package."
https://docs.datarobot.com/en/docs/agentic-ai/agentic-develop/agentic-authentication.html

Without it, tools fail at runtime with
"Error: Authorization context not available for tool".

We read the code with ``ast`` (a parse tree), so nothing in the project is imported or run.
Note: ``initialize_authorization_context`` appears in one DataRobot troubleshooting page but
does not exist in datarobot 3.21.0 or datarobot-genai 0.34.3, so calling it is flagged too.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import Path

from ..context import ProjectContext
from ..models import CheckResult, Status

ID = "agent.auth_context"
TITLE = "Agent sets authorization context"
GOOD = "resolve_authorization_context"
STALE = "initialize_authorization_context"
SKIP_DIRS = {
    ".git", ".venv", "venv", "env", "node_modules", "__pycache__", "site-packages",
    "build", "dist", ".tox", ".mypy_cache", ".pytest_cache", ".ruff_cache",
}  # fmt: skip
FIX_SNIPPET = (
    "In chat() add:\n"
    "  from datarobot_genai.core.chat import resolve_authorization_context\n"
    '  completion_create_params["authorization_context"] = '
    "resolve_authorization_context(completion_create_params, **kwargs)"
)


def find_entrypoints(root: Path) -> Iterator[Path]:
    """Yield every custom.py (the DRUM agent entrypoint) outside virtualenvs and caches."""
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            entries = sorted(current.iterdir())
        except OSError:
            continue
        for entry in entries:
            if entry.is_dir():
                if entry.name not in SKIP_DIRS and not entry.name.startswith("."):
                    stack.append(entry)
            elif entry.name == "custom.py":
                yield entry


def _called_names(node: ast.AST) -> set[str]:
    names: set[str] = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            func = sub.func
            if isinstance(func, ast.Name):
                names.add(func.id)
            elif isinstance(func, ast.Attribute):
                names.add(func.attr)
    return names


def _find_chat(tree: ast.Module) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "chat":
            return node
    return None


def check_file(path: Path, root: Path) -> CheckResult:
    # Forward slashes on every OS, so messages look the same on Windows.
    rel = (path.relative_to(root) if path.is_relative_to(root) else path).as_posix()
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except SyntaxError as exc:
        return CheckResult(
            ID, TITLE, Status.FAIL, f"{rel}: syntax error on line {exc.lineno}.", fix=str(exc)
        )
    except (OSError, UnicodeDecodeError) as exc:
        return CheckResult(ID, TITLE, Status.WARN, f"{rel}: could not read ({exc}).")

    chat = _find_chat(tree)
    if chat is None:
        return CheckResult(
            ID,
            TITLE,
            Status.WARN,
            f"{rel}: no top-level chat() function found.",
            fix="DataRobot agents need a chat() hook in custom.py.",
        )

    in_chat = _called_names(chat)
    where = f"{rel}:{chat.lineno}"
    if GOOD in in_chat:
        return CheckResult(ID, TITLE, Status.OK, f"{where} chat() calls {GOOD}().")
    if STALE in in_chat or STALE in _called_names(tree):
        return CheckResult(
            ID,
            TITLE,
            Status.FAIL,
            f"{where} calls {STALE}(), which does not exist in datarobot-genai.",
            fix=FIX_SNIPPET,
        )
    if GOOD in _called_names(tree):
        return CheckResult(
            ID,
            TITLE,
            Status.WARN,
            f"{rel} calls {GOOD}() outside chat(); make sure chat() runs it per request.",
        )
    return CheckResult(
        ID,
        TITLE,
        Status.FAIL,
        f"{where} chat() never calls {GOOD}(); tools will fail with "
        "'Authorization context not available'.",
        fix=FIX_SNIPPET,
    )


def check_auth_context(ctx: ProjectContext) -> list[CheckResult]:
    files = list(find_entrypoints(ctx.project_dir))
    if not files:
        return [
            CheckResult(ID, TITLE, Status.SKIP, "No custom.py agent entrypoint in this project.")
        ]
    return [check_file(path, ctx.project_dir) for path in files]
