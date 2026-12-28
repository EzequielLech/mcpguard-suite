"""Apply a profile: generate an eval-ready activation script + pin files.

Activation model (v0.1): ``use`` emits shell commands that set
``AGENTPROFILES_PROFILE``, point ``CLAUDE_CONFIG_DIR`` / ``CODEX_HOME`` at
the profile's own config dirs (unset when the profile does not declare
them, so switching is deterministic), and export the profile's validated
non-sensitive env vars. The profile's config dirs are created first; the
script is printed only after that succeeds, and printed to stdout alone so
``eval``/``Invoke-Expression`` never ingest warnings (those go to stderr).

``.agentprofile`` pin files contain **only** the canonical profile name.
"""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .store import ACTIVE_ENV_VAR, Profile, ProfileStore, StoreError, validate_profile_name

PIN_FILENAME = ".agentprofile"
SUPPORTED_SHELLS = ("powershell", "bash", "zsh")

_MANAGED_ENV = (ACTIVE_ENV_VAR, "CLAUDE_CONFIG_DIR", "CODEX_HOME")


@dataclass(frozen=True)
class ActivationResult:
    profile_name: str
    shell: str
    script: str
    created_dirs: tuple  # tuple[Path, ...]


def resolve_shell(value: str | None, *, environ=None, os_name: str | None = None) -> str:
    if value and value != "auto":
        if value not in SUPPORTED_SHELLS:
            raise StoreError(f"unsupported shell {value!r} (allowed: auto, {', '.join(SUPPORTED_SHELLS)})")
        return value
    os_name = os.name if os_name is None else os_name
    if os_name == "nt":
        return "powershell"
    shell_path = (environ if environ is not None else os.environ).get("SHELL", "")
    return "zsh" if Path(shell_path).name == "zsh" else "bash"


def _ps_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _sh_quote(value: str) -> str:
    return "'" + value.replace("'", "'\"'\"'") + "'"


def build_activation_script(profile: Profile, shell: str) -> str:
    if shell not in SUPPORTED_SHELLS:
        raise StoreError(f"unsupported shell {shell!r} (allowed: {', '.join(SUPPORTED_SHELLS)})")
    assignments = [(ACTIVE_ENV_VAR, profile.name)]
    for env_key, config_key in (("CLAUDE_CONFIG_DIR", "claude"), ("CODEX_HOME", "codex")):
        if config_key in profile.config_dirs:
            assignments.append((env_key, str(profile.config_dir_path(config_key).resolve())))
    for key in sorted(profile.env):
        assignments.append((key, profile.env[key]))
    unset_keys = [k for k in ("CLAUDE_CONFIG_DIR", "CODEX_HOME") if k not in {a for a, _ in assignments}]

    lines = [f"# agentprofiles: activate profile '{profile.name}' ({shell})"]
    if shell == "powershell":
        for key, value in assignments:
            lines.append(f"$env:{key} = {_ps_quote(value)}")
        for key in unset_keys:
            lines.append(f"Remove-Item Env:{key} -ErrorAction SilentlyContinue")
    else:  # bash / zsh share export/unset syntax
        for key, value in assignments:
            lines.append(f"export {key}={_sh_quote(value)}")
        for key in unset_keys:
            lines.append(f"unset {key}")
    return "\n".join(lines) + "\n"


def apply_profile(store: ProfileStore, name: str, shell: str) -> ActivationResult:
    profile = store.get(name)  # validates existence + manifest before any writes
    created = []
    for rel in profile.config_dirs.values():
        target = profile.dir_path / rel
        if not target.exists():
            target.mkdir(parents=True)
            created.append(target)
    script = build_activation_script(profile, shell)
    return ActivationResult(
        profile_name=profile.name,
        shell=shell,
        script=script,
        created_dirs=tuple(created),
    )


# --------------------------------------------------------------------- pinning

def locate_pin(start: Path | None = None) -> Path | None:
    current = (start or Path.cwd()).resolve()
    for directory in (current, *current.parents):
        candidate = directory / PIN_FILENAME
        if candidate.is_file():
            return candidate
    return None


def read_pin(pin_path: Path) -> str:
    """Canonical profile name from a pin file. Never echoes file content."""
    text = pin_path.read_text(encoding="utf-8", errors="replace").strip()
    return validate_profile_name(text)


def find_pin(start: Path | None = None) -> tuple[Path, str] | None:
    pin_path = locate_pin(start)
    if pin_path is None:
        return None
    return (pin_path, read_pin(pin_path))


def write_pin(directory: Path, canonical_name: str) -> Path:
    name = validate_profile_name(canonical_name)
    directory = Path(directory)
    dest = directory / PIN_FILENAME
    payload = f"{name}\n".encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(dir=directory, prefix=".agentprofile-", suffix=".tmp")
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
    return dest
