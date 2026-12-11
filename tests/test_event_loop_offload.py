"""Handlers never run a DSM round trip on the event loop.

Over Streamable HTTP and the Xiaozhi bridge one process serves every client,
so a handler that calls DSM synchronously freezes all of them for as long as
the NAS takes to answer (a container stop is 15-22 s). Each test below makes
the DSM client slow and checks that the loop kept ticking meanwhile.
"""

import asyncio
import sys
import time
from pathlib import Path
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from mcp_server import SynologyMCPServer  # noqa: E402

BASE_URL = "https://nas.example:5001"
DELAY = 0.3


def slow(result):
    def call(*_args, **_kwargs):
        time.sleep(DELAY)
        return result

    return call


def make_server():
    srv = SynologyMCPServer.__new__(SynologyMCPServer)
    srv.sessions = {BASE_URL: "sid"}
    srv._get_base_url = lambda arguments, allow_login=True: BASE_URL
    return srv


async def loop_stayed_free(handler_call):
    """Run the handler while a ticker counts; a blocked loop starves the ticker."""
    ticks = 0
    done = asyncio.Event()

    async def ticker():
        nonlocal ticks
        while not done.is_set():
            ticks += 1
            await asyncio.sleep(0.01)

    task = asyncio.create_task(ticker())
    try:
        await handler_call
    finally:
        done.set()
        await task
    # DELAY / 0.01 is 30 ticks when the loop is free; a blocked loop gets ~1.
    return ticks >= 10


OK = {"success": True, "data": {}}


@pytest.mark.parametrize(
    ("getter", "method", "handler", "args"),
    [
        ("_get_container", "list_containers", "_handle_container_call", ({}, "list")),
        ("_get_container", "stop_container", "_handle_container_call", ({"name": "web"}, "stop")),
        ("_get_container", "get_project", "_handle_container_call", ({"name": "p"}, "project_get")),
        ("_get_health", "health_summary", "_handle_health_call", ({}, "health_summary")),
        ("_get_health", "system_log", "_handle_system_log", ({},)),
        ("_get_nfs", "nfs_status", "_handle_nfs_call", ({}, "nfs_status")),
        ("_get_usermgr", "list_users", "_handle_usermgr_call", ({}, "list_users")),
        ("_get_usermgr", "get_user", "_handle_usermgr_get_user", ({"name": "alice"},)),
        ("_get_downloadstation", "list_tasks", "_handle_ds_list_tasks", ({},)),
        ("_get_downloadstation", "pause_tasks", "_handle_ds_pause_tasks", ({"task_ids": ["t1"]},)),
    ],
)
def test_handler_offloads_dsm_call(getter, method, handler, args):
    srv = make_server()
    client = MagicMock()
    setattr(client, method, slow(OK))
    setattr(srv, getter, lambda base_url: client)

    async def run():
        return await loop_stayed_free(getattr(srv, handler)(*args))

    assert asyncio.run(run()), f"{handler} blocked the event loop"


def test_lazy_login_runs_again_after_logout():
    """A mapped nas_name whose session was logged out must log in again.

    `_get_base_url(allow_login=False)` still returns the mapped URL after
    `session_logout`, so the fast path used to skip the login and every later
    call failed with "No active session".
    """
    srv = SynologyMCPServer.__new__(SynologyMCPServer)
    srv._login_locks = {}
    srv.sessions = {}
    srv.nas_name_map = {"nas1": BASE_URL}
    logins = []

    def get_base_url(arguments, allow_login=True):
        if allow_login:
            logins.append(arguments["nas_name"])
            srv.sessions[BASE_URL] = "fresh"
        return BASE_URL

    srv._get_base_url = get_base_url
    assert asyncio.run(srv._resolve_base_url({"nas_name": "nas1"})) == BASE_URL
    assert logins == ["nas1"]
    # With the session back, the next call takes the fast path.
    assert asyncio.run(srv._resolve_base_url({"nas_name": "nas1"})) == BASE_URL
    assert logins == ["nas1"]
