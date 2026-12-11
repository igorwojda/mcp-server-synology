"""The one place a tool outcome becomes an MCP `CallToolResult`.

Every tool result is a JSON object, delivered twice:

- `structuredContent`: the object itself, for clients and code that parse it,
  led by an `untrusted_data_notice` key: some clients give the model only
  this side, never the fenced text.
- `content`: the same object as JSON text. On success that text is wrapped in
  the untrusted-data fence (`tool_safety.fence`), because NAS-sourced strings
  (file names, file contents, logs) reach the model through it.

Failures use the same shape with `isError: true` and the body
`{"success": false, "error": {"code": ..., "message": ...}}`, unfenced: the
server wrote the message, not the NAS.

No tool declares an `outputSchema`. DSM payloads differ per API and per DSM
version, so the only schema that would hold for every tool is "an object",
and repeating that on 100+ tools costs every client tokens in `tools/list`
without telling the model anything.

Both the stdio/HTTP server and the Xiaozhi bridge render through here, so the
transports cannot drift apart.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Union

import mcp.types as types

from tool_safety import UNTRUSTED_NOTICE, UNTRUSTED_NOTICE_KEY, fence
from utils.synology_api import scrub_secrets


@dataclass(frozen=True)
class TextResult:
    """A result whose text channel is not its JSON.

    For a text file the model should read the file as written, not as a JSON
    string full of escaped newlines; the structured side still carries it.
    """

    payload: dict
    text: str


#: What a handler may return: the result object (preferred), a TextResult, or
#: content items, whose single JSON text is lifted into the object.
ToolOutput = Union[dict, TextResult, list]


def _to_json(payload: dict) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False, default=str)


def _as_object(value: Any) -> dict:
    """Any JSON value as a result object: lists become `items`."""
    if isinstance(value, dict):
        return value
    if isinstance(value, list):
        return {"success": True, "items": value}
    return {"success": True, "result": value}


def payload_of(outcome: ToolOutput) -> tuple[dict, str, list]:
    """Split a handler outcome into result object, text channel and extra content.

    A list holding exactly one JSON text item is that JSON. Any other text is
    kept under `text`, so the structured side is always an object. Non-text
    items (images, embedded resources) pass through as extra content.
    """
    if isinstance(outcome, TextResult):
        return outcome.payload, outcome.text, []
    if isinstance(outcome, dict):
        return outcome, _to_json(outcome), []
    texts = [item.text for item in outcome if isinstance(item, types.TextContent)]
    extras = [item for item in outcome if not isinstance(item, types.TextContent)]
    if len(texts) == 1:
        try:
            payload = _as_object(json.loads(texts[0]))
        except ValueError:
            pass
        else:
            return payload, _to_json(payload), extras
    payload = {"success": True, "text": "\n".join(texts)}
    return payload, payload["text"], extras


def success_result(outcome: ToolOutput) -> types.CallToolResult:
    payload, text, extras = payload_of(outcome)
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=fence(text)), *extras],
        # The notice leads the object: a client that shows the model only
        # structuredContent skips the fence on the text channel.
        structured_content={UNTRUSTED_NOTICE_KEY: UNTRUSTED_NOTICE, **payload},
    )


def _scrubbed(value: Any) -> Any:
    """`value` with every string run through `scrub_secrets`.

    A failure body is built from exception text, and a request library's
    exception carries the request URL -- with the live `_sid` in its query
    string when File Station or Download Station could not reach the NAS.
    Scrubbing here, the one place every failure is rendered for both
    transports, covers clients that never route through `SynologyAPIClient`.
    """
    if isinstance(value, str):
        return scrub_secrets(value)
    if isinstance(value, dict):
        return {key: _scrubbed(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_scrubbed(item) for item in value]
    return value


def failure_result(payload: dict) -> types.CallToolResult:
    payload = _scrubbed(payload)
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=_to_json(payload))],
        structured_content=payload,
        is_error=True,
    )


#: Exception types whose meaning an agent can act on, and the code it gets.
#: Everything else is `internal_error`. An exception class may also carry its
#: own `code` attribute (e.g. `TaskStillRunningError`).
_EXCEPTION_CODES: tuple[tuple[type[BaseException], str], ...] = (
    # Before ValueError, which it subclasses: a reply that is not JSON is the
    # NAS's (or a proxy's) fault, not the caller's, and may arrive mid-task.
    (json.JSONDecodeError, "invalid_response"),
    (FileExistsError, "already_exists"),
    (FileNotFoundError, "not_found"),
    (PermissionError, "permission_denied"),
    (TimeoutError, "timeout"),
    (ValueError, "invalid_argument"),
)


def exception_result(tool: str, exc: BaseException) -> types.CallToolResult:
    """An unexpected exception, in the same failure shape as a refusal."""
    code = getattr(exc, "code", None)
    if not isinstance(code, str):
        code = next(
            (name for kind, name in _EXCEPTION_CODES if isinstance(exc, kind)),
            "internal_error",
        )
    return failure_result(
        {
            "success": False,
            "error": {"code": code, "message": f"Error executing {tool}: {exc!s}"},
        }
    )


def wire(result: types.CallToolResult) -> dict[str, Any]:
    """The result as JSON-RPC sends it (camelCase, no nulls)."""
    return result.model_dump(by_alias=True, exclude_none=True, mode="json")
