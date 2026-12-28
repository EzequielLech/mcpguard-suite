from __future__ import annotations

import base64
import json
import time

from mcp_oauth_doctor.fixer import apply_fixes
from mcp_oauth_doctor.scanner import _display_path, scan_configs

NOW = int(time.time())


def b64(obj) -> str:
    raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


TOKEN = f"{b64({'alg': 'none'})}.{b64({'exp': NOW - 3600})}.sigsecret"


def _fix(tmp_path, path, dry_run=False):
    report = scan_configs([path])
    result = apply_fixes(report.findings, config_paths={_display_path(path): path}, dry_run=dry_run)
    return report, result


def test_json_fix_strips_trailing_slash_preserves_neighbors_and_backs_up(tmp_path):
    original = {
        "mcpServers": {
            "api": {
                "url": "https://api.example.com/mcp",
                "oauth": {"resource": "https://api.example.com/", "scopes": ["read"]},
                "headers": {"Authorization": f"Bearer {TOKEN}"},
                "env": {"KEEP_ME": "yes"},
            }
        }
    }
    path = tmp_path / ".mcp.json"
    path.write_text(json.dumps(original, indent=4), encoding="utf-8")
    original_bytes = path.read_bytes()

    _report, result = _fix(tmp_path, path)
    assert len(result.records) == 1
    assert result.records[0].applied is True
    assert TOKEN not in str(result.records)

    fixed = json.loads(path.read_text(encoding="utf-8"))
    assert fixed["mcpServers"]["api"]["oauth"]["resource"] == "https://api.example.com"
    assert fixed["mcpServers"]["api"]["oauth"]["scopes"] == ["read"]
    assert fixed["mcpServers"]["api"]["headers"]["Authorization"] == f"Bearer {TOKEN}"  # untouched
    assert fixed["mcpServers"]["api"]["env"] == {"KEEP_ME": "yes"}

    backup = tmp_path / ".mcp.json.bak"
    assert result.backups == [backup]
    assert backup.read_bytes() == original_bytes

    rescan = scan_configs([path])
    assert "RESOURCE_TRAILING_SLASH" not in [f.code for f in rescan.findings]


def test_dry_run_writes_nothing(tmp_path):
    path = tmp_path / ".mcp.json"
    path.write_text(json.dumps({"mcpServers": {"api": {"url": "https://x.example.com", "resource": "https://x.example.com/"}}}), encoding="utf-8")
    before = path.read_bytes()
    _report, result = _fix(tmp_path, path, dry_run=True)
    assert result.records[0].applied is False
    assert result.backups == []
    assert path.read_bytes() == before
    assert not (tmp_path / ".mcp.json.bak").exists()


def test_toml_fix_rewrites_only_the_resource_value(tmp_path):
    path = tmp_path / "config.toml"
    original_text = (
        "# my codex config\n"
        "[mcp_servers.api]\n"
        'url = "https://api.example.com/mcp"\n'
        'command = "npx"\n'
        "\n"
        "[mcp_servers.api.oauth]\n"
        'resource = "https://api.example.com/"  # Entra rejects this slash\n'
        'clientId = "abc"\n'
    )
    path.write_text(original_text, encoding="utf-8")

    _report, result = _fix(tmp_path, path)
    assert len(result.records) == 1
    fixed = path.read_text(encoding="utf-8")
    assert 'resource = "https://api.example.com"' in fixed
    assert "# Entra rejects this slash" in fixed  # comment preserved
    assert "# my codex config" in fixed
    assert 'clientId = "abc"' in fixed
    assert (tmp_path / "config.toml.bak").read_text(encoding="utf-8") == original_text
    rescan = scan_configs([path])
    assert "RESOURCE_TRAILING_SLASH" not in [f.code for f in rescan.findings]
