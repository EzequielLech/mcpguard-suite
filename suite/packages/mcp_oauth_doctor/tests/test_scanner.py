from __future__ import annotations

import base64
import json
import time

from mcp_oauth_doctor.scanner import scan_configs

NOW = int(time.time())
SIG = "supersignature123"


def b64(obj) -> str:
    raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def jwt(payload, sig=SIG) -> str:
    return f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64(payload)}.{sig}"


def expired_token():
    return jwt({"sub": "user-1", "exp": NOW - 86400})


def write_json(tmp_path, name, data):
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


def codes(report):
    return [f.code for f in report.findings]


def test_trailing_slash_resource_is_detected_and_fixable(tmp_path):
    path = write_json(tmp_path, ".mcp.json", {"mcpServers": {"api": {
        "url": "https://api.example.com/mcp",
        "oauth": {"resource": "https://api.example.com/"},
    }}})
    report = scan_configs([path])
    finding = next(f for f in report.findings if f.code == "RESOURCE_TRAILING_SLASH")
    assert finding.severity == "warn"
    assert finding.fixable is True
    assert finding.fix_value == "https://api.example.com"
    assert finding.server_name == "api"


def test_expired_jwt_in_authorization_header_is_redacted(tmp_path):
    token = expired_token()
    path = write_json(tmp_path, ".mcp.json", {"mcpServers": {"api": {
        "url": "https://api.example.com/mcp",
        "headers": {"Authorization": f"Bearer {token}"},
    }}})
    report = scan_configs([path])
    finding = next(f for f in report.findings if f.code == "JWT_EXPIRED")
    assert finding.severity == "error"
    assert "len=" in finding.message
    assert token not in finding.message
    assert SIG not in finding.message
    assert token.split(".")[1] not in finding.message


def test_expiring_soon_and_valid_jwts(tmp_path):
    soon = jwt({"exp": NOW + 3600})
    valid = jwt({"exp": NOW + 365 * 86400})
    path = write_json(tmp_path, ".mcp.json", {"mcpServers": {
        "soon": {"url": "https://soon.example.com", "headers": {"Authorization": f"Bearer {soon}"}},
        "valid": {"url": "https://valid.example.com", "headers": {"Authorization": f"Bearer {valid}"}},
    }})
    report = scan_configs([path])
    assert codes(report).count("JWT_EXPIRING_SOON") == 1
    assert "JWT_EXPIRED" not in codes(report)
    soon_finding = next(f for f in report.findings if f.code == "JWT_EXPIRING_SOON")
    assert soon_finding.server_name == "soon"


def test_malformed_jwt_and_missing_exp(tmp_path):
    path = write_json(tmp_path, ".mcp.json", {"mcpServers": {
        "bad": {"url": "https://bad.example.com", "headers": {"Authorization": "Bearer aaa.bbb.ccc"}},
        "noexp": {"url": "https://noexp.example.com", "headers": {"Authorization": f"Bearer {jwt({'sub': 'x'})}"}},
    }})
    report = scan_configs([path])
    assert "JWT_MALFORMED" in codes(report)
    assert "JWT_NO_EXPIRY" in codes(report)
    assert "aaa.bbb.ccc" not in json.dumps(report.to_dict())


def test_audience_mismatch_against_resource(tmp_path):
    token = jwt({"exp": NOW + 365 * 86400, "aud": "https://other.example.com"})
    path = write_json(tmp_path, ".mcp.json", {"mcpServers": {"api": {
        "url": "https://api.example.com/mcp",
        "resource": "https://api.example.com",
        "headers": {"Authorization": f"Bearer {token}"},
    }}})
    report = scan_configs([path])
    assert "TOKEN_AUDIENCE_MISMATCH" in codes(report)


def test_oauth_without_refresh_token_warns_and_refresh_in_config_is_redacted(tmp_path):
    path = write_json(tmp_path, ".mcp.json", {"mcpServers": {
        "norefresh": {"url": "https://a.example.com/mcp", "oauth": {"resource": "https://a.example.com"}},
        "withrefresh": {"url": "https://b.example.com/mcp",
                        "oauth": {"resource": "https://b.example.com"},
                        "refresh_token": "refresh-secret-value"},
    }})
    report = scan_configs([path])
    finding = next(f for f in report.findings if f.code == "OAUTH_NO_REFRESH_TOKEN")
    assert finding.server_name == "norefresh"
    assert "REFRESH_TOKEN_IN_CONFIG" in codes(report)
    assert "refresh-secret-value" not in json.dumps(report.to_dict())


def test_opaque_access_token_expiry_unknown(tmp_path):
    path = write_json(tmp_path, ".mcp.json", {"mcpServers": {"api": {
        "command": "npx", "env": {"API_TOKEN": "opaque-token-value"},
    }}})
    report = scan_configs([path])
    assert "TOKEN_EXPIRY_UNKNOWN" in codes(report)
    assert "opaque-token-value" not in json.dumps(report.to_dict())


def test_malformed_url_and_missing_command(tmp_path):
    path = write_json(tmp_path, ".mcp.json", {"mcpServers": {
        "badurl": {"url": "not a url"},
        "nocmd": {},
    }})
    report = scan_configs([path])
    assert codes(report).count("MALFORMED_URL") == 1
    assert "MISSING_COMMAND_OR_URL" in codes(report)


def test_duplicate_urls_across_configs_report_origin_only(tmp_path):
    url = "https://mcp.example.com/connect?token=supersecretvalue"
    a = write_json(tmp_path, "a.json", {"mcpServers": {"one": {"url": url}}})
    b = write_json(tmp_path, "b.json", {"servers": {"two": {"type": "http", "url": url}}})  # VS Code shape
    report = scan_configs([a, b])
    finding = next(f for f in report.findings if f.code == "DUPLICATE_URL")
    assert "https://mcp.example.com" in finding.message
    assert "supersecretvalue" not in finding.message
    assert "token=" not in finding.message


def test_duplicate_server_name_across_configs(tmp_path):
    a = write_json(tmp_path, "a.json", {"mcpServers": {"api": {"command": "x"}}})
    b = write_json(tmp_path, "b.json", {"mcpServers": {"api": {"command": "y"}}})
    report = scan_configs([a, b])
    assert "DUPLICATE_SERVER_NAME" in codes(report)


def test_codex_toml_config_is_scanned(tmp_path):
    token = expired_token()
    path = tmp_path / ".codex" / "config.toml"
    path.parent.mkdir()
    path.write_text(
        "[mcp_servers.api]\n"
        'url = "https://api.example.com/mcp"\n'
        f'http_headers = {{ Authorization = "Bearer {token}" }}\n'
        "\n"
        "[mcp_servers.api.oauth]\n"
        'resource = "https://api.example.com/"\n',
        encoding="utf-8",
    )
    report = scan_configs([path])
    assert report.servers_scanned == 1
    assert "JWT_EXPIRED" in codes(report)
    assert "RESOURCE_TRAILING_SLASH" in codes(report)
    assert token not in json.dumps(report.to_dict())


def test_invalid_json_config_becomes_a_finding_not_a_crash(tmp_path):
    path = write_json(tmp_path, ".mcp.json", "{broken json")
    report = scan_configs([path])
    assert codes(report) == ["CONFIG_PARSE_ERROR"]
    assert report.error_count == 1
