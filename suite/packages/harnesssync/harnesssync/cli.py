"""HarnessSync CLI: init / sync [--check | --dry-run] / doctor.

``sync`` builds one deterministic plan (instruction targets + MCP targets)
and either writes it atomically, previews it (``--dry-run``), or verifies
byte-for-byte drift without writing anything (``--check``, exit 1 on drift).
``doctor`` validates config, includes and generated JSON/TOML read-only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from . import __version__
from .compiler import CompilerError, render_instructions, resolve_includes
from .config import (
    CONFIG_FILENAME,
    HarnessSyncConfig,
    example_config_dict,
    find_config,
    load_config,
)
from .mcp_sync import McpSourceError, build_mcp_outputs, load_mcp_source, validate_generated_mcp

EXAMPLE_AGENTS = """\
# Project instructions

Shared instructions for all coding agents working in this repository.

## Conventions

- Keep changes small and focused.
- Run the test suite before finishing a task.

## Reusing instructions

Put `@include <path>` on its own line to inline another Markdown file
(paths are relative to the file containing the directive). Included files
may themselves include others; cycles and paths escaping the repo are errors.
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="harnesssync",
        description="Compile one AGENTS.md + one MCP source into every coding-agent config.",
    )
    parser.add_argument("--version", action="version", version=f"harnesssync {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init", help="create AGENTS.md and .harnesssync.json examples if missing")

    sync = subparsers.add_parser("sync", help="compile instructions + MCP configs to all declared destinations")
    mode = sync.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify no drift; exit 1 listing stale files (CI gate)")
    mode.add_argument("--dry-run", action="store_true", help="print what would be written, write nothing")

    subparsers.add_parser("doctor", help="validate config, @include graph and generated JSON/TOML")
    return parser


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(errors="replace")
            except Exception:
                pass


def _relative(path: Path, base: Path) -> str:
    try:
        return path.relative_to(base).as_posix()
    except ValueError:
        return str(path)


def _atomic_write(dest: Path, payload: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=dest.parent, prefix=".harnesssync-", suffix=".tmp")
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


def _build_plan(config: HarnessSyncConfig) -> tuple[dict[Path, str], list[str]]:
    """dest absolute path -> content; plus non-fatal warnings (stderr material)."""
    warnings: list[str] = []
    plan: dict[Path, str] = {}

    resolved = resolve_includes(config.source_path, config.base_dir)
    for name, dest in config.instruction_destinations().items():
        plan[dest] = render_instructions(resolved.body, name)

    if config.mcp_targets:
        if not config.mcp_source_path.is_file():
            warnings.append(
                f"MCP source {_relative(config.mcp_source_path, config.base_dir)} not found; "
                "skipping MCP targets (create it or remove mcp.targets from .harnesssync.json)"
            )
        else:
            servers = load_mcp_source(config.mcp_source_path)
            existing_opencode_text = None
            opencode_dest = config.mcp_destinations().get("opencode")
            if opencode_dest is not None and opencode_dest.is_file():
                existing_opencode_text = opencode_dest.read_text(encoding="utf-8")
            outputs = build_mcp_outputs(
                servers,
                config.mcp_targets.keys(),
                existing_opencode_text=existing_opencode_text,
                source_name=config.mcp_source.as_posix(),
            )
            for target, content in outputs.items():
                validate_generated_mcp(content, target)
                plan[config.mcp_destinations()[target]] = content
    return plan, warnings


