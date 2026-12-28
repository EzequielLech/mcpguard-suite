"""AgentProfiles CLI: create / list / use / pin / doctor.

Output discipline: ``use`` writes *only* the activation script to stdout
(so shell eval is safe); every warning goes to stderr. No command ever
prints env values from a manifest or the contents of a ``.agentprofile``.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import __version__
from .store import (
    ACTIVE_ENV_VAR,
    TEMPLATES,
    ProfileStore,
    StoreError,
    collect_profile_mcp_urls,
    duplicate_warning_lines,
    find_duplicate_mcp_urls,
    validate_profile_name,
)
from .switcher import (
    SUPPORTED_SHELLS,
    apply_profile,
    find_pin,
    locate_pin,
    read_pin,
    resolve_shell,
    write_pin,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agentprofiles",
        description="Switch work/personal/client AI-agent identities with one command.",
    )
    parser.add_argument("--version", action="version", version=f"agentprofiles {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    create = subparsers.add_parser("create", help="create a new profile")
    create.add_argument("name", help="profile name (letters/digits/-/_ , starting alphanumeric)")
    create.add_argument("--template", choices=list(TEMPLATES), default="empty")
    create.add_argument("--description", default=None, help="optional manifest description")

    subparsers.add_parser("list", help="list profiles, marking active/pinned ones")

    use = subparsers.add_parser("use", help="print eval-ready activation commands for the current shell")
    use.add_argument("name", help="profile name to activate in this shell session")
    use.add_argument(
        "--shell",
        choices=["auto", *SUPPORTED_SHELLS],
        default="auto",
        help="target shell for the script (default: auto-detect)",
    )

    pin = subparsers.add_parser("pin", help="pin a profile for this repo by writing .agentprofile (name only)")
    pin.add_argument("name", help="profile name to pin")

    subparsers.add_parser("doctor", help="validate store, pin, MCP duplicates and paths")
    return parser


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(errors="replace")
            except Exception:
                pass


def _error(exc: Exception) -> int:
    print(f"[agentprofiles] error: {exc}", file=sys.stderr)
    return 1


def _pin_state():
    """(pin_path|None, canonical_name|None, invalid_bool) -- never echoes content."""
    pin_path = locate_pin()
    if pin_path is None:
        return (None, None, False)
    try:
        return (pin_path, read_pin(pin_path), False)
    except Exception:
        return (pin_path, None, True)


def _active_name() -> str | None:
    raw = os.environ.get(ACTIVE_ENV_VAR, "").strip()
    if not raw:
        return None
    try:
        return validate_profile_name(raw)
    except StoreError:
        return None


def cmd_create(args: argparse.Namespace) -> int:
    store = ProfileStore()
    try:
        profile = store.create(args.name, description=args.description, template=args.template)
    except (StoreError, OSError) as exc:
        return _error(exc)
    print(f"[agentprofiles] created profile '{profile.name}' at {profile.dir_path}")
    print(f"[agentprofiles] activate with: agentprofiles use {profile.name}")
    return 0


def cmd_list(_args: argparse.Namespace) -> int:
    store = ProfileStore()
    try:
        profiles = store.list_profiles()
    except (StoreError, OSError) as exc:
        return _error(exc)

    _pin_path, pinned_name, pin_invalid = _pin_state()
    if pin_invalid:
        print("[agentprofiles] warning: invalid .agentprofile in this repo (run: agentprofiles doctor)", file=sys.stderr)
    active_name = _active_name()

    if not profiles:
        print(f"(no profiles yet — create one with: agentprofiles create <name>)")
        return 0
    for profile in profiles:
        markers = []
        if profile.name == active_name:
            markers.append("[active]")
        if profile.name == pinned_name:
            markers.append("[pinned]")
        marker_text = (" " + " ".join(markers)) if markers else ""
        agents = ", ".join(sorted(profile.config_dirs)) or "no config dirs"
        description = f" — {profile.description}" if profile.description else ""
        print(f"  {profile.name}{marker_text}  ({agents}){description}")

    try:
        for line in duplicate_warning_lines(find_duplicate_mcp_urls(store, profiles)):
            print(f"[agentprofiles] warning: {line}", file=sys.stderr)
    except (StoreError, OSError) as exc:
        print(f"[agentprofiles] warning: could not scan MCP snippets: {exc}", file=sys.stderr)
    return 0


def cmd_use(args: argparse.Namespace) -> int:
    store = ProfileStore()
    try:
        shell = resolve_shell(args.shell)
        result = apply_profile(store, args.name, shell)
    except (StoreError, OSError) as exc:
        return _error(exc)

    try:
        duplicates = [
            d for d in find_duplicate_mcp_urls(store) if any(r.profile == result.profile_name for r in d.refs)
        ]
        for line in duplicate_warning_lines(duplicates):
            print(f"[agentprofiles] warning: {line}", file=sys.stderr)
    except (StoreError, OSError) as exc:
        print(f"[agentprofiles] warning: could not scan MCP snippets: {exc}", file=sys.stderr)

    sys.stdout.write(result.script)
    return 0


def cmd_pin(args: argparse.Namespace) -> int:
    store = ProfileStore()
    try:
        profile = store.get(args.name)  # must exist; canonicalizes the name
        dest = write_pin(Path.cwd(), profile.name)
    except (StoreError, OSError) as exc:
        return _error(exc)
    print(f"[agentprofiles] pinned '{profile.name}' in {dest} (profile name only; no secrets)")
    return 0


def cmd_doctor(_args: argparse.Namespace) -> int:
    failures = 0
    warnings = 0
    print("AgentProfiles doctor")
    store = ProfileStore()

    if sys.version_info >= (3, 10):
        print(f"[OK] python: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    else:
        failures += 1
        print(f"[FAIL] python: {sys.version.split()[0]} (AgentProfiles requires >= 3.10)")

    root = store.root
    if root.exists() and not root.is_dir():
        failures += 1
        print(f"[FAIL] store: {root} exists but is not a directory")
    elif not root.exists():
        print(f"[OK] store: {root} (missing; will be created on first create)")
    elif not os.access(root, os.W_OK):
        failures += 1
        print(f"[FAIL] store: {root} is not writable")
    else:
        print(f"[OK] store: {root} exists and is writable")

    valid_profiles = []
    for directory in store.iter_profile_dirs():
        try:
            profile = store.get(directory.name)
        except Exception as exc:
            failures += 1
            print(f"[FAIL] profile '{directory.name}': {exc}")
            continue
        valid_profiles.append(profile)
        for key, rel in sorted(profile.config_dirs.items()):
            target = profile.dir_path / rel
            if not target.exists():
                warnings += 1
                print(f"[WARN] profile '{profile.name}': config dir '{key}' missing ({rel.as_posix()}); created on use")
            elif not target.is_dir():
                failures += 1
                print(f"[FAIL] profile '{profile.name}': config dir '{key}' is not a directory")
        for snippet in profile.mcp_snippets:
            target = profile.dir_path / snippet.path
            if not target.is_file():
                failures += 1
                print(f"[FAIL] profile '{profile.name}': MCP snippet '{snippet.name}' declared but missing ({snippet.path.as_posix()})")
    print(f"[OK] profiles: {len(valid_profiles)} valid profile(s) under {store.profiles_dir}")

    pin_path, pinned_name, pin_invalid = _pin_state()
    if pin_path is None:
        print("[OK] pin: no .agentprofile found for this repo")
    elif pin_invalid:
        failures += 1
        print(f"[FAIL] pin: {pin_path} does not contain a valid profile name")
    elif not store.exists(pinned_name):
        failures += 1
        print(f"[FAIL] pin: {pin_path} pins missing profile '{pinned_name}'")
    else:
        print(f"[OK] pin: {pin_path} pins profile '{pinned_name}'")

    raw_active = os.environ.get(ACTIVE_ENV_VAR, "").strip()
    if raw_active:
        try:
            active = validate_profile_name(raw_active)
        except StoreError:
            warnings += 1
            print(f"[WARN] active: {ACTIVE_ENV_VAR} is set but invalid (value not shown)")
        else:
            if store.exists(active):
                print(f"[OK] active: {ACTIVE_ENV_VAR}='{active}'")
            else:
                warnings += 1
                print(f"[WARN] active: {ACTIVE_ENV_VAR}='{active}' but that profile does not exist")

    try:
        for profile in valid_profiles:
            collect_profile_mcp_urls(profile)  # raises on invalid snippet JSON
        duplicates = find_duplicate_mcp_urls(store, valid_profiles)
        for line in duplicate_warning_lines(duplicates):
            warnings += 1
            print(f"[WARN] duplicate MCP URL: {line}")
        if not duplicates:
            print("[OK] mcp: no duplicate MCP connector URLs across profiles")
    except Exception as exc:
        failures += 1
        print(f"[FAIL] mcp: could not scan snippets: {exc}")

    print(f"doctor: {'FAIL' if failures else 'OK'} ({failures} failure(s), {warnings} warning(s))")
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = {
        "create": cmd_create,
        "list": cmd_list,
        "use": cmd_use,
        "pin": cmd_pin,
        "doctor": cmd_doctor,
    }[args.command]
    return int(handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
