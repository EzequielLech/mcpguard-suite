from __future__ import annotations

import json

import pytest

from agentprofiles.store import ProfileStore
from agentprofiles.switcher import (
    PIN_FILENAME,
    apply_profile,
    build_activation_script,
    find_pin,
    resolve_shell,
    write_pin,
)


@pytest.fixture()
def store(tmp_path):
    return ProfileStore(tmp_path / ".agentprofiles")


def test_powershell_script_sets_profile_and_config_dirs(store):
    profile = store.create("work")
    script = build_activation_script(profile, "powershell")
    assert "$env:AGENTPROFILES_PROFILE = 'work'" in script
    assert "$env:CLAUDE_CONFIG_DIR = '" in script
    assert "config" in script and "claude" in script
    assert "$env:CODEX_HOME = '" in script
    assert "Remove-Item" not in script  # both dirs declared: nothing to unset


def test_bash_and_zsh_scripts_export_and_unset(store):
    # Profile without a codex dir declared: CODEX_HOME must be unset on switch.
    profile = store.create("work")
    manifest_path = profile.dir_path / "manifest.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["config_dirs"] = {"claude": "config/claude"}
    data["env"] = {"TEAM_MODE": "focus"}
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    profile = store.get("work")

    bash = build_activation_script(profile, "bash")
    assert "export AGENTPROFILES_PROFILE='work'" in bash
    assert "export CLAUDE_CONFIG_DIR='" in bash
    assert "export TEAM_MODE='focus'" in bash
    assert "unset CODEX_HOME" in bash

    zsh = build_activation_script(profile, "zsh")
    assert "export AGENTPROFILES_PROFILE='work'" in zsh
    assert "unset CODEX_HOME" in zsh


def test_shell_quoting_escapes_single_quotes(store):
    profile = store.create("work")
    manifest_path = profile.dir_path / "manifest.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["env"] = {"LABEL": "it's fine"}
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    profile = store.get("work")

    bash = build_activation_script(profile, "bash")
    assert """'it'"'"'s fine'""" in bash
    powershell = build_activation_script(profile, "powershell")
    assert "$env:LABEL = 'it''s fine'" in powershell


def test_apply_profile_creates_missing_config_dirs(store):
    profile = store.create("work")
    import shutil
    shutil.rmtree(profile.dir_path / "config" / "claude")
    result = apply_profile(store, "work", "bash")
    assert (profile.dir_path / "config" / "claude").is_dir()
    assert result.created_dirs
    assert "export AGENTPROFILES_PROFILE='work'" in result.script


def test_resolve_shell_auto_and_explicit(store):
    assert resolve_shell("bash") == "bash"
    assert resolve_shell("auto", os_name="nt") == "powershell"
    assert resolve_shell("auto", os_name="posix", environ={"SHELL": "/bin/zsh"}) == "zsh"
    assert resolve_shell("auto", os_name="posix", environ={"SHELL": "/bin/bash"}) == "bash"
    assert resolve_shell(None, os_name="posix", environ={}) == "bash"
    with pytest.raises(Exception, match="unsupported shell"):
        resolve_shell("fish")


def test_pin_writes_only_the_name_and_resolves_upward(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    sub = repo / "a" / "b"
    sub.mkdir(parents=True)
    write_pin(repo, "Work")
    assert (repo / PIN_FILENAME).read_text(encoding="utf-8") == "work\n"

    monkeypatch.chdir(sub)
    found_path, found_name = find_pin()
    assert found_path == repo / PIN_FILENAME
    assert found_name == "work"
