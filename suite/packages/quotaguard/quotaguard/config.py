"""Configuration loading for QuotaGuard.

Config lives in ``.quotaguard.json`` (pure-stdlib JSON: no PyYAML dependency,
no TOML version surprises on Python 3.10). Relative ``artifacts_dir`` /
``ledger_path`` entries are resolved against the directory containing the
config file, so running from a subdirectory of a repo still writes to the
repo-level ``.quotaguard/`` folder.

Budget semantics: ``0`` for ``daily_budget_tokens`` / ``task_budget_tokens``
means "unlimited" (no WARN/EXCEEDED for that budget).
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

CONFIG_FILENAME = ".quotaguard.json"

_DEFAULT_ARTIFACTS_DIR = ".quotaguard/artifacts"
_DEFAULT_LEDGER_PATH = ".quotaguard/ledger.jsonl"

_KNOWN_KEYS = {
    "daily_budget_tokens",
    "task_budget_tokens",
    "warn_ratio",
    "max_output_lines",
    "max_output_chars",
    "artifacts_dir",
    "ledger_path",
}


@dataclass(frozen=True)
class QuotaGuardConfig:
    daily_budget_tokens: int = 500_000
    task_budget_tokens: int = 100_000
    warn_ratio: float = 0.80
    max_output_lines: int = 150
    max_output_chars: int = 12_000
    artifacts_dir: Path = Path(_DEFAULT_ARTIFACTS_DIR)
    ledger_path: Path = Path(_DEFAULT_LEDGER_PATH)
    base_dir: Path = Path(".")

    @property
    def resolved_artifacts_dir(self) -> Path:
        return self._resolved(self.artifacts_dir)

    @property
    def resolved_ledger_path(self) -> Path:
        return self._resolved(self.ledger_path)

    def _resolved(self, path: Path) -> Path:
        return path if path.is_absolute() else self.base_dir / path

    def to_dict(self) -> dict:
        data = asdict(self)
        data.pop("base_dir", None)
        # POSIX separators so a config generated on Windows stays valid on Linux/macOS.
        data["artifacts_dir"] = self.artifacts_dir.as_posix()
        data["ledger_path"] = self.ledger_path.as_posix()
        return data

    @classmethod
    def from_dict(cls, data: dict, base_dir: Path) -> "QuotaGuardConfig":
        if not isinstance(data, dict):
            raise ValueError("config root must be a JSON object")
        unknown = sorted(set(data) - _KNOWN_KEYS)
        if unknown:
            raise ValueError(
                "unknown config key(s): " + ", ".join(unknown)
                + f" (allowed: {', '.join(sorted(_KNOWN_KEYS))})"
            )
        defaults = cls(base_dir=base_dir)
        values = {
            "daily_budget_tokens": _int_field(data, "daily_budget_tokens", defaults.daily_budget_tokens, minimum=0),
            "task_budget_tokens": _int_field(data, "task_budget_tokens", defaults.task_budget_tokens, minimum=0),
            "warn_ratio": _float_field(data, "warn_ratio", defaults.warn_ratio),
            "max_output_lines": _int_field(data, "max_output_lines", defaults.max_output_lines, minimum=70),
            "max_output_chars": _int_field(data, "max_output_chars", defaults.max_output_chars, minimum=1),
            "artifacts_dir": _path_field(data, "artifacts_dir", defaults.artifacts_dir),
            "ledger_path": _path_field(data, "ledger_path", defaults.ledger_path),
            "base_dir": base_dir,
        }
        return cls(**values)


def _reject_bool(value, name: str) -> None:
    if isinstance(value, bool):
        raise ValueError(f"config '{name}' must be a number, not a boolean")


def _int_field(data: dict, name: str, default: int, *, minimum: int) -> int:
    if name not in data:
        return default
    value = data[name]
    _reject_bool(value, name)
    if not isinstance(value, int):
        raise ValueError(f"config '{name}' must be an integer, got {type(value).__name__}")
    if value < minimum:
        raise ValueError(f"config '{name}' must be >= {minimum}, got {value}")
    return value


def _float_field(data: dict, name: str, default: float) -> float:
    if name not in data:
        return default
    value = data[name]
    _reject_bool(value, name)
    if not isinstance(value, (int, float)):
        raise ValueError(f"config '{name}' must be a number, got {type(value).__name__}")
    value = float(value)
    if not (0 < value <= 1):
        raise ValueError(f"config '{name}' must be in (0, 1], got {value}")
    return value


def _path_field(data: dict, name: str, default: Path) -> Path:
    if name not in data:
        return default
    value = data[name]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"config '{name}' must be a non-empty string path")
    return Path(value)


def find_config(start: Path | None = None) -> Path | None:
    """Walk up from ``start`` (default: cwd) looking for ``.quotaguard.json``."""
    current = (start or Path.cwd()).resolve()
    for directory in (current, *current.parents):
        candidate = directory / CONFIG_FILENAME
        if candidate.is_file():
            return candidate
    return None


def load_config(path: Path | None = None, *, start_dir: Path | None = None) -> QuotaGuardConfig:
    """Load config from an explicit path, else search upward, else defaults.

    Defaults (no config file) anchor relative paths at the current directory.
    """
    config_path = Path(path) if path is not None else find_config(start_dir)
    if config_path is None:
        base = (start_dir or Path.cwd()).resolve()
        return QuotaGuardConfig(base_dir=base)
    if not config_path.is_file():
        raise FileNotFoundError(f"config file not found: {config_path}")
    config_path = config_path.resolve()
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {config_path}: {exc}") from exc
    return QuotaGuardConfig.from_dict(data, base_dir=config_path.parent)


def load_config_lenient(
    path: Path | None = None,
    *,
    start_dir: Path | None = None,
    warn_stream=None,
) -> QuotaGuardConfig:
    """Like :func:`load_config`, but a config that exists and is invalid falls
    back to defaults anchored at the config's directory, with a clear warning
    on stderr. Used by every CLI path that must never break an agent session;
    ``doctor`` uses the strict loader to surface the problem as a failure.
    """
    try:
        return load_config(path, start_dir=start_dir)
    except Exception as exc:
        located = Path(path) if path is not None else find_config(start_dir)
        base = located.resolve().parent if located is not None else (start_dir or Path.cwd()).resolve()
        print(
            f"[QuotaGuard] warning: ignoring invalid config {located} ({exc}); using defaults",
            file=warn_stream or sys.stderr,
        )
        return QuotaGuardConfig(base_dir=base)


def default_config_dict() -> dict:
    """Example config written by ``quotaguard init`` (paths stay relative)."""
    return QuotaGuardConfig().to_dict()
