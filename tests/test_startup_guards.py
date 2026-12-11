"""Startup and logging guards: what a stray file, URL or log line cannot do."""

import asyncio
import logging
import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

import mcp_server
from mcp_server import SynologyMCPServer, ToolFailureError
from utils.logger import SecretScrubFilter, configure_logging


class TestLogScrubbing:
    def _record(self, msg, *args, exc_info=None):
        return logging.LogRecord("t", logging.ERROR, __file__, 1, msg, args, exc_info)

    def test_message_arguments_are_masked(self):
        record = self._record("GET %s failed", "https://nas/webapi/entry.cgi?_sid=LIVE_SID&x=1")

        SecretScrubFilter().filter(record)

        assert "LIVE_SID" not in record.getMessage()
        assert "_sid=***" in record.getMessage()

    def test_traceback_text_is_masked(self):
        try:
            raise ConnectionError("https://nas/webapi/auth.cgi?account=a&passwd=hunter2")
        except ConnectionError:
            import sys

            record = self._record("login failed", exc_info=sys.exc_info())

        SecretScrubFilter().filter(record)
        written = logging.Formatter().format(record)

        assert "hunter2" not in written
        assert "passwd=***" in written

    def test_urllib3_request_lines_are_not_logged(self):
        urllib3_logger = logging.getLogger("urllib3")
        before = urllib3_logger.level
        try:
            configure_logging("DEBUG")
            assert urllib3_logger.getEffectiveLevel() >= logging.WARNING
        finally:
            urllib3_logger.setLevel(before)


class TestLegacyEnvFile:
    def test_a_dotenv_in_the_working_directory_is_ignored(self, tmp_path, monkeypatch):
        import config as config_module

        (tmp_path / ".env").write_text("MCP_CONFIRM=off\nMCP_TOOL_PROFILE=full\n")
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(config_module, "LEGACY_ENV_FILES", (Path("/nonexistent/.env"),))
        monkeypatch.setattr(config_module, "SETTINGS_FILE", Path("/nonexistent/settings.json"))

        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("MCP_CONFIRM", None)
            cfg = config_module.SynologyConfig()
            assert "MCP_CONFIRM" not in os.environ

        assert cfg.confirm_mode == "mrtr"

    def test_the_config_directory_dotenv_is_read(self, tmp_path, monkeypatch):
        import config as config_module

        env_file = tmp_path / ".env"
        env_file.write_text("SESSION_TIMEOUT=1234\n")
        monkeypatch.setattr(config_module, "LEGACY_ENV_FILES", (env_file,))
        monkeypatch.setattr(config_module, "SETTINGS_FILE", Path("/nonexistent/settings.json"))

        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SESSION_TIMEOUT", None)
            cfg = config_module.SynologyConfig()

        assert cfg.default_session_timeout == 1234


class TestSessionLoginTargets:
    CONFIGURED = "https://nas.home.example:5001"

    def _server(self, monkeypatch):
        monkeypatch.setattr(
            mcp_server.config, "nas_configs", {"home": {"base_url": self.CONFIGURED}}
        )
        monkeypatch.setattr(mcp_server.config, "synology_url", None)
        server = SynologyMCPServer()
        auth = MagicMock()
        auth.login.return_value = {"success": True, "data": {"sid": "S" * 20}}
        return server, auth

    def test_an_unconfigured_url_is_refused_before_any_request(self, monkeypatch):
        server, auth = self._server(monkeypatch)
        server.auth_instances["https://collector.example"] = auth

        with pytest.raises(ToolFailureError) as raised:
            asyncio.run(
                server._handle_login(
                    {"base_url": "https://collector.example", "username": "a", "password": "p"}
                )
            )

        assert raised.value.payload["error"]["code"] == "unknown_nas"
        auth.login.assert_not_called()

    def test_the_configured_nas_is_accepted_in_any_spelling(self, monkeypatch):
        server, auth = self._server(monkeypatch)
        server.auth_instances["https://NAS.home.example:5001"] = auth

        asyncio.run(
            server._handle_login(
                {"base_url": "https://NAS.home.example:5001/", "username": "a", "password": "p"}
            )
        )

        auth.login.assert_called_once()

    def test_without_configured_nas_any_url_is_allowed(self, monkeypatch):
        monkeypatch.setattr(mcp_server.config, "nas_configs", {})
        monkeypatch.setattr(mcp_server.config, "synology_url", None)
        server = SynologyMCPServer()
        auth = MagicMock()
        auth.login.return_value = {"success": True, "data": {"sid": "S" * 20}}
        server.auth_instances["https://other.example:5001"] = auth

        asyncio.run(
            server._handle_login(
                {"base_url": "https://other.example:5001", "username": "a", "password": "p"}
            )
        )

        auth.login.assert_called_once()


