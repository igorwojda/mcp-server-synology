"""Every argument a handler reads is declared, and every call is validated.

Dispatch refuses undeclared arguments and schema violations for every tool, so
a handler that reads an argument its schema does not declare has a feature no
client can reach. The reverse failure is worse: before validation, an argument
the schema typed as boolean arrived as the string "false", which is truthy, and
DSM received `overwrite=true` / `force=true` while the confirmation form showed
"false".
"""

import asyncio
import sys
from pathlib import Path
from unittest.mock import MagicMock

import jsonschema
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import mcp_server  # noqa: E402
from mcp_server import SynologyMCPServer, ToolFailureError  # noqa: E402

BASE_URL = "https://nas.example:5001"
_FACTORIES = (
    "_get_filestation", "_get_downloadstation", "_get_health", "_get_container",
    "_get_nfs", "_get_reverse_proxy", "_get_iscsi", "_get_update",
    "_get_security", "_get_usermgr",
)


class RecordingArguments(dict):
    """Arguments that remember every key a handler asks for."""

    def __init__(self):
        super().__init__()
        self.seen = set()

    def __getitem__(self, key):
        self.seen.add(key)
        return super().__getitem__(key) if dict.__contains__(self, key) else "x"

    def get(self, key, default=None):
        self.seen.add(key)
        return super().get(key, default)

    def __contains__(self, key):
        self.seen.add(key)
        return dict.__contains__(self, key)


@pytest.fixture
def server(monkeypatch):
    srv = SynologyMCPServer()
    srv.sessions = {BASE_URL: "sid"}

    # The stand-ins read the targeting keys the way the real resolvers do, so
    # a tool that resolves a NAS must declare `nas_name` and `base_url`.
    def pick(arguments, allow_login=True):
        arguments.get("nas_name")
        arguments.get("base_url")
        return BASE_URL

    async def resolve(arguments):
        return pick(arguments)

    monkeypatch.setattr(srv, "_base_url_for", resolve)
    monkeypatch.setattr(srv, "_resolve_base_url", resolve)
    monkeypatch.setattr(srv, "_get_base_url", pick)
    for factory in _FACTORIES:
        monkeypatch.setattr(srv, factory, lambda base_url: MagicMock())
    monkeypatch.setattr(
        srv, "_admit_write_args",
        lambda tool, arguments, base_url: MagicMock(__getitem__=lambda self, key: "/share/x"),
    )

    async def to_thread(fn, *args, **kwargs):
        return {"success": True, "data": {}}

    monkeypatch.setattr(mcp_server.asyncio, "to_thread", to_thread)
    return srv


def test_every_argument_a_handler_reads_is_declared(server):
    undeclared = {}
    for name, (tool, handler) in server._tool_registry.items():
        declared = set((tool.input_schema or {}).get("properties", {}))
        arguments = RecordingArguments()
        try:
            asyncio.run(handler(arguments))
        except Exception:
            pass  # only the keys read before any failure matter here
        extra = arguments.seen - declared
        if extra:
            undeclared[name] = sorted(extra)
    assert undeclared == {}


def test_every_schema_is_valid_json_schema(server):
    invalid = {}
    for name, (tool, _) in server._tool_registry.items():
        try:
            jsonschema.Draft202012Validator.check_schema(tool.input_schema)
        except jsonschema.SchemaError as exc:
            invalid[name] = exc.message
    assert invalid == {}


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("archive_extract", {"file_path": "/a/x.zip", "dest_folder_path": "/a", "overwrite": "false"}),
        ("container_delete", {"name": "web", "force": "false"}),
        ("file_list", {"path": "/a", "limit": "10"}),
        ("file_delete", {}),
    ],
)
def test_schema_violations_are_refused_before_anything_runs(server, tool, arguments):
    async def must_not_run(arguments):
        raise AssertionError("handler reached")

    spec, _ = server._tool_registry[tool]
    server._tool_registry[tool] = (spec, must_not_run)
    with pytest.raises(ToolFailureError) as caught:
        asyncio.run(server._dispatch_tool(tool, arguments))
    error = caught.value.payload["error"]
    assert error["code"] == "invalid_argument"
    assert tool in error["message"]
