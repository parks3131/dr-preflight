# dr-preflight

**Pre-flight checks for DataRobot agent projects.** It finds setup mistakes in about a second, *before* a deploy you waited eight minutes for fails.

```
$ dr preflight

      Check                              Result
 ❌   API token                          Token from .env (DATAROBOT_API_TOKEN) is still a placeholder.
 ✅   Endpoint                           https://app.datarobot.com/api/v2, from .env (DATAROBOT_ENDPOINT).
 ❌   drconfig.yaml is private           ~/.config/datarobot/drconfig.yaml has mode 644; other users can read your API key.
 ❌   Token works on this endpoint       Wrong region: endpoint is US (app.datarobot.com), but this key belongs to EU.
 ❌   Agent sets authorization context   agent/custom.py:8 chat() never calls resolve_authorization_context()

How to fix
 1. ...
 3. Token works on this endpoint
    Set DATAROBOT_ENDPOINT=https://app.eu.datarobot.com/api/v2 in .env (or run `dr auth set-url 2`).

✈  Not cleared for take-off. 1 passed, 4 failed, 0 warnings, 0 skipped in 0.9s
```

## Why

Picture this. You run `dr run deploy` on a DataRobot agent template and go get a coffee. Eight minutes later it fails. Your `.env` points at the US server, but your API key was created on the EU server, so the US server has never seen it. Nothing warned you before the wait.

`dr-preflight` works like a pilot's checklist. It reads your project, asks DataRobot one cheap question, and prints ✅ or ❌, with the exact command that fixes each ❌.

## Install

```bash
pipx install git+https://github.com/<you>/dr-preflight   # PyPI release coming
```

## Use

```bash
dr-preflight                 # check the current folder
dr-preflight path/to/agent   # check another folder
dr-preflight --offline       # skip the network check
dr-preflight --json          # for CI and scripts; exit code 1 if anything fails
```

### As a DataRobot CLI plugin

The official [`dr` CLI](https://cli.datarobot.com) finds any program named `dr-<name>` on your `PATH` that answers `--dr-plugin-manifest`. Once it's installed, this works too:

```bash
dr preflight
dr plugin list   # shows "preflight"
```

## What it checks (v0.1)

| Check | What can go wrong | Where the rule comes from |
|---|---|---|
| **API token / endpoint present** | `.env` is missing `DATAROBOT_API_TOKEN` or `DATAROBOT_ENDPOINT`, or still has the `<your_api_key>` placeholder | [Agent troubleshooting: missing environment variables](https://docs.datarobot.com/latest/en/docs/agentic-ai/agentic-develop/agentic-troubleshooting.html) |
| **Token works on this endpoint** | The key and the server are from different regions (US / EU / JP), or the key is expired | Same call the official Python SDK uses to validate a client: `GET /api/v2/version/` (`datarobot/client.py`) |
| **Project and CLI use the same server** | `.env` and `drconfig.yaml` point at different regions, so the CLI works and your app doesn't (or the other way round) | [CLI configuration precedence](https://cli.datarobot.com/dev-docs/user-guide/configuration/) |
| **drconfig.yaml is private** | The file that holds your API key in plain text is readable by other users (older CLI versions wrote `644`) | [`dr auth` docs](https://cli.datarobot.com/dev-docs/commands/auth/) |
| **Agent sets authorization context** | `chat()` in `custom.py` never calls `resolve_authorization_context()`, so tools fail at runtime with *"Authorization context not available for tool"* | [Agent authentication](https://docs.datarobot.com/en/docs/agentic-ai/agentic-develop/agentic-authentication.html) |

Settings are read the same way the `dr` CLI reads them: environment variables first, then the project's `.env`, then `~/.config/datarobot/drconfig.yaml` (or `$DATAROBOT_CLI_CONFIG`).

Agent code is read with Python's `ast` module, so nothing in your project is imported or run.

## Design notes

- **Every ❌ comes with a fix.** A red cross without a next step is just a complaint.
- **Safe by default.** It reads files and makes one `GET` request per region at most. It never writes, uploads, or prints your token.
- **Fast.** Network calls time out after 5 seconds, and `--offline` skips them entirely.
- **Each check is one plain function** (`ProjectContext -> list[CheckResult]`) in `src/dr_preflight/checks/`, so adding one is a small, easy-to-review PR.

## Assumptions to verify against a live account

These come from public docs and SDK source (datarobot 3.21.0, datarobot-genai 0.34.3, December 2026). The tests use a fake DataRobot server and have not been run against a real one yet.

1. A key from one managed-cloud region gets **HTTP 401** from the other regions. The SDK's own error message treats 401 as "wrong token or endpoint".
2. `GET /api/v2/version/` with `Authorization: Token <key>` returns 200 for a valid key. This is the call `datarobot.Client()` makes on start-up.
3. One troubleshooting page mentions `initialize_authorization_context()`, but that function does not exist in current packages. The tool expects `resolve_authorization_context()` and flags the old name.

## Develop

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
pytest           # 31 tests, no network or DataRobot account needed
ruff check . && ruff format --check .
```

Try it on the broken example:

```bash
cp examples/broken-agent/.env.example examples/broken-agent/.env
dr-preflight examples/broken-agent --offline
```

## Roadmap

- v0.2: Pulumi login state (`pulumi whoami`), and scanned image-only PDFs that would give an empty vector database
- Port the most useful checks to the official `dr doctor` (Go) if the DataRobot CLI team wants them

## License

Apache-2.0
