"""What tools/list and initialize tell an agent beyond the safety buckets.

Titles, idempotent/open-world hints and the server instructions are how a
client picks the right tool without trial calls, so every tool must carry them
and they must not disturb the safety classification.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config import config  # noqa: E402
from mcp_server import SERVER_INSTRUCTIONS, SynologyMCPServer  # noqa: E402
from tools import ALL_TOOLS, LOGIN_TOOL, LOGOUT_TOOL  # noqa: E402

SPECS = (*ALL_TOOLS, LOGIN_TOOL, LOGOUT_TOOL)

# The NAS reaches the internet only for these: registries, download sources
# and Synology's update servers.
OPEN_WORLD = {
    "download_task_create",
    "container_image_pull",
    "container_registry_search",
    "container_registry_tags",
    "dsm_update_download",
}


@pytest.fixture
def server(monkeypatch):
    monkeypatch.setattr(config, "tool_profile", "full")
    monkeypatch.setattr(config, "has_synology_credentials", lambda: False)
    return SynologyMCPServer()


class TestSpecs:
    @pytest.mark.parametrize("spec", SPECS, ids=lambda s: s.name)
    def test_every_tool_has_a_title(self, spec):
        assert spec.title.strip(), spec.name
        assert spec.title != spec.name

    def test_titles_are_unique(self):
        titles = [spec.title for spec in SPECS]
        assert len(titles) == len(set(titles))

    @pytest.mark.parametrize("spec", SPECS, ids=lambda s: s.name)
    def test_idempotent_only_on_writes(self, spec):
        if spec.idempotent is not None:
            assert spec.annotations.read_only_hint is not True, spec.name

    def test_open_world_set(self):
        assert {spec.name for spec in SPECS if spec.open_world} == OPEN_WORLD


class TestToolsList:
    def test_title_and_hints_reach_the_wire(self, server):
        tools = {tool.name: tool for tool in server._get_tool_definitions()}
        assert tools["file_list"].title == "List Directory"
        assert tools["file_list"].annotations.title == "List Directory"
        assert tools["file_list"].annotations.open_world_hint is False
        assert tools["download_task_create"].annotations.open_world_hint is True
        assert tools["container_start"].annotations.idempotent_hint is True
        assert tools["file_delete"].annotations.idempotent_hint is None

    def test_merging_hints_keeps_the_safety_class(self, server):
        for spec in SPECS:
            if spec.name not in server._tool_registry:
                continue
            tool = server._tool_registry[spec.name][0]
            assert tool.annotations.read_only_hint == spec.annotations.read_only_hint
            assert tool.annotations.destructive_hint == spec.annotations.destructive_hint

    def test_shared_buckets_are_not_mutated(self, server):
        for spec in SPECS:
            assert spec.annotations.title is None
            assert spec.annotations.open_world_hint is None

    def test_wire_form_uses_camel_case(self, server):
        tool = server._tool_registry["container_start"][0]
        wire = tool.model_dump(by_alias=True, exclude_none=True)
        assert wire["title"] == "Start Container"
        assert wire["annotations"]["idempotentHint"] is True
        assert wire["annotations"]["openWorldHint"] is False


class TestInitialize:
    def test_instructions_are_advertised(self, server):
        options = server.server.create_initialization_options()
        assert options.instructions == SERVER_INSTRUCTIONS
        assert options.title == "Synology NAS"
        assert options.server_version == config.server_version

    @pytest.mark.parametrize(
        "tool",
        ["nas_list", "health_summary", "share_list", "session_status"],
    )
    def test_instructions_name_real_tools(self, tool):
        assert tool in SERVER_INSTRUCTIONS
        assert tool in {spec.name for spec in SPECS}


class TestSchemasMatchHandlers:
    def test_registry_tags_paginates_instead_of_taking_a_tag(self):
        spec = next(s for s in ALL_TOOLS if s.name == "container_registry_tags")
        props = spec.schema["properties"]
        assert "tag" not in props
        assert {"offset", "limit"} <= set(props)

    def test_image_list_paginates(self):
        spec = next(s for s in ALL_TOOLS if s.name == "container_image_list")
        assert {"offset", "limit"} <= set(spec.schema["properties"])