def cmd_init(_args: argparse.Namespace) -> int:
    cwd = Path.cwd().resolve()
    agents_path = cwd / "AGENTS.md"
    config_path = cwd / CONFIG_FILENAME
    try:
        if agents_path.exists():
            print(f"[skip] {agents_path.name} already exists")
        else:
            agents_path.write_text(EXAMPLE_AGENTS, encoding="utf-8")
            print(f"[init] wrote {agents_path.name}")
        if config_path.exists():
            print(f"[skip] {config_path.name} already exists")
        else:
            config_path.write_text(json.dumps(example_config_dict(), indent=2) + "\n", encoding="utf-8")
            print(f"[init] wrote {config_path.name}")
    except OSError as exc:
        print(f"[HarnessSync] error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    try:
        config = load_config()
        plan, warnings = _build_plan(config)
    except (CompilerError, McpSourceError, ValueError, OSError) as exc:
        print(f"[HarnessSync] error: {exc}", file=sys.stderr)
        return 1

    for warning in warnings:
        print(f"[HarnessSync] warning: {warning}", file=sys.stderr)
    base = config.base_dir

    if args.check:
        drift = []
        for dest, content in plan.items():
            existing = dest.read_bytes() if dest.is_file() else None
            if existing != content.encode("utf-8"):
                drift.append(dest)
        if drift:
            for dest in drift:
                print(f"DRIFT {_relative(dest, base)}", flush=True)
            print(f"[HarnessSync] {len(drift)} file(s) out of sync", file=sys.stderr)
            return 1
        print(f"[HarnessSync] OK: {len(plan)} file(s) in sync")
        return 0

    for dest in plan:
        if dest.exists() and not dest.is_file():
            print(f"[HarnessSync] error: destination exists and is not a file: {_relative(dest, base)}", file=sys.stderr)
            return 1

    try:
        for dest, content in plan.items():
            if args.dry_run:
                print(f"WOULD WRITE {_relative(dest, base)}")
            else:
                _atomic_write(dest, content.encode("utf-8"))
                print(f"WROTE {_relative(dest, base)}")
    except OSError as exc:
        print(f"[HarnessSync] error: {exc}", file=sys.stderr)
        return 1
    action = "would write" if args.dry_run else "wrote"
    print(f"[HarnessSync] {action} {len(plan)} file(s)")
    return 0


def cmd_doctor(_args: argparse.Namespace) -> int:
    failures = 0
    warnings = 0
    print("HarnessSync doctor")

    if sys.version_info >= (3, 10):
        print(f"[OK] python: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    else:
        failures += 1
        print(f"[FAIL] python: {sys.version.split()[0]} (HarnessSync requires >= 3.10)")

    config_path = find_config()
    if config_path is None:
        config = HarnessSyncConfig(base_dir=Path.cwd().resolve())
        print("[OK] config: no .harnesssync.json found; built-in defaults will be used")
    else:
        try:
            config = load_config(config_path)
            print(f"[OK] config: {config_path} is valid")
        except Exception as exc:
            failures += 1
            config = HarnessSyncConfig(base_dir=config_path.resolve().parent)
            print(f"[FAIL] config: {config_path}: {exc}")

    try:
        resolved = resolve_includes(config.source_path, config.base_dir)
        extra = len(resolved.source_files) - 1
        suffix = f" (+{extra} via @include)" if extra else ""
        print(f"[OK] instructions: {_relative(config.source_path, config.base_dir)} compiles{suffix}")
    except Exception as exc:
        failures += 1
        print(f"[FAIL] instructions: {exc}")

    if config.mcp_targets:
        if not config.mcp_source_path.is_file():
            warnings += 1
            print(
                f"[WARN] mcp: {_relative(config.mcp_source_path, config.base_dir)} not found; "
                "MCP targets will be skipped until it exists"
            )
        else:
            try:
                servers = load_mcp_source(config.mcp_source_path)
                existing_opencode_text = None
                opencode_dest = config.mcp_destinations().get("opencode")
                if opencode_dest is not None and opencode_dest.is_file():
                    existing_opencode_text = opencode_dest.read_text(encoding="utf-8")
                outputs = build_mcp_outputs(
                    servers,
                    config.mcp_targets.keys(),
                    existing_opencode_text=existing_opencode_text,
                    source_name=config.mcp_source.as_posix(),
                )
                for target, content in outputs.items():
                    validate_generated_mcp(content, target)
                print(
                    f"[OK] mcp: {_relative(config.mcp_source_path, config.base_dir)} valid "
                    f"({len(servers)} server(s)); generated configs parse cleanly: {', '.join(outputs)}"
                )
            except Exception as exc:
                failures += 1
                print(f"[FAIL] mcp: {exc}")

    for label, destinations in (
        ("instructions", config.instruction_destinations()),
        ("mcp", config.mcp_destinations()),
    ):
        for dest in destinations.values():
            if dest.exists() and not dest.is_file():
                failures += 1
                print(f"[FAIL] {label} destination is not a file: {_relative(dest, config.base_dir)}")

    print(f"doctor: {'FAIL' if failures else 'OK'} ({failures} failure(s), {warnings} warning(s))")
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = {"init": cmd_init, "sync": cmd_sync, "doctor": cmd_doctor}[args.command]
    return int(handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
