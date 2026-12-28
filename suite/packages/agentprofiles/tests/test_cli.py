from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from agentprofiles.cli import main
from agentprofiles.store import ProfileStore

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture()
def home(tmp_path, monkeypatch):
    """Isolated store via AGENTPROFILES_HOME + a fake repo as cwd."""
    store_home = tmp_path / ".agentprofiles"
    monkeypatch.setenv("AGENTPROFILES_HOME", str(store_home))
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    return tmp_path


def add_snippet(home, profile_name, url):
    profile_dir = home / ".agentprofiles" / "profiles" / profile_name
    manifest_path = profile_dir / "manifest.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["mcp_snippets"] = [{"name": "mcp", "path": "mcp/servers.json"}]
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    snippet = profile_dir / "mcp" / "servers.json"
    snippet.parent.mkdir(parents=True, exist_ok=True)
    snippet.write_text(json.dumps({"mcpServers": {"svc": {"url": url}}}), encoding="utf-8")


# ---------------------------------------------------------------- create / list

def test_create_and_list_markers(home, monkeypatch, capsys):
    assert main(["create", "work", "--template", "work"]) == 0
    assert main(["create", "personal"]) == 0
    capsys.readouterr()

    assert main(["pin", "work"]) == 0
    capsys.readouterr()
    monkeypatch.setenv("AGENTPROFILES_PROFILE", "personal")

    assert main(["list"]) == 0
    out = capsys.readouterr().out
    assert "work" in out and "[pinned]" in out
    assert "personal" in out and "[active]" in out
    assert "Work identity" in out


def test_create_duplicate_fails(home, capsys):
    assert main(["create", "work"]) == 0
    capsys.readouterr()
    assert main(["create", "work"]) == 1
    assert "already exists" in capsys.readouterr().err


def test_list_empty_store(home, capsys):
    assert main(["list"]) == 0
    assert "no profiles" in capsys.readouterr().out


# ---------------------------------------------------------------- use

def test_use_powershell_emits_only_script_to_stdout(home, capsys):
    assert main(["create", "work"]) == 0
    capsys.readouterr()
    assert main(["use", "work", "--shell", "powershell"]) == 0
    captured = capsys.readouterr()
    assert captured.out.startswith("# agentprofiles")
    assert "$env:AGENTPROFILES_PROFILE = 'work'" in captured.out
    assert "$env:CLAUDE_CONFIG_DIR = '" in captured.out
    assert captured.err == ""


def test_use_bash_emits_exports(home, capsys):
    assert main(["create", "work"]) == 0
    capsys.readouterr()
    assert main(["use", "work", "--shell", "bash"]) == 0
    out = capsys.readouterr().out
    assert "export AGENTPROFILES_PROFILE='work'" in out
    assert "export CLAUDE_CONFIG_DIR='" in out


def test_use_missing_profile_emits_nothing(home, capsys):
    assert main(["use", "ghost"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "not found" in captured.err


def test_use_warns_on_duplicate_mcp_url_without_polluting_stdout(home, capsys):
    url = "https://mcp.example.com/connect?token=supersecretvalue"
    assert main(["create", "work"]) == 0
    assert main(["create", "personal"]) == 0
    capsys.readouterr()
    add_snippet(home, "work", url)
    add_snippet(home, "personal", url)

    assert main(["use", "work", "--shell", "bash"]) == 0
    captured = capsys.readouterr()
    assert "export AGENTPROFILES_PROFILE='work'" in captured.out
    assert "duplicate MCP connector URL https://mcp.example.com" in captured.err
    assert "supersecretvalue" not in captured.err
    assert "supersecretvalue" not in captured.out


# ---------------------------------------------------------------- pin

def test_pin_writes_only_profile_name(home, capsys):
    assert main(["create", "work"]) == 0
    capsys.readouterr()
    assert main(["pin", "work"]) == 0
    capsys.readouterr()
    content = (home / "repo" / ".agentprofile").read_text(encoding="utf-8")
    assert content == "work\n"


def test_pin_missing_profile_fails_without_writing(home, capsys):
    assert main(["pin", "ghost"]) == 1
    assert "not found" in capsys.readouterr().err
    assert not (home / "repo" / ".agentprofile").exists()


# ---------------------------------------------------------------- doctor

def test_doctor_ok(home, capsys):
    assert main(["create", "work"]) == 0
    assert main(["pin", "work"]) == 0
    capsys.readouterr()
    assert main(["doctor"]) == 0
    out = capsys.readouterr().out
    assert "doctor: OK" in out
    assert "[OK] pin" in out
    assert "[OK] mcp: no duplicate" in out


def test_doctor_warns_on_duplicate_urls(home, capsys):
    url = "https://mcp.example.com/connect?token=supersecretvalue"
    assert main(["create", "work"]) == 0
    assert main(["create", "personal"]) == 0
    capsys.readouterr()
    add_snippet(home, "work", url)
    add_snippet(home, "personal", url)
    assert main(["doctor"]) == 0  # warnings, not failures
    out = capsys.readouterr().out
    assert "[WARN] duplicate MCP URL" in out
    assert "supersecretvalue" not in out


def test_doctor_fails_on_invalid_pin_without_echoing_content(home, capsys):
    (home / "repo" / ".agentprofile").write_text("not a valid name!!\n", encoding="utf-8")
    assert main(["doctor"]) == 1
    out = capsys.readouterr().out
    assert "[FAIL] pin" in out
    assert "not a valid name!!" not in out


def test_doctor_fails_on_pin_to_missing_profile(home, capsys):
    (home / "repo" / ".agentprofile").write_text("ghost\n", encoding="utf-8")
    assert main(["doctor"]) == 1
    assert "[FAIL] pin" in capsys.readouterr().out


def test_doctor_never_prints_secret_env_values(home, capsys):
    store = ProfileStore(home / ".agentprofiles")
    profile = store.create("work")
    manifest_path = profile.dir_path / "manifest.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["env"] = {"TOP_API_KEY": "super-secret-value-999"}
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    assert main(["doctor"]) == 1
    out = capsys.readouterr().out
    assert "[FAIL] profile 'work'" in out
    assert "super-secret-value-999" not in out


# ---------------------------------------------------------------- subprocess

def test_cli_subprocess_create_pin_use_doctor(home):
    env = {
        **os.environ,
        "PYTHONPATH": str(PROJECT_ROOT),
        "AGENTPROFILES_HOME": str(home / ".agentprofiles"),
        "USERPROFILE": str(home),
        "HOME": str(home),
    }
    repo = home / "repo"

    def run(*args):
        return subprocess.run(
            [sys.executable, "-m", "agentprofiles", *args],
            capture_output=True, text=True, cwd=repo, env=env, timeout=60,
        )

    created = run("create", "work", "--template", "work")
    assert created.returncode == 0, created.stderr
    assert (home / ".agentprofiles" / "profiles" / "work" / "manifest.json").is_file()

    pinned = run("pin", "work")
    assert pinned.returncode == 0, pinned.stderr
    assert (repo / ".agentprofile").read_text(encoding="utf-8") == "work\n"

    used = run("use", "work", "--shell", "bash")
    assert used.returncode == 0, used.stderr
    assert "export AGENTPROFILES_PROFILE='work'" in used.stdout
    assert "export CLAUDE_CONFIG_DIR='" in used.stdout

    doctored = run("doctor")
    assert doctored.returncode == 0, doctored.stderr
    assert "doctor: OK" in doctored.stdout
