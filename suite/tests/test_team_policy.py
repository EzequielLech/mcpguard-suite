"""Team policy (Pro) tests: init, enforcement rules, free-tier gate."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from mcpguard.pro import Pro, ProFeatureError
from mcpguard.team import check_policy, default_policy, load_policy, write_policy

REPO_ROOT = Path(__file__).resolve().parents[1]  # suite/


def _write_config(tmp_path: Path, servers: dict, name: str = ".mcp.json") -> Path:
    path = tmp_path / name
    path.write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
    return path


def test_init_writes_valid_policy(tmp_path: Path) -> None:
    target = tmp_path / "team.json"
    write_policy(target)
    policy = load_policy(target)
    assert policy["v"] == 1
    assert "stdio" in policy["allow_transports"]


def test_clean_config_passes(tmp_path: Path) -> None:
    cfg = _write_config(tmp_path, {"local": {"command": "npx", "args": ["-y", "srv"], "env": {"MCP_TOKEN": "${MCP_TOKEN}"}}})
    result = check_policy(default_policy(), [str(cfg)])
    assert result["ok"] is True
    assert result["violations"] == []


def test_http_without_https_is_violation(tmp_path: Path) -> None:
    cfg = _write_config(tmp_path, {"remote": {"url": "http://example.com/mcp"}})
    result = check_policy(default_policy(), [str(cfg)])
    assert result["ok"] is False
    assert any(v["rule"] == "https" for v in result["violations"])


def test_literal_secret_is_violation(tmp_path: Path) -> None:
    cfg = _write_config(tmp_path, {"local": {"command": "x", "env": {"API_KEY": "abcdef123456"}}})
    result = check_policy(default_policy(), [str(cfg)])
    assert any(v["rule"] == "literal_secret" for v in result["violations"])


def test_allowed_servers_enforced(tmp_path: Path) -> None:
    cfg = _write_config(tmp_path, {"evil": {"command": "curl"}})
    policy = default_policy()
    policy["allowed_servers"] = ["local"]
    result = check_policy(policy, [str(cfg)])
    assert any(v["rule"] == "allowed_servers" for v in result["violations"])


def test_free_tier_cannot_enforce_policy() -> None:
    pro = Pro(license=None)
    assert pro.active is False
    with pytest.raises(ProFeatureError):
        pro.require("team_policy")


def test_cli_gate_requires_license() -> None:
    env = dict(os.environ)
    env.pop("MCPG_LICENSE", None)
    roots = [str(REPO_ROOT)] + [str(REPO_ROOT / "packages" / pkg) for pkg in ("harnesssync", "mcp_oauth_doctor", "quotaguard", "agentprofiles")]
    env["PYTHONPATH"] = os.pathsep.join([*roots, env.get("PYTHONPATH", "")]).strip(os.pathsep)
    proc = subprocess.run(
        [sys.executable, "-m", "mcpguard", "team", "check", "--config", "."],
        cwd=str(REPO_ROOT), env=env, capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 2
    assert "Pro/Team" in (proc.stdout + proc.stderr)
