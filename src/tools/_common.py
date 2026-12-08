"""Shared schema shapes and the one ToolSpec declaration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict

import mcp.types as types

from tool_safety import ADDITIVE, DESTRUCTIVE, READ_ONLY

T: Dict[str, Any] = {"type": "object", "properties": {}, "required": []}
TN: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "nas_name": {
            "type": "string",
            "description": "NAS identifier from settings.json (e.g. 'nas1', 'nas2')",
        },
        "base_url": {
            "type": "string",
            "description": "Synology NAS base URL (alternative to nas_name)",
        },
    },
    "required": [],
}


def nas_props(props: dict[str, Any]) -> dict[str, Any]:
    return {**TN, "properties": {**TN["properties"], **props}}


def nas_required(props: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {**TN, "properties": {**TN["properties"], **props}, "required": required}


@dataclass(frozen=True)
class ToolSpec:
    """One tool: everything a caller and the server need, in one place.

    `handler` is a method name on SynologyMCPServer (with optional
    `handler_kwargs` for the shared dispatchers) or a callable, which tests use
    to register a stub without building a bound method.

    `annotations` is one of the three shared safety buckets. The per-tool
    hints -- `title`, `idempotent` and `open_world` -- are merged into a copy
    of it at registration, so the buckets stay a closed vocabulary.
    `open_world` defaults to false: almost every tool talks only to the NAS;
    the few that make the NAS reach the internet say so.
    """

    name: str
    description: str
    schema: dict[str, Any]
    handler: str | Callable
    annotations: types.ToolAnnotations
    title: str = ""
    idempotent: bool | None = None
    open_world: bool = False
    handler_kwargs: dict[str, str] = field(default_factory=dict)

    def tool_annotations(self) -> types.ToolAnnotations:
        """The bucket plus this tool's own hints, as a fresh object."""
        update: dict[str, Any] = {"open_world_hint": self.open_world}
        if self.title:
            update["title"] = self.title
        # idempotentHint is meaningful only for writes (MCP spec).
        if self.idempotent is not None and not self.annotations.read_only_hint:
            update["idempotent_hint"] = self.idempotent
        return self.annotations.model_copy(update=update)


__all__ = [
    "ADDITIVE",
    "DESTRUCTIVE",
    "READ_ONLY",
    "T",
    "TN",
    "ToolSpec",
    "nas_props",
    "nas_required",
]
