from __future__ import annotations

import json

import pytest

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    tomllib = None

from harnesssync.mcp_sync import McpSourceError, build_mcp_outputs, load_mcp_source, validate_generated_mcp

WINDOWS_CMD = r"C:\Program Files\nodejs\node.exe"
WINDOWS_ARG = r"C:\repos\demo\file.txt"


def write_source(tmp_path, data):
    path = tmp_path / ".mcp.source.json"
    if isinstance(data, str):
        path.write_text(data, encoding="utf-8")
    else:
        path.write_text(json.dumps(data), encoding="utf-8")
    return path


def sample(tmp_path):
    return write_source(
        tmp_path,
        {
            "servers": {
                "filesystem": {
                    "transport": "stdio",
                    "command": WINDOWS_CMD,
                    "args": ["-y", "server-fs", WINDOWS_ARG],
                    "env": {"NODE_ENV": "production"},
                },
                "docs": {
                    "transport": "http",
                    "url": "https://example.com/mcp",
                    "headers": {"Authorization": "Bearer token"},
                },
            }
        },
    )


def test_load_sorts_servers_and_infers_transport(tmp_path):
    path = write_source(
        tmp_path,
        {"servers": {"zeta": {"url": "https://z.example.com"}, "alpha": {"command": "echo"}}},
    )
    servers = load_mcp_source(path)
    assert list(servers) == ["alpha", "zeta"]
    assert servers["alpha"].transport == "stdio"
    assert servers["zeta"].transport == "http"


def test_outputs_for_all_four_clients(tmp_path):
    servers = load_mcp_source(sample(tmp_path))
    outputs = build_mcp_outputs(servers, ["claude", "cursor", "codex", "opencode"])

    claude = json.loads(outputs["claude"])
    assert claude["mcpServers"]["filesystem"] == {
        "command": WINDOWS_CMD,
        "args": ["-y", "server-fs", WINDOWS_ARG],
        "env": {"NODE_ENV": "production"},
    }
    assert claude["mcpServers"]["docs"] == {
        "type": "http",
        "url": "https://example.com/mcp",
        "headers": {"Authorization": "Bearer token"},
    }

    cursor = json.loads(outputs["cursor"])
    assert cursor == claude

    opencode = json.loads(outputs["opencode"])
    assert opencode["mcp"]["filesystem"] == {
        "type": "local",
        "command": [WINDOWS_CMD, "-y", "server-fs", WINDOWS_ARG],
        "environment": {"NODE_ENV": "production"},
    }
    assert opencode["mcp"]["docs"]["type"] == "remote"
    assert opencode["mcp"]["docs"]["enabled"] is True

    for target, content in outputs.items():
        validate_generated_mcp(content, target)  # must not raise


def test_windows_paths_escape_and_round_trip(tmp_path):
    servers = load_mcp_source(sample(tmp_path))
    outputs = build_mcp_outputs(servers, ["claude", "codex"])

    # JSON: backslashes are escaped on disk and decode back to the exact value.
    assert r"C:\\Program Files\\nodejs\\node.exe" in outputs["claude"]
    assert json.loads(outputs["claude"])["mcpServers"]["filesystem"]["command"] == WINDOWS_CMD

    # TOML: same escaping discipline.
    assert r"C:\\Program Files\\nodejs\\node.exe" in outputs["codex"]
    if tomllib is not None:
        parsed = tomllib.loads(outputs["codex"])
        assert parsed["mcp_servers"]["filesystem"]["command"] == WINDOWS_CMD
        assert parsed["mcp_servers"]["filesystem"]["args"][-1] == WINDOWS_ARG
        assert parsed["mcp_servers"]["docs"]["url"] == "https://example.com/mcp"


def test_toml_escapes_quotes_in_values(tmp_path):
    path = write_source(tmp_path, {"servers": {"s": {"command": "echo", "args": ['say "hi"']}}})
    servers = load_mcp_source(path)
    codex = build_mcp_outputs(servers, ["codex"])["codex"]
    assert r'"say \"hi\""' in codex
    if tomllib is not None:
        assert tomllib.loads(codex)["mcp_servers"]["s"]["args"] == ['say "hi"']


@pytest.mark.parametrize(
    "entry",
    [
        {"transport": "stdio"},  # missing command
        {"transport": "http", "url": "ftp://example.com"},  # bad scheme
        {"transport": "http"},  # missing url
        {"transport": "carrier-pigeon", "command": "x"},  # bad transport
        {"command": "x", "bogus": 1},  # unknown key
        {"command": "x", "args": "-y"},  # args not a list
        {"command": "x", "env": {"1BAD": "v"}},  # bad env key
        {"command": "x", "url": "https://example.com"},  # stdio + url conflict
        {"url": "https://example.com", "headers": {"Bad:Header": "v"}},  # bad header name
    ],
)
def test_invalid_server_definitions_are_rejected(tmp_path, entry):
    path = write_source(tmp_path, {"servers": {"srv": entry}})
    with pytest.raises(McpSourceError):
        load_mcp_source(path)


def test_invalid_server_name_is_rejected(tmp_path):
    path = write_source(tmp_path, {"servers": {"bad name!": {"command": "x"}}})
    with pytest.raises(McpSourceError, match="invalid server name"):
        load_mcp_source(path)


def test_duplicate_json_keys_are_rejected(tmp_path):
    path = write_source(tmp_path, '{"servers": {"a": {"command": "x"}, "a": {"command": "y"}}}')
    with pytest.raises(ValueError, match="duplicate JSON key"):
        load_mcp_source(path)


def test_opencode_merge_preserves_existing_top_level_keys(tmp_path):
    servers = load_mcp_source(sample(tmp_path))
    existing = json.dumps({"$schema": "https://opencode.ai/config.json", "theme": "dark"})
    outputs = build_mcp_outputs(servers, ["opencode"], existing_opencode_text=existing)
    merged = json.loads(outputs["opencode"])
    assert merged["$schema"] == "https://opencode.ai/config.json"
    assert merged["theme"] == "dark"
    assert set(merged["mcp"]) == {"docs", "filesystem"}


def test_empty_servers_emit_valid_empty_configs():
    outputs = build_mcp_outputs({}, ["claude", "codex", "opencode"])
    assert json.loads(outputs["claude"]) == {"mcpServers": {}}
    assert json.loads(outputs["opencode"]) == {"mcp": {}}
    assert "mcp_servers" not in outputs["codex"]
    for target, content in outputs.items():
        validate_generated_mcp(content, target)
