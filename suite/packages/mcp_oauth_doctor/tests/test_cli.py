from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from mcp_oauth_doctor.cli import main

PROJECT_ROOT = Path(__file__).resolve().parent.parent
NOW = int(time.time())
SIG = "supersignature123"


def b64(obj) -> str:
    raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def jwt(payload) -> str:
    return f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64(payload)}.{SIG}"


def write_config(tmp_path, data, name=".mcp.json"):
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


EXPIRED = jwt({"sub": "user-1", "exp": NOW - 86400})


def expired_config():
    return {"mcpServers": {"api": {
        "url": "https://api.example.com/mcp",
        "headers": {"Authorization": f"Bearer {EXPIRED}"},
    }}}


# ---------------------------------------------------------------- scan

def test_scan_human_exit1_and_redacted(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    path = write_config(tmp_path, expired_config())
    assert main(["scan", "--config", str(path)]) == 1
    captured = capsys.readouterr()
    combined = captured.out + captured.err
    assert "JWT_EXPIRED" in captured.out
    assert "len=" in captured.out
    assert EXPIRED not in combined
    assert SIG not in combined
    assert EXPIRED.split(".")[1] not in combined


def test_scan_json_exit1_and_redacted(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    path = write_config(tmp_path, expired_config())
    assert main(["scan", "--config", str(path), "--json"]) == 1
    captured = capsys.readouterr()
    report = json.loads(captured.out)
    assert report["summary"]["error"] >= 1
    assert report["servers_scanned"] == 1
    assert EXPIRED not in captured.out
    assert SIG not in captured.out


def test_scan_clean_config_exit0(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    path = write_config(tmp_path, {"mcpServers": {"fs": {"command": "npx", "args": ["-y", "server-fs"]}}})
    assert main(["scan", "--config", str(path)]) == 0
    out = capsys.readouterr().out
    assert "No issues found." in out


def test_scan_missing_explicit_config_exit2(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["scan", "--config", str(tmp_path / "nope.json")]) == 2
    assert "not found" in capsys.readouterr().err


def test_scan_no_configs_found_is_warn_only(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    assert main(["scan"]) == 0
    assert "Configs scanned: 0" in capsys.readouterr().out


# ---------------------------------------------------------------- doctor

def test_doctor_autodiscovers_cwd_config(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    write_config(tmp_path, {"mcpServers": {"fs": {"command": "npx"}}})
    assert main(["doctor"]) == 0
    out = capsys.readouterr().out
    assert "[OK] python:" in out
    assert "Configs scanned: 1" in out
    assert "Result: PASS" in out


# ---------------------------------------------------------------- subprocess

def test_cli_subprocess_scan_fix_scan(tmp_path):
    path = write_config(tmp_path, {"mcpServers": {"api": {
        "url": "https://api.example.com/mcp",
        "oauth": {"resource": "https://api.example.com/"},
    }}})
    env = {**os.environ, "PYTHONPATH": str(PROJECT_ROOT)}

    def run(*args):
        return subprocess.run(
            [sys.executable, "-m", "mcp_oauth_doctor", *args],
            capture_output=True, text=True, cwd=tmp_path, env=env, timeout=60,
        )

    scanned = run("scan", "--config", str(path))
    assert scanned.returncode == 0, scanned.stderr  # warn-only findings pass scan
    assert "RESOURCE_TRAILING_SLASH" in scanned.stdout

    fixed = run("fix", "--config", str(path))
    assert fixed.returncode == 0, fixed.stderr
    assert "FIX" in fixed.stdout
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["mcpServers"]["api"]["oauth"]["resource"] == "https://api.example.com"
    assert (tmp_path / ".mcp.json.bak").is_file()

    rescanned = run("scan", "--config", str(path), "--json")
    assert rescanned.returncode == 0, rescanned.stderr
    codes = [f["code"] for f in json.loads(rescanned.stdout)["findings"]]
    assert "RESOURCE_TRAILING_SLASH" not in codes


def test_cli_subprocess_expired_token_never_leaks(tmp_path):
    path = write_config(tmp_path, expired_config())
    env = {**os.environ, "PYTHONPATH": str(PROJECT_ROOT)}
    proc = subprocess.run(
        [sys.executable, "-m", "mcp_oauth_doctor", "scan", "--config", str(path)],
        capture_output=True, text=True, cwd=tmp_path, env=env, timeout=60,
    )
    assert proc.returncode == 1
    combined = proc.stdout + proc.stderr
    assert "JWT_EXPIRED" in combined
    assert EXPIRED not in combined
    assert SIG not in combined