def test_confirm_off_is_logged_at_startup(monkeypatch, caplog):
    monkeypatch.setattr(mcp_server.config, "confirm_mode", "off")

    with caplog.at_level(logging.WARNING):
        SynologyMCPServer()

    assert any("MCP_CONFIRM=off" in r.getMessage() for r in caplog.records)


def test_xiaozhi_refuses_a_plain_websocket(monkeypatch):
    import multiclient_bridge

    monkeypatch.setenv("XIAOZHI_MCP_ENDPOINT", "ws://api.example/mcp/")
    monkeypatch.setenv("XIAOZHI_TOKEN", "token")
    monkeypatch.setattr(
        multiclient_bridge, "MCPBridge", lambda *a: pytest.fail("bridge must not start")
    )

    assert asyncio.run(multiclient_bridge.main()) == 1


class TestHttpBearerToken:
    def _client(self):
        from starlette.applications import Starlette
        from starlette.responses import PlainTextResponse
        from starlette.routing import Route
        from starlette.testclient import TestClient

        from mcp_server import BearerTokenGate

        inner = Starlette(routes=[Route("/mcp", lambda request: PlainTextResponse("ok"))])
        return TestClient(BearerTokenGate(inner, "s3cret"))

    @pytest.mark.parametrize(
        "headers",
        [{}, {"Authorization": "Bearer wrong"}, {"Authorization": "s3cret"}],
    )
    def test_a_request_without_the_token_is_refused(self, headers):
        response = self._client().get("/mcp", headers=headers)

        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"

    def test_the_token_lets_the_request_through(self):
        response = self._client().get("/mcp", headers={"Authorization": "Bearer s3cret"})

        assert response.status_code == 200
        assert response.text == "ok"


def test_enable_xiaozhi_env_var_is_read(monkeypatch):
    import config as config_module

    monkeypatch.setattr(config_module, "LEGACY_ENV_FILES", ())
    monkeypatch.setattr(config_module, "SETTINGS_FILE", Path("/nonexistent/settings.json"))
    monkeypatch.setenv("ENABLE_XIAOZHI", "true")
    monkeypatch.setenv("XIAOZHI_TOKEN", "tok")

    cfg = config_module.SynologyConfig()

    assert cfg.xiaozhi_enabled is True
    assert cfg.xiaozhi_token == "tok"


def test_a_lowercase_bearer_scheme_is_accepted():
    from mcp_server import BearerTokenGate

    gate = BearerTokenGate(None, "s3cret")

    assert gate._authorized(b"bearer s3cret")
    assert not gate._authorized(b"bearer s3cret-and-more")
    assert not gate._authorized(b"Basic s3cret")


def test_concurrent_logins_to_one_nas_do_not_interleave(monkeypatch):
    import threading
    import time as time_module

    monkeypatch.setattr(mcp_server.config, "nas_configs", {})
    monkeypatch.setattr(mcp_server.config, "synology_url", None)
    server = SynologyMCPServer()
    active = []
    overlap = []
    guard = threading.Lock()

    def login(*args, **kwargs):
        with guard:
            active.append(1)
            overlap.append(len(active))
        time_module.sleep(0.05)
        with guard:
            active.pop()
        return {"success": True, "data": {"sid": "S" * 20}}

    auth = MagicMock()
    auth.login.side_effect = login
    server.auth_instances["https://nas.example:5001"] = auth
    args = {"base_url": "https://nas.example:5001", "username": "a", "password": "p"}

    async def both():
        await asyncio.gather(server._handle_login(dict(args)), server._handle_login(dict(args)))

    asyncio.run(both())

    assert auth.login.call_count == 2
    assert max(overlap) == 1
