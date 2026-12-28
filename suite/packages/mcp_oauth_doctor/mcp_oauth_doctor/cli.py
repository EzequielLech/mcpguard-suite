"""mcp-oauth-doctor CLI: scan / fix / doctor.

Exit codes: ``scan``/``doctor`` return 1 when error-severity findings exist,
else 0 (warnings alone pass). ``fix`` returns 1 when errors remain after
fixing (or on fix failure); ``--dry-run`` always previews with exit 0 unless
the inputs cannot even be analyzed. Missing explicit ``--config`` paths
return 2. Nothing here ever prints token/secret values.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .fixer import FixerError, apply_fixes
from .scanner import ScanReport, _display_path, default_config_candidates, resolve_config_paths, scan_configs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mcp-oauth-doctor",
        description="Diagnose and safely fix OAuth/token mistakes in MCP client configs.",
    )
    parser.add_argument("--version", action="version", version=f"mcp-oauth-doctor {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan = subparsers.add_parser("scan", help="scan MCP configs and report findings (redacted)")
    scan.add_argument("--config", action="append", default=None, metavar="PATH",
                      help="config file or directory (repeatable; default: auto-discover)")
    scan.add_argument("--json", action="store_true", help="emit the report as JSON on stdout")

    fix = subparsers.add_parser("fix", help="apply safe fixes (resource trailing slash) with .bak backup")
    fix.add_argument("--config", action="append", default=None, metavar="PATH",
                     help="config file or directory (repeatable; default: auto-discover)")
    fix.add_argument("--dry-run", action="store_true", help="show what would be fixed; write nothing")

    subparsers.add_parser("doctor", help="environment check + scan of auto-discovered configs")
    return parser


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(errors="replace")
            except Exception:
                pass


def _resolve_or_error(values):
    """Return (paths, display_map) or raise FileNotFoundError."""
    paths = resolve_config_paths(values) if values else default_config_candidates()
    return paths, {_display_path(p): p for p in paths}


def _print_report(report: ScanReport, title: str) -> None:
    print(f"MCP OAuth Doctor - {title}")
    print(f"Configs scanned: {len(report.configs)}")
    for config in report.configs:
        print(f"  {config}")
    print(f"Servers scanned: {report.servers_scanned}")
    print(f"Findings: {report.error_count} error(s), {report.warn_count} warn(s), {report.info_count} info")
    if not report.findings:
        print("No issues found.")
    for finding in report.findings:
        location_parts = []
        if finding.config_path:
            location_parts.append(finding.config_path)
        if finding.server_name:
            location_parts.append(f"server={finding.server_name}")
        if finding.field:
            location_parts.append(f"field={finding.field}")
        location = (" ".join(location_parts) + ": ") if location_parts else ""
        print(f"[{finding.severity.upper()}] {finding.code} {location}{finding.message}")
    print(f"Result: {'FAIL' if report.error_count else 'PASS'}")


def cmd_scan(args: argparse.Namespace) -> int:
    try:
        paths, _display_map = _resolve_or_error(args.config)
    except FileNotFoundError as exc:
        print(f"[mcp-oauth-doctor] error: {exc}", file=sys.stderr)
        return 2
    report = scan_configs(paths)
    if args.json:
        sys.stdout.write(json.dumps(report.to_dict(), indent=2, ensure_ascii=False, sort_keys=True) + "\n")
    else:
        _print_report(report, "scan")
    return 1 if report.error_count else 0


def cmd_fix(args: argparse.Namespace) -> int:
    try:
        paths, display_map = _resolve_or_error(args.config)
    except FileNotFoundError as exc:
        print(f"[mcp-oauth-doctor] error: {exc}", file=sys.stderr)
        return 2
    if not paths:
        print("[mcp-oauth-doctor] warning: no MCP config files found to fix", file=sys.stderr)
        return 0

    report = scan_configs(paths)
    try:
        result = apply_fixes(report.findings, config_paths=display_map, dry_run=args.dry_run)
    except (FixerError, OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"[mcp-oauth-doctor] error: {exc}", file=sys.stderr)
        return 1

    verb = "WOULD FIX" if args.dry_run else "FIX"
    for record in result.records:
        print(f"{verb} {record.config_path} server={record.server_name} field={record.field}: "
              "remove trailing slash from resource URL")
    for backup in result.backups:
        print(f"backup: {backup}")
    if not result.records:
        print("[mcp-oauth-doctor] nothing to fix")

    if args.dry_run:
        return 0
    remaining = scan_configs(paths)
    if remaining.error_count:
        print(f"[mcp-oauth-doctor] {remaining.error_count} error finding(s) remain after fix (run scan)", file=sys.stderr)
        return 1
    return 0


def cmd_doctor(_args: argparse.Namespace) -> int:
    print("MCP OAuth Doctor - doctor")
    if sys.version_info >= (3, 10):
        print(f"[OK] python: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    else:
        print(f"[FAIL] python: {sys.version.split()[0]} (requires >= 3.10)")
        return 1

    paths = default_config_candidates()
    if not paths:
        print("[WARN] configs: no MCP config files found in cwd or home (expected e.g. .mcp.json, .cursor/mcp.json, .codex/config.toml)")
        print("doctor: OK (0 failures, 1 warning)")
        return 0
    report = scan_configs(paths)
    _print_report(report, "doctor")
    return 1 if report.error_count else 0


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = {"scan": cmd_scan, "fix": cmd_fix, "doctor": cmd_doctor}[args.command]
    return int(handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
