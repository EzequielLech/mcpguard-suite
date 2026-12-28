from __future__ import annotations

import json

import pytest

from agentprofiles.store import (
    ProfileStore,
    StoreError,
    duplicate_warning_lines,
    find_duplicate_mcp_urls,
    validate_profile_name,
)


@pytest.fixture()
def store(tmp_path):
    return ProfileStore(tmp_path / ".agentprofiles")


def write_manifest(store, dir_name, **manifest):
    profile_dir = store.profiles_dir / dir_name
    profile_dir.mkdir(parents=True, exist_ok=True)
    data = {"name": dir_name, "description": "", "env": {}, "config_dirs": {}, "mcp_snippets": []}
    data.update(manifest)
    (profile_dir / "manifest.json").write_text(json.dumps(data), encoding="utf-8")
    return profile_dir


def write_snippet(store, profile_name, rel, obj):
    path = store.profiles_dir / profile_name / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(obj if isinstance(obj, str) else json.dumps(obj), encoding="utf-8")
    return path


# ---------------------------------------------------------------- names

@pytest.mark.parametrize(
    "bad",
    ["../evil", "..", ".hidden", "-lead", "a/b", r"a\b", "a b", "a:b", "", "a" * 65, "CON", "nul"],
)
def test_invalid_profile_names_are_rejected(bad):
    with pytest.raises(StoreError):
        validate_profile_name(bad)


def test_profile_name_is_canonicalized_lowercase(store):
    profile = store.create("Work")
    assert profile.name == "work"
    assert store.get("WORK").name == "work"
    assert profile.dir_path.name == "work"


# ---------------------------------------------------------------- create/get

def test_create_empty_writes_manifest_and_config_dirs(store):
    profile = store.create("personal")
    manifest = json.loads((profile.dir_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "personal"
    assert manifest["env"] == {}
    assert manifest["config_dirs"] == {"claude": "config/claude", "codex": "config/codex"}
    assert (profile.dir_path / "config" / "claude").is_dir()
    assert (profile.dir_path / "config" / "codex").is_dir()
    assert [p.name for p in store.list_profiles()] == ["personal"]


def test_create_template_and_description(store):
    profile = store.create("acme", template="work", description="Acme client")
    assert profile.description == "Acme client"
    assert profile.env == {"WORKSPACE_MODE": "work"}
    assert store.create("home", template="personal").env == {"WORKSPACE_MODE": "personal"}


def test_create_duplicate_raises(store):
    store.create("work")
    with pytest.raises(StoreError, match="already exists"):
        store.create("WORK")


def test_get_missing_profile_raises(store):
    with pytest.raises(StoreError, match="not found"):
        store.get("ghost")


def test_manifest_secret_env_key_rejected_without_leaking_value(store):
    write_manifest(store, "work", env={"MY_API_KEY": "super-secret-value-123"})
    with pytest.raises(StoreError) as excinfo:
        store.get("work")
    assert "super-secret-value-123" not in str(excinfo.value)
    assert "MY_API_KEY" in str(excinfo.value)


def test_manifest_reserved_env_key_rejected(store):
    write_manifest(store, "work", env={"CLAUDE_CONFIG_DIR": "/tmp/elsewhere"})
    with pytest.raises(StoreError, match="must not set"):
        store.get("work")


def test_manifest_config_dir_traversal_rejected(store):
    write_manifest(store, "work", config_dirs={"claude": "../outside"})
    with pytest.raises(StoreError, match="traversal"):
        store.get("work")


def test_manifest_name_mismatch_rejected(store):
    write_manifest(store, "work", name="personal")
    with pytest.raises(StoreError, match="does not match"):
        store.get("work")


# ---------------------------------------------------------------- duplicate MCP URLs

def _profile_with_snippet(store, name, url):
    store.create(name)
    write_manifest(
        store,
        name,
        config_dirs={"claude": "config/claude"},
        mcp_snippets=[{"name": "mcp", "path": "mcp/servers.json"}],
    )
    write_snippet(store, name, "mcp/servers.json", {"mcpServers": {"svc": {"url": url}}})


def test_duplicate_mcp_url_across_profiles_is_detected_and_redacted(store):
    url = "https://mcp.example.com/connect?token=supersecretvalue"
    _profile_with_snippet(store, "work", url)
    _profile_with_snippet(store, "personal", url)

    duplicates = find_duplicate_mcp_urls(store)
    assert len(duplicates) == 1
    assert duplicates[0].origin == "https://mcp.example.com"
    lines = duplicate_warning_lines(duplicates)
    assert len(lines) == 1
    assert "https://mcp.example.com" in lines[0]
    assert "work" in lines[0] and "personal" in lines[0]
    assert "supersecretvalue" not in lines[0]
    assert "token=" not in lines[0]


def test_distinct_mcp_urls_are_not_duplicates(store):
    _profile_with_snippet(store, "work", "https://mcp.example.com/a")
    _profile_with_snippet(store, "personal", "https://mcp.example.com/b")
    assert find_duplicate_mcp_urls(store) == []


def test_invalid_snippet_json_raises(store):
    store.create("work")
    write_manifest(store, "work", mcp_snippets=[{"name": "mcp", "path": "mcp/bad.json"}])
    write_snippet(store, "work", "mcp/bad.json", "{broken")
    with pytest.raises(StoreError, match="invalid JSON"):
        find_duplicate_mcp_urls(store)
