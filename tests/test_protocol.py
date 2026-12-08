"""The server speaks MCP 2026-07-28: no handshake, discover, structured results.

Runs the official SDK client against the server in-process, the same code
path stdio and Streamable HTTP use for modern requests.
"""

import asyncio
import sys
from pathlib import Path

import pytest
from mcp import Client

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config import config  # noqa: E402
from mcp_server import SynologyMCPServer  # noqa: E402

MODERN = "2026-07-28"


@pytest.fixture
def server(monkeypatch):
    monkeypatch.setattr(config, "tool_profile", "full")
    monkeypatch.setattr(config, "has_synology_credentials", lambda: False)
    return SynologyMCPServer().server


def run(coro):
    return asyncio.run(coro)


@pytest.mark.parametrize("mode", ["auto", MODERN])
def test_modern_client_lists_titled_tools(server, mode):
    async def go():
        async with Client(server, mode=mode) as client:
            assert client.protocol_version == MODERN
            return (await client.list_tools()).tools

    tools = run(go())
    assert tools
    assert all(tool.title for tool in tools)
    assert all(not tool.name.startswith("synology_") for tool in tools)


def test_modern_call_returns_structured_content(server):
    async def go():
        async with Client(server, mode=MODERN) as client:
            return await client.call_tool("session_status", {})

    result = run(go())
    assert result.is_error is False
    assert result.structured_content["success"] is True
    assert "sessions" in result.structured_content
    assert "<untrusted-data" in result.content[0].text


def test_modern_failure_is_structured(server):
    async def go():
        async with Client(server, mode=MODERN) as client:
            return await client.call_tool("no_such_tool", {})

    result = run(go())
    assert result.is_error is True
    assert result.structured_content["success"] is False
    assert result.structured_content["error"]["code"] == "unknown_tool"


def test_discover_advertises_instructions(server):
    async def go():
        async with Client(server, mode="auto") as client:
            return client.instructions, client.server_info

    instructions, info = run(go())
    assert instructions and "file_delete" in instructions
    assert info.title == "Synology NAS"
