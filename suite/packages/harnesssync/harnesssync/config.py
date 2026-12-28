"""``.harnesssync.json`` loading and validation (stdlib only).

All paths in the config are repo-relative and portable: backslashes are
treated as separators on every OS, absolute paths (POSIX, Windows drive or
UNC) and ``..`` traversal segments are rejected, and every resolved path
must stay inside the repo root (the config file's directory).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

CONFIG_FILENAME = ".harnesssync.json"

_INSTRUCTION_TARGET_NAMES = ("claude", "cursor", "generated")
_MCP_TARGET_NAMES = ("claude", "cursor", "codex", "opencode")
_TOP_KEYS = {"source", "instructions_targets", "mcp"}
_MCP_KEYS = {"source", "targets"}
_WINDOWS_ABSOLUTE_RE = re.compile(r"^(?:[A-Za-z]:)?[\\/]")

DEFAULT_SOURCE = Path("AGENTS.md")
DEFAULT_MCP_SOURCE = Path(".mcp.source.json")
DEFAULT_INSTRUCTION_TARGETS = {
    "claude": Path("CLAUDE.md"),
    "cursor": Path(".cursor/rules/agents.mdc"),
}
DEFAULT_MCP_TARGETS = {
    "claude": Path(".mcp.json"),
    "cursor": Path(".cursor/mcp.json"),
    "codex": Path(".codex/config.toml"),
    "opencode": Path("opencode.json"),
}
EXAMPLE_INSTRUCTION_TARGETS = {
    "claude": Path("CLAUDE.md"),
    "cursor": Path(".cursor/rules/agents.mdc"),
    "generated": Path("AGENTS.generated.md"),
}


def _reject_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def loads_strict_json(text: str, origin: str):
    """``json.loads`` that also rejects duplicate object keys (silent typos)."""
    try:
        return json.loads(text, object_pairs_hook=_reject_duplicates)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {origin}: {exc}") from exc


def portable_relative_path(value, field_name: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"config '{field_name}' must be a non-empty relative path string")
    text = value.strip()
    if _WINDOWS_ABSOLUTE_RE.match(text):
        raise ValueError(f"config '{field_name}' must be repo-relative, got absolute path: {value!r}")
    normalized = text.replace("\\", "/")
    if ".." in PurePosixPath(normalized).parts:
        raise ValueError(f"config '{field_name}' must not contain '..' traversal: {value!r}")
    return Path(normalized)


@dataclass(frozen=True)
class HarnessSyncConfig:
    source: Path = DEFAULT_SOURCE
    instructions_targets: dict = field(default_factory=lambda: dict(DEFAULT_INSTRUCTION_TARGETS))
    mcp_source: Path = DEFAULT_MCP_SOURCE
    mcp_targets: dict = field(default_factory=lambda: dict(DEFAULT_MCP_TARGETS))
    base_dir: Path = Path(".")

    @property
    def source_path(self) -> Path:
        return self.base_dir / self.source

    @property
    def mcp_source_path(self) -> Path:
        return self.base_dir / self.mcp_source

    def instruction_destinations(self) -> dict[str, Path]:
        """target name -> absolute destination path"""
        return {name: self.base_dir / rel for name, rel in self.instructions_targets.items()}

    def mcp_destinations(self) -> dict[str, Path]:
        return {name: self.base_dir / rel for name, rel in self.mcp_targets.items()}

    def to_dict(self, *, example: bool = False) -> dict:
        return {
            "source": self.source.as_posix(),
            "instructions_targets": {k: v.as_posix() for k, v in self.instructions_targets.items()},
            "mcp": {
                "source": self.mcp_source.as_posix(),
                "targets": {k: v.as_posix() for k, v in self.mcp_targets.items()},
            },
        }

    @classmethod
    def from_dict(cls, data: dict, base_dir: Path) -> "HarnessSyncConfig":
        if not isinstance(data, dict):
            raise ValueError("config root must be a JSON object")
        unknown = sorted(set(data) - _TOP_KEYS)
        if unknown:
            raise ValueError(f"unknown config key(s): {unknown} (allowed: {sorted(_TOP_KEYS)})")

        source = portable_relative_path(data.get("source", DEFAULT_SOURCE.as_posix()), "source")

        # A declared section replaces the defaults wholesale (so omitting a
        # target disables it); absent sections fall back to the defaults.
        instructions: dict = {}
        raw_instructions = data.get("instructions_targets", DEFAULT_INSTRUCTION_TARGETS)
        if not isinstance(raw_instructions, dict):
            raise ValueError("config 'instructions_targets' must be an object")
        for name, value in raw_instructions.items():
            if name not in _INSTRUCTION_TARGET_NAMES:
                raise ValueError(
                    f"unknown instructions target {name!r} (allowed: {list(_INSTRUCTION_TARGET_NAMES)})"
                )
            instructions[name] = value if isinstance(value, Path) else portable_relative_path(value, f"instructions_targets.{name}")

        mcp_source = DEFAULT_MCP_SOURCE
        mcp_targets: dict = dict(DEFAULT_MCP_TARGETS)
        raw_mcp = data.get("mcp", {})
        if not isinstance(raw_mcp, dict):
            raise ValueError("config 'mcp' must be an object")
        unknown_mcp = sorted(set(raw_mcp) - _MCP_KEYS)
        if unknown_mcp:
            raise ValueError(f"unknown config 'mcp' key(s): {unknown_mcp} (allowed: {sorted(_MCP_KEYS)})")
        if "source" in raw_mcp:
            mcp_source = portable_relative_path(raw_mcp["source"], "mcp.source")
        if "targets" in raw_mcp:
            mcp_targets = {}  # declared targets replace defaults wholesale
        raw_targets = raw_mcp.get("targets", {})
        if not isinstance(raw_targets, dict):
            raise ValueError("config 'mcp.targets' must be an object")
        for name, value in raw_targets.items():
            if name not in _MCP_TARGET_NAMES:
                raise ValueError(f"unknown MCP target {name!r} (allowed: {list(_MCP_TARGET_NAMES)})")
            mcp_targets[name] = value if isinstance(value, Path) else portable_relative_path(value, f"mcp.targets.{name}")

        config = cls(
            source=source,
            instructions_targets=instructions,
            mcp_source=mcp_source,
            mcp_targets=mcp_targets,
            base_dir=base_dir,
        )
        config._validate_paths()
        return config

    def _validate_paths(self) -> None:
        base = self.base_dir.resolve()
        config_file = (base / CONFIG_FILENAME).resolve()

        def resolved(rel: Path) -> Path:
            return (base / rel).resolve()

        for label, rel in [("source", self.source), ("mcp.source", self.mcp_source)]:
            if not resolved(rel).is_relative_to(base):
                raise ValueError(f"config '{label}' escapes the repo root: {rel}")
        destinations: dict[Path, str] = {}
        for mapping, prefix in (
            (self.instructions_targets, "instructions_targets"),
            (self.mcp_targets, "mcp.targets"),
        ):
            for name, rel in mapping.items():
                target = resolved(rel)
                if not target.is_relative_to(base):
                    raise ValueError(f"config '{prefix}.{name}' escapes the repo root: {rel}")
                if target in (resolved(self.source), resolved(self.mcp_source), config_file):
                    raise ValueError(f"config '{prefix}.{name}' would overwrite a source/config file: {rel}")
                if target in destinations:
                    raise ValueError(
                        f"config destinations collide: '{destinations[target]}' and '{prefix}.{name}' "
                        f"both resolve to {rel}"
                    )
                destinations[target] = f"{prefix}.{name}"


def find_config(start: Path | None = None) -> Path | None:
    current = (start or Path.cwd()).resolve()
    for directory in (current, *current.parents):
        candidate = directory / CONFIG_FILENAME
        if candidate.is_file():
            return candidate
    return None


def load_config(path: Path | None = None, *, start_dir: Path | None = None) -> HarnessSyncConfig:
    config_path = Path(path) if path is not None else find_config(start_dir)
    if config_path is None:
        base = (start_dir or Path.cwd()).resolve()
        config = HarnessSyncConfig(base_dir=base)
        config._validate_paths()
        return config
    if not config_path.is_file():
        raise FileNotFoundError(f"config file not found: {config_path}")
    config_path = config_path.resolve()
    data = loads_strict_json(config_path.read_text(encoding="utf-8"), str(config_path))
    return HarnessSyncConfig.from_dict(data, base_dir=config_path.parent)


def example_config_dict() -> dict:
    return {
        "source": "AGENTS.md",
        "instructions_targets": {k: v.as_posix() for k, v in EXAMPLE_INSTRUCTION_TARGETS.items()},
        "mcp": {
            "source": DEFAULT_MCP_SOURCE.as_posix(),
            "targets": {k: v.as_posix() for k, v in DEFAULT_MCP_TARGETS.items()},
        },
    }
