"""Profile storage under ``~/.agentprofiles/profiles/<name>/``.

Layout::

    ~/.agentprofiles/
      profiles/
        work/
          manifest.json          # metadata only -- never secret values
          config/claude/         # Claude Code config dir for this profile
          config/codex/          # Codex CODEX_HOME for this profile
          mcp/*.json             # optional MCP snippets (URL-duplicate checks)

Security invariants:
- Profile names are canonical ``[a-z0-9][a-z0-9_-]{0,63}`` (lowercased) with
  Windows reserved device names rejected; traversal is impossible by
  construction and re-checked on every resolved path.
- ``manifest.json`` may only hold *non-sensitive* env values. Keys that look
  secret-bearing (TOKEN, SECRET, PASSWORD, API_KEY, ...) are rejected at
  load/create time, and error messages never echo env values.
- Duplicate MCP connector URLs are reported by origin only
  (scheme://host[:port]) -- never path/query/userinfo, which can carry tokens.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

STORE_DIRNAME = ".agentprofiles"
PROFILES_DIRNAME = "profiles"
MANIFEST_FILENAME = "manifest.json"
ENV_HOME_OVERRIDE = "AGENTPROFILES_HOME"
ACTIVE_ENV_VAR = "AGENTPROFILES_PROFILE"

_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
_ENV_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {f"LPT{i}" for i in range(1, 10)}
_SENSITIVE_MARKERS = ("SECRET", "TOKEN", "PASSWORD", "PASSWD", "API_KEY", "APIKEY", "PRIVATE_KEY", "CREDENTIAL", "ACCESS_KEY")
_RESERVED_ENV_KEYS = {ACTIVE_ENV_VAR, "CLAUDE_CONFIG_DIR", "CODEX_HOME"}
_ALLOWED_CONFIG_DIR_KEYS = ("claude", "codex")
_MANIFEST_KEYS = {"name", "description", "env", "config_dirs", "mcp_snippets"}
_SNIPPET_KEYS = {"name", "path"}
_WINDOWS_ABSOLUTE_RE = re.compile(r"^(?:[A-Za-z]:)?[\\/]")

TEMPLATES = ("empty", "work", "personal")


class StoreError(ValueError):
    pass


def default_store_root() -> Path:
    override = os.environ.get(ENV_HOME_OVERRIDE, "").strip()
    if override:
        return Path(override).expanduser()
    return Path.home() / STORE_DIRNAME


def validate_profile_name(name) -> str:
    """Return the canonical (lowercase) profile name or raise StoreError."""
    if not isinstance(name, str) or not _NAME_RE.match(name or ""):
        raise StoreError(
            "invalid profile name (allowed: 1-64 chars, letters/digits/'-'/'_', "
            f"starting alphanumeric): {name!r}"
        )
    if name.upper() in _WINDOWS_RESERVED:
        raise StoreError(f"invalid profile name (Windows reserved device name): {name!r}")
    return name.lower()


def _portable_relative_path(value, field_name: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise StoreError(f"manifest '{field_name}' must be a non-empty relative path string")
    text = value.strip()
    if _WINDOWS_ABSOLUTE_RE.match(text):
        raise StoreError(f"manifest '{field_name}' must be relative to the profile dir: {value!r}")
    normalized = text.replace("\\", "/")
    if ".." in PurePosixPath(normalized).parts:
        raise StoreError(f"manifest '{field_name}' must not contain '..' traversal: {value!r}")
    return Path(normalized)


def _validate_env(env) -> dict:
    if env is None:
        return {}
    if not isinstance(env, dict):
        raise StoreError("manifest 'env' must be an object of string -> string")
    out = {}
    for key, value in env.items():
        if not isinstance(key, str) or not _ENV_KEY_RE.match(key):
            raise StoreError(f"manifest 'env' has an invalid variable name: {key!r}")
        if key in _RESERVED_ENV_KEYS:
            raise StoreError(
                f"manifest 'env' must not set '{key}' (managed via config_dirs / activation); "
                "refusing to store it"
            )
        upper = key.upper()
        if any(marker in upper for marker in _SENSITIVE_MARKERS):
            raise StoreError(
                f"manifest 'env' key '{key}' looks secret-bearing and is rejected; "
                "keep secrets in the agent's own config dir / OS keychain, not in profiles"
            )
        if not isinstance(value, str):
            raise StoreError(f"manifest 'env.{key}' must be a string")
        if any(ch in value for ch in "\x00\r\n"):
            raise StoreError(f"manifest 'env.{key}' must not contain NUL or newlines")
        if len(value) > 4096:
            raise StoreError(f"manifest 'env.{key}' is implausibly long (>{4096} chars)")
        out[key] = value
    return out


def _reject_duplicate_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise StoreError(f"duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def loads_strict_json(text: str, origin: str):
    try:
        return json.loads(text, object_pairs_hook=_reject_duplicate_keys)
    except json.JSONDecodeError as exc:
        raise StoreError(f"invalid JSON in {origin}: {exc}") from exc


@dataclass
class McpSnippetRef:
    name: str
    path: Path  # relative to the profile dir


@dataclass
class Profile:
    name: str
    description: str = ""
    env: dict = field(default_factory=dict)
    config_dirs: dict = field(default_factory=dict)  # "claude"|"codex" -> relative Path
    mcp_snippets: list = field(default_factory=list)  # list[McpSnippetRef]
    root: Path | None = None  # profile dir (set by ProfileStore)

    @property
    def dir_path(self) -> Path:
        if self.root is None:
            raise StoreError(f"profile {self.name!r} is not attached to a store root")
        return self.root

    def config_dir_path(self, key: str) -> Path:
        return self.dir_path / self.config_dirs[key]

    def to_manifest_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "env": dict(self.env),
            "config_dirs": {k: v.as_posix() for k, v in self.config_dirs.items()},
            "mcp_snippets": [
                {"name": s.name, "path": s.path.as_posix()} for s in self.mcp_snippets
            ],
        }


def _template_values(template: str, canonical_name: str) -> tuple[str, dict, dict]:
    if template == "empty":
        return "", {}, {"claude": Path("config/claude"), "codex": Path("config/codex")}
    if template == "work":
        return "Work identity", {"WORKSPACE_MODE": "work"}, {"claude": Path("config/claude"), "codex": Path("config/codex")}
    if template == "personal":
        return "Personal identity", {"WORKSPACE_MODE": "personal"}, {"claude": Path("config/claude"), "codex": Path("config/codex")}
    raise StoreError(f"unknown template {template!r} (allowed: {list(TEMPLATES)})")


class ProfileStore:
    def __init__(self, root: Path | None = None):
        self.root = Path(root).expanduser() if root is not None else default_store_root()

    @property
    def profiles_dir(self) -> Path:
        return self.root / PROFILES_DIRNAME

    def profile_dir(self, name: str) -> Path:
        return self.profiles_dir / validate_profile_name(name)

    def exists(self, name: str) -> bool:
        return (self.profile_dir(name) / MANIFEST_FILENAME).is_file()

    def _atomic_write_json(self, dest: Path, obj: dict) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        payload = (json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        fd, tmp_name = tempfile.mkstemp(dir=dest.parent, prefix=".manifest-", suffix=".tmp")
        tmp_path = Path(tmp_name)
        try:
            view = memoryview(payload)
            while view:
                view = view[os.write(fd, view):]
            os.close(fd)
            fd = -1
            os.replace(tmp_path, dest)
        except BaseException:
            if fd >= 0:
                os.close(fd)
            tmp_path.unlink(missing_ok=True)
            raise

    def create(self, name: str, *, description: str | None = None, template: str = "empty") -> Profile:
        canonical = validate_profile_name(name)
        if self.exists(canonical):
            raise StoreError(f"profile {canonical!r} already exists at {self.profile_dir(canonical)}")
        tpl_description, env, config_dirs = _template_values(template, canonical)
        profile = Profile(
            name=canonical,
            description=tpl_description if description is None else description,
            env=_validate_env(env),
            config_dirs=config_dirs,
            mcp_snippets=[],
            root=self.profile_dir(canonical),
        )
        # Manifest first (canonical state), then the config dirs it declares.
        self._atomic_write_json(profile.dir_path / MANIFEST_FILENAME, profile.to_manifest_dict())
        for rel in config_dirs.values():
            (profile.dir_path / rel).mkdir(parents=True, exist_ok=True)
        return profile

    def _resolved_within(self, profile_dir: Path, rel: Path, field_name: str) -> Path:
        resolved = (profile_dir / rel).resolve()
        if not resolved.is_relative_to(profile_dir.resolve()):
            raise StoreError(f"profile {profile_dir.name!r}: manifest '{field_name}' escapes the profile dir: {rel}")
        return resolved

    def get(self, name: str) -> Profile:
        canonical = validate_profile_name(name)
        profile_dir = self.profiles_dir / canonical
        manifest_path = profile_dir / MANIFEST_FILENAME
        if not manifest_path.is_file():
            raise StoreError(f"profile {canonical!r} not found (expected {manifest_path})")
        data = loads_strict_json(manifest_path.read_text(encoding="utf-8"), str(manifest_path))
        if not isinstance(data, dict):
            raise StoreError(f"profile {canonical!r}: manifest must be a JSON object")
        unknown = sorted(set(data) - _MANIFEST_KEYS)
        if unknown:
            raise StoreError(f"profile {canonical!r}: unknown manifest key(s) {unknown} (allowed: {sorted(_MANIFEST_KEYS)})")
        manifest_name = data.get("name", canonical)
        if not isinstance(manifest_name, str) or validate_profile_name(manifest_name) != canonical:
            raise StoreError(f"profile {canonical!r}: manifest 'name' does not match its directory")
        description = data.get("description", "")
        if not isinstance(description, str):
            raise StoreError(f"profile {canonical!r}: manifest 'description' must be a string")

        raw_config_dirs = data.get("config_dirs", {})
        if not isinstance(raw_config_dirs, dict):
            raise StoreError(f"profile {canonical!r}: manifest 'config_dirs' must be an object")
        config_dirs = {}
        for key, value in raw_config_dirs.items():
            if key not in _ALLOWED_CONFIG_DIR_KEYS:
                raise StoreError(f"profile {canonical!r}: unknown config_dirs key {key!r} (allowed: {list(_ALLOWED_CONFIG_DIR_KEYS)})")
            rel = _portable_relative_path(value, f"config_dirs.{key}")
            self._resolved_within(profile_dir, rel, f"config_dirs.{key}")
            config_dirs[key] = rel

        raw_snippets = data.get("mcp_snippets", [])
        if not isinstance(raw_snippets, list):
            raise StoreError(f"profile {canonical!r}: manifest 'mcp_snippets' must be a list")
        snippets = []
        seen_paths = set()
        for i, entry in enumerate(raw_snippets):
            if not isinstance(entry, dict) or set(entry) - _SNIPPET_KEYS:
                raise StoreError(f"profile {canonical!r}: mcp_snippets[{i}] must be an object with name/path only")
            snippet_name = entry.get("name")
            if not isinstance(snippet_name, str) or not _NAME_RE.match(snippet_name):
                raise StoreError(f"profile {canonical!r}: mcp_snippets[{i}] has an invalid name: {snippet_name!r}")
            rel = _portable_relative_path(entry.get("path"), f"mcp_snippets[{i}].path")
            self._resolved_within(profile_dir, rel, f"mcp_snippets[{i}].path")
            if rel in seen_paths:
                raise StoreError(f"profile {canonical!r}: duplicate mcp snippet path {rel.as_posix()!r}")
            seen_paths.add(rel)
            snippets.append(McpSnippetRef(name=snippet_name, path=rel))

        return Profile(
            name=canonical,
            description=description,
            env=_validate_env(data.get("env", {})),
            config_dirs=config_dirs,
            mcp_snippets=snippets,
            root=profile_dir,
        )

    def iter_profile_dirs(self) -> list[Path]:
        if not self.profiles_dir.is_dir():
            return []
        return sorted(p for p in self.profiles_dir.iterdir() if p.is_dir())

    def list_profiles(self) -> list[Profile]:
        profiles = []
        for directory in self.iter_profile_dirs():
            if (directory / MANIFEST_FILENAME).is_file():
                profiles.append(self.get(directory.name))
        return sorted(profiles, key=lambda p: p.name)


# ---------------------------------------------------------------- MCP URLs

@dataclass(frozen=True)
class McpUrlRef:
    profile: str
    snippet_path: str  # relative, posix
    origin: str  # scheme://host[:port] -- redacted, safe to print
    normalized: tuple  # internal grouping key (may include query; never printed)


@dataclass(frozen=True)
class DuplicateMcpUrl:
    origin: str
    refs: tuple  # tuple[McpUrlRef, ...]


def _walk_urls(node, profile: str, snippet_rel: str, out: list[McpUrlRef]) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "url" and isinstance(value, str):
                parsed = urlparse(value)
                if parsed.scheme in ("http", "https") and parsed.hostname:
                    host = parsed.hostname.lower()
                    port = f":{parsed.port}" if parsed.port else ""
                    origin = f"{parsed.scheme.lower()}://{host}{port}"
                    normalized = (
                        parsed.scheme.lower(),
                        host,
                        parsed.port,
                        parsed.path.rstrip("/") or "/",
                        parsed.query,
                    )
                    out.append(McpUrlRef(profile, snippet_rel, origin, normalized))
            _walk_urls(value, profile, snippet_rel, out)
    elif isinstance(node, list):
        for item in node:
            _walk_urls(item, profile, snippet_rel, out)


def collect_profile_mcp_urls(profile: Profile) -> list[McpUrlRef]:
    refs: list[McpUrlRef] = []
    for snippet in profile.mcp_snippets:
        path = profile.dir_path / snippet.path
        if not path.is_file():
            continue  # doctor reports declared-but-missing snippets separately
        data = loads_strict_json(path.read_text(encoding="utf-8"), str(path))
        _walk_urls(data, profile.name, snippet.path.as_posix(), refs)
    return refs


def find_duplicate_mcp_urls(store: ProfileStore, profiles=None) -> list[DuplicateMcpUrl]:
    """Same normalized MCP URL referenced 2+ times (within/across profiles)."""
    groups: dict[tuple, list[McpUrlRef]] = {}
    for profile in store.list_profiles() if profiles is None else profiles:
        for ref in collect_profile_mcp_urls(profile):
            groups.setdefault(ref.normalized, []).append(ref)
    duplicates = [
        DuplicateMcpUrl(origin=refs[0].origin, refs=tuple(refs))
        for refs in groups.values()
        if len(refs) > 1
    ]
    return sorted(duplicates, key=lambda d: (d.origin, len(d.refs)))


def duplicate_warning_lines(duplicates) -> list[str]:
    lines = []
    for dup in duplicates:
        locations = ", ".join(f"{r.profile} ({r.snippet_path})" for r in dup.refs)
        lines.append(
            f"duplicate MCP connector URL {dup.origin} used by: {locations} — some clients "
            "key connectors by URL and cannot hold two accounts for the same URL at once; "
            "keep each account in its own profile (agentprofiles use <name>)"
        )
    return lines
