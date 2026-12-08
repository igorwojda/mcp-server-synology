"""A DSM failure must reach the client as an error, not as a success.

DSM reports most failures as HTTP 200 with `{"success": false, ...}`. The
health, NFS, Container Manager and user-management modules pass that dict
back, and their handlers used to return it as ordinary content. The body
still said `success: false`, but the MCP `isError` flag was false, so a client
or agent that keys on the flag read a refused delete or a failed permission
change as done. The iSCSI and reverse-proxy handlers already route through
`_emit`, which raises ToolFailureError so the flag is set; these tests hold
the other four modules to the same rule.

No live NAS required: each module is replaced by a stub whose every method
returns a DSM failure.
"""

import asyncio
from unittest.mock import MagicMock, patch

import pytest
from mcp import Client

FAILURE = {"success": False, "error": {"code": 105, "message": "permission denied"}}

HEALTH_TOOLS = [
    "system_info",
    "system_utilization",
    "disk_list",
    "disk_smart",
    "volume_list",
    "storage_pool_list",
    "network_status",
    "ups_status",
    "package_list",
    "system_log",
]

NFS_TOOLS = [
    "nfs_status",
    "nfs_set",
    "nfs_share_list",
    "nfs_share_permission_set",
    "share_create",
]

CONTAINER_TOOLS = [
    "container_list",
    "container_health_summary",
    "container_disk_usage",
    "container_get",
    "container_start",
    "container_stop",
    "container_restart",
    "container_delete",
    "container_logs",
    "container_resource",
    "container_project_list",
    "container_project_get",
    "container_project_create",
    "container_project_update",
    "container_project_start",
    "container_project_stop",
    "container_project_restart",
    "container_project_build",
    "container_project_clean",
    "container_project_delete",
    "container_image_list",
    "container_image_get",
    "container_image_delete",
    "container_image_pull",
    "container_image_prune_preview",
    "container_image_prune",
    "container_registry_list",
    "container_registry_search",
    "container_registry_tags",
    "container_network_list",
    "container_network_get",
    "container_network_create",
    "container_network_delete",
]

USER_TOOLS = [
    "user_list",
    "user_get",
    "user_create",
    "user_update",
    "user_delete",
    "group_list",
    "group_member_list",
    "group_member_add",
    "group_member_remove",
    "user_share_permission_get",
    "user_share_permission_set",
]

GETTERS = {
    "_get_health": HEALTH_TOOLS,
    "_get_nfs": NFS_TOOLS,
    "_get_container": CONTAINER_TOOLS,
    "_get_usermgr": USER_TOOLS,
}

CASES = [(getter, name) for getter, names in GETTERS.items() for name in names]

_DUMMY = {"string": "x", "integer": 1, "number": 1, "boolean": True, "array": ["x"], "object": {}}


def _arguments(tool):
    """The smallest argument set that satisfies the tool's required fields."""
    schema = tool.input_schema or {}
    properties = schema.get("properties", {})
    arguments = {}
    for name in schema.get("required", []):
        prop = properties.get(name, {})
        if "enum" in prop:
            arguments[name] = prop["enum"][0]
        elif prop.get("type") == "array" and prop.get("items", {}).get("type") == "object":
            arguments[name] = [{"name": "x"}]
        else:
            arguments[name] = _DUMMY[prop.get("type", "string")]
    return arguments


def _server(monkeypatch):
    from mcp_server import SynologyMCPServer

    return SynologyMCPServer()


def _call(server, getter, name):
    tool, _ = server._tool_registry[name]
    module = _AlwaysFails()
    with (
        patch.object(server, getter, return_value=module),
        patch.object(server, "_get_base_url", return_value="https://nas:5001"),
    ):

        async def run():
            async with Client(server.server) as client:
                return await client.call_tool(name, _arguments(tool))

        return asyncio.run(run())


class _AlwaysFails:
    """A stand-in module: every method returns a DSM failure."""

    def __getattr__(self, attr):
        def method(*args, **kwargs):
            return dict(FAILURE)

        return method


def test_every_case_is_a_registered_tool(monkeypatch):
    registered = set(_server(monkeypatch)._tool_registry)
    assert {name for _, name in CASES} - registered == set()


@pytest.mark.parametrize("getter,name", CASES, ids=[name for _, name in CASES])
def test_dsm_failure_sets_is_error(monkeypatch, getter, name):
    result = _call(_server(monkeypatch), getter, name)
    assert result.is_error is True, result.content[0].text
    assert '"success": false' in result.content[0].text


def test_success_still_returns_normally(monkeypatch):
    server = _server(monkeypatch)
    module = MagicMock()
    module.list_users.return_value = {"success": True, "data": {"users": []}}
    with (
        patch.object(server, "_get_usermgr", return_value=module),
        patch.object(server, "_get_base_url", return_value="https://nas:5001"),
    ):

        async def run():
            async with Client(server.server) as client:
                return await client.call_tool("user_list", {})

        result = asyncio.run(run())
    assert result.is_error is False
    assert '"success": true' in result.content[0].text
