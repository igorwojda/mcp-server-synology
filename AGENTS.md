# AGENTS.md

Guidance for coding agents working on this repository. User docs are in [README.md](README.md); the agent skill for *using* the server is in [skills/synology-nas/](skills/synology-nas/).

## Commands

```bash
uv venv && uv pip install -e ".[test]"      # or: pip install -e ".[test]"
pytest -m "not real_nas and not destructive" # unit tests, what CI runs
ruff check src/ tests/                       # CI pins ruff 0.16.9
mypy src/                                    # CI pins mypy 2.4.1
```

Tests never need a NAS. Anything that talks to a real one is marked `real_nas` or `destructive` and is skipped without credentials.

## Adding or changing a tool

A tool is one `ToolSpec` in `src/tools/<domain>.py`. It holds everything clients see:

1. `name`: `<object>_<verb>` in snake_case, grouped by area (`file_move`, `container_project_start`, `iscsi_target_map_luns`, `user_share_permission_set`). No `synology_` prefix: clients already namespace tools by server. Renaming a shipped tool breaks client allow-lists and the skill, so it needs a CHANGELOG entry under **Breaking**.
2. `title`: short human-readable name ("Start Container"). Required; titles are unique.
3. `description`: what it does, when to use it instead of a sibling tool, and which tool produces its inputs ("task ids from download_task_list"). Name only behaviour the code guarantees.
4. `schema`: every argument the handler reads, and nothing it ignores. Use `nas_props` / `nas_required` from `tools/_common.py` for the `nas_name` / `base_url` pair.
5. `annotations`: exactly one of `READ_ONLY`, `ADDITIVE`, `DESTRUCTIVE`. It drives tool profiles, the confirmation gate and the audit pre-flight, not just client hints. Anything that grants access or weakens security (a new account, group membership, a published service, an iSCSI mapping, a block exemption) is `DESTRUCTIVE`, so the user approves it.
6. `idempotent=True` on writes where repeating the call changes nothing more. `open_world=True` only when the NAS reaches the internet.
7. `handler`: a `_handle_*` method name on `SynologyMCPServer`.

Then:

- Add the name to the matching set in `tests/test_tool_safety.py`; that test fails for an unclassified tool.
- For a `DESTRUCTIVE` tool, add a one-line consequence to `_CONSEQUENCES` in `src/mcp_server.py`. The confirmation form shows it to the user, and `tests/test_confirmation_flow.py` fails without it.
- If it is open-world, add it to `OPEN_WORLD` in `tests/test_tool_metadata.py`.
- Add it to [docs/tools.md](docs/tools.md) (a section per domain), and update the tool counts in the README's "What it can do" table and the domain table in [docs/safety.md](docs/safety.md).
- Add a CHANGELOG entry under `## [Unreleased]`.

## Rules the server relies on

- Handlers return a `dict` (the result object). `src/tool_result.py` turns it into `structuredContent` plus fenced JSON text; lists come back under `items`. Return `TextResult` only when the text channel should differ from the JSON (file contents).
- Tool failures raise `tool_failure(code, message)` so the result carries `isError: true` and the body `{"success": false, "error": {"code", "message"}}`. Do not return an error as normal content.
- NAS-sourced text in the text channel is wrapped in the untrusted-data fence by `tool_result.success_result`. Do not build a `CallToolResult` anywhere else.
- Server-wide guidance for the model lives in `SERVER_INSTRUCTIONS` in `src/mcp_server.py`. Update it when a change affects how tools fit together; keep it short.
- Configuration is `~/.config/synology-mcp/settings.json`. `.env` is legacy.
- Protocol: MCP `2026-07-28` (no `initialize` handshake; `server/discover`; per-request `_meta`), served by the `mcp` SDK (>=2.3) over stdio and Streamable HTTP. Handshake-era clients (2025-11-25 and earlier) still work through the SDK fallback. Confirmation uses `InputRequiredResult`. The Xiaozhi bridge speaks Xiaozhi's own 2024-11-05 dialect.
- Handlers are constructor callbacks on the low-level `Server` (no decorators).
- Dispatch validates every call against the tool's schema (JSON Schema 2020-12) and refuses undeclared arguments, before the handler runs. `tests/test_argument_contract.py` fails when a handler reads an argument its schema does not declare.
- Handlers run on the event loop: every blocking DSM call goes through `await asyncio.to_thread(...)`, and the NAS is resolved with `await self._base_url_for(arguments)`.
- Do not stop a long DSM task that changes data (copy, move, delete, extract, compress) when the wait runs out or a poll fails: raise `TaskStillRunningError` so the agent checks instead of retrying. `_run_task(..., writes=True)` does this.
