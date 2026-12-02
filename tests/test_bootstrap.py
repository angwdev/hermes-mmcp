"""bootstrap.desired_changes: env -> config patch."""

import importlib.util
from pathlib import Path

_p = Path(__file__).resolve().parents[1] / "rootfs/opt/hermes-mmcp/bootstrap.py"
_spec = importlib.util.spec_from_file_location("bootstrap", _p)
bootstrap = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bootstrap)
changes = bootstrap.desired_changes


def test_fresh_config_gets_server_and_plugin():
    patch, notes = changes({}, {"MMCP_URL": "http://mc:8765/mcp", "MMCP_TOKEN": "x"})
    assert patch["mcp_servers"]["mmcp"] == {"url": "http://mc:8765/mcp",
                                            "headers": {"Authorization": "Bearer ${MMCP_TOKEN}"}}
    assert patch["plugins"]["enabled"] == ["mmcp"]
    assert not any("MMCP_TOKEN is not set" in n for n in notes)


def test_up_to_date_config_is_untouched():
    raw = {"mcp_servers": {"mmcp": {"url": "http://mc:8765/mcp",
                                    "headers": {"Authorization": "Bearer ${MMCP_TOKEN}"}}},
           "plugins": {"enabled": ["mmcp"], "clone_timeout_seconds": 300}}
    patch, _ = changes(raw, {"MMCP_URL": "http://mc:8765/mcp", "MMCP_TOKEN": "x"})
    assert patch == {}


def test_custom_auth_header_is_kept_and_url_updated():
    raw = {"mcp_servers": {"mmcp": {"url": "http://old/mcp", "headers": {"Authorization": "Bearer ${OTHER}"},
                                    "timeout": 120}}}
    patch, _ = changes(raw, {"MMCP_URL": "http://new:8765/mcp"})
    e = patch["mcp_servers"]["mmcp"]
    assert e["url"] == "http://new:8765/mcp"
    assert e["headers"]["Authorization"] == "Bearer ${OTHER}"
    assert e["timeout"] == 120


def test_no_url_and_no_entry_only_notes():
    patch, notes = changes({}, {"HERMES_MMCP_PLUGIN": "false"})
    assert patch == {}
    assert any("MMCP_URL not set" in n for n in notes)


def test_disabled_plugin_stays_disabled():
    patch, notes = changes({"plugins": {"disabled": ["mmcp"]}}, {})
    assert "plugins" not in patch
    assert any("left disabled" in n for n in notes)


def test_plugins_section_keeps_other_keys():
    patch, _ = changes({"plugins": {"enabled": ["kanban"], "clone_timeout_seconds": 300}}, {})
    assert patch["plugins"] == {"enabled": ["kanban", "mmcp"], "clone_timeout_seconds": 300}


def test_api_toolsets():
    raw = {"platform_toolsets": {"cli": ["hermes-cli"]}}
    patch, _ = changes(raw, {"HERMES_API_TOOLSETS": "mmcp, mmcp_kit"})
    assert patch["platform_toolsets"] == {"cli": ["hermes-cli"], "api_server": ["mmcp", "mmcp_kit"]}
    raw2 = {"platform_toolsets": {"cli": ["hermes-cli"], "api_server": ["mmcp"]}}
    patch, _ = changes(raw2, {"HERMES_API_TOOLSETS": "default"})
    assert patch["platform_toolsets"] == {"cli": ["hermes-cli"]}
    patch, _ = changes(raw2, {})
    assert "platform_toolsets" not in patch


def test_timeout_and_server_name():
    patch, _ = changes({}, {"MMCP_URL": "http://mc/mcp", "MMCP_SERVER_NAME": "minecraft", "MMCP_TOOL_TIMEOUT": "180"})
    assert patch["mcp_servers"]["minecraft"]["timeout"] == 180


def test_token_note_respects_dotenv(tmp_path):
    env = {"MMCP_URL": "http://mc/mcp", "HERMES_HOME": str(tmp_path)}
    _, notes = changes({}, env)
    assert any("MMCP_TOKEN is not set" in n for n in notes)
    (tmp_path / ".env").write_text("OTHER=1\nMMCP_TOKEN=abc\n")
    _, notes = changes({}, env)
    assert not any("MMCP_TOKEN is not set" in n for n in notes)
    (tmp_path / ".env").write_text("MMCP_TOKEN=\n")
    _, notes = changes({}, env)
    assert any("MMCP_TOKEN is not set" in n for n in notes)
