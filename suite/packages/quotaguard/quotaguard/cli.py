"""QuotaGuard CLI: init / hook / hook-json / snippet / report / clean.

Fail-open philosophy: ``hook`` emits the (compressed) tool output and returns
0 even on WARN, so an agent flow is never broken by the guard. Only
``--strict`` turns EXCEEDED into exit code 2. Unexpected internal errors in
``hook`` also fail open (raw output to stdout, error to stderr) unless
``--strict`` is set. ``hook-json`` follows the same rule for native
Claude Code / Codex PostToolUse payloads: invalid JSON or text-less payloads
pass through unchanged.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from . import __version__
from .adapters import SUPPORTED_FORMATS, process_hook_payload, serialize_payload
from .compressor import compress_output
from .config import (
    CONFIG_FILENAME,
    QuotaGuardConfig,
    default_config_dict,
    find_config,
    load_config,
    load_config_lenient,
)
from .ledger import (
    STATUS_EXCEEDED,
    STATUS_OK,
    append_result,
    iter_entries,
    scan_usage_totals,
    status_for_tokens,
    summarize_entries,
    top_tools,
    usage_percent,
)


def _positive_int(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be >= 1")
    return value


def _non_negative_int(text: str) -> int:
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("must be >= 0")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="quotaguard",
        description="Local-first guard against exhausting Claude Code / Codex / OpenCode quotas.",
    )
    parser.add_argument("--version", action="version", version=f"quotaguard {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init", help="write a sample .quotaguard.json in the current directory")

    hook = subparsers.add_parser("hook", help="read tool output from stdin, compress it, log it")
    hook.add_argument("--tool", required=True, help="tool name recorded in the ledger / artifact filename")
    hook.add_argument("--task", default=None, help="task id for aggregation (default: 'default')")
    hook.add_argument("--strict", action="store_true", help="exit 2 when a budget is EXCEEDED")

    hook_json = subparsers.add_parser(
        "hook-json",
        help="read a native PostToolUse JSON payload from stdin, compress its tool output, emit JSON",
    )
    hook_json.add_argument(
        "--tool-format",
        choices=list(SUPPORTED_FORMATS),
        default="claude",
        help="payload flavour to parse (default: claude)",
    )
    hook_json.add_argument("--task", default=None, help="task id for aggregation (default: 'default')")
    hook_json.add_argument("--strict", action="store_true", help="exit 2 when a budget is EXCEEDED")

    subparsers.add_parser("snippet", help="print copy-paste hook config blocks (Claude Code / Codex / OpenCode)")

    subparsers.add_parser("doctor", help="validate config, ledger and artifacts dir on this machine")

    report = subparsers.add_parser("report", help="print token-estimate summary from the ledger")
    report.add_argument("--days", type=_positive_int, default=1, help="days to include, today included (default: 1)")

    clean = subparsers.add_parser("clean", help="delete artifacts older than N days")
    clean.add_argument(
        "--older-than-days",
        type=_non_negative_int,
        default=7,
        help="remove artifacts whose mtime is older than this many days (default: 7)",
    )
    return parser


def _repo_name(config: QuotaGuardConfig) -> str:
    return config.base_dir.name or str(config.base_dir)


def _fmt_budget(used: int, budget: int, status: str) -> str:
    if budget <= 0:
        return f"{used:,} / unlimited [{status}]"
    percent = usage_percent(used, budget)
    return f"{used:,} / {budget:,} ({percent:.1f}%) [{status}]"


def cmd_init(_args: argparse.Namespace) -> int:
    target = Path.cwd() / CONFIG_FILENAME
    if target.exists():
        print(f"[QuotaGuard] {target} already exists; refusing to overwrite", file=sys.stderr)
        return 1
    target.write_text(json.dumps(default_config_dict(), indent=2) + "\n", encoding="utf-8")
    print(f"[QuotaGuard] wrote {target}")
    return 0


def _configure_stdio() -> None:
    """Never crash on unencodable output (e.g. emoji on a cp1252 console):
    stdout/stderr fall back to replacement characters instead of raising."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(errors="replace")
            except Exception:
                pass


def _read_stdin_text() -> str:
    stream = sys.stdin
    reconfigure = getattr(stream, "reconfigure", None)
    if callable(reconfigure):
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass
    return stream.read()


def cmd_hook(args: argparse.Namespace) -> int:
    raw_output = _read_stdin_text()
    strict = bool(args.strict)
    try:
        config = load_config_lenient()
        result = compress_output(args.tool, raw_output, config)
        task_id = (args.task or "").strip() or "default"
        ledger_path = config.resolved_ledger_path
        append_result(ledger_path, result, repo=_repo_name(config), task_id=task_id, tool_name=args.tool)

        daily_used, task_used = scan_usage_totals(ledger_path, task_id)
        daily_status = status_for_tokens(daily_used, config.daily_budget_tokens, config.warn_ratio)
        task_status = status_for_tokens(task_used, config.task_budget_tokens, config.warn_ratio)

        sys.stdout.write(result.output_text)

        exceeded = False
        if daily_status != STATUS_OK:
            print(
                f"[QuotaGuard] {daily_status}: daily budget "
                + _fmt_budget(daily_used, config.daily_budget_tokens, daily_status),
                file=sys.stderr,
            )
            exceeded = exceeded or daily_status == STATUS_EXCEEDED
        if task_status != STATUS_OK:
            print(
                f"[QuotaGuard] {task_status}: task '{task_id}' budget "
                + _fmt_budget(task_used, config.task_budget_tokens, task_status),
                file=sys.stderr,
            )
            exceeded = exceeded or task_status == STATUS_EXCEEDED
        return 2 if (strict and exceeded) else 0
    except Exception as exc:  # fail open: never break the caller's flow (unless --strict)
        sys.stdout.write(raw_output)
        print(f"[QuotaGuard] error (passing output through unchanged): {exc}", file=sys.stderr)
        return 2 if strict else 0


SNIPPET = '''\
# Claude Code - paste into .claude/settings.json (merge into existing "hooks" if present)
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "quotaguard hook-json --tool-format claude"
          }
        ]
      }
    ]
  }
}

# Codex / OpenCode - PowerShell (add to $PROFILE)
function quotaguard-hook {
    $input | quotaguard hook-json --tool-format codex
}

# Codex / OpenCode - bash (add to ~/.bashrc)
quotaguard-hook() {
  quotaguard hook-json --tool-format codex
}

# Usage:  my-tool | quotaguard-hook
'''


def cmd_snippet(_args: argparse.Namespace) -> int:
    sys.stdout.write(SNIPPET)
    return 0


def cmd_hook_json(args: argparse.Namespace) -> int:
    raw_input = _read_stdin_text()
    strict = bool(args.strict)
    try:
        payload = json.loads(raw_input)
    except (json.JSONDecodeError, RecursionError):
        # Safe fallback: not JSON (or absurdly deep nesting) -> pass stdin through untouched.
        sys.stdout.write(raw_input)
        print("[QuotaGuard] hook-json: invalid JSON input, passing through unchanged", file=sys.stderr)
        return 0

    try:
        config = load_config_lenient()
        task_id = (args.task or "").strip() or "default"
        result = process_hook_payload(payload, config, tool_format=args.tool_format, task_id=task_id)

        sys.stdout.write(serialize_payload(result.output_payload) + "\n")

        exceeded = False
        if result.daily_status != STATUS_OK:
            print(
                f"[QuotaGuard] {result.daily_status}: daily budget "
                + _fmt_budget(result.daily_used_est, config.daily_budget_tokens, result.daily_status),
                file=sys.stderr,
            )
            exceeded = exceeded or result.daily_status == STATUS_EXCEEDED
        if result.task_status != STATUS_OK:
            print(
                f"[QuotaGuard] {result.task_status}: task '{task_id}' budget "
                + _fmt_budget(result.task_used_est, config.task_budget_tokens, result.task_status),
                file=sys.stderr,
            )
            exceeded = exceeded or result.task_status == STATUS_EXCEEDED
        return 2 if (strict and exceeded) else 0
    except Exception as exc:  # fail open: raw input out (re-serializing could itself fail), error to stderr
        sys.stdout.write(raw_input)
        print(f"[QuotaGuard] error (passing payload through unchanged): {exc}", file=sys.stderr)
        return 2 if strict else 0


def cmd_report(args: argparse.Namespace) -> int:
    config = load_config_lenient()
    try:
        summary = summarize_entries(iter_entries(config.resolved_ledger_path), config, days=args.days)
    except (ValueError, FileNotFoundError, OSError) as exc:
        print(f"[QuotaGuard] error: {exc}", file=sys.stderr)
        return 1
    today = summary.today
    from datetime import timedelta

    period_start = today - timedelta(days=args.days - 1)
    period_label = str(today) if args.days == 1 else f"{period_start} .. {today}"

    print("QuotaGuard report")
    print(f"Period (est., chars/4): {period_label} ({args.days} day(s), UTC)")
    print(f"Ledger entries: {summary.period_entries}")
    print(f"Tokens seen (raw est.): {summary.period_raw_tokens_est:,}")
    print(f"Tokens consumed (compressed est.): {summary.period_compressed_tokens_est:,}")
    print(f"Tokens saved (est.): {summary.period_saved_tokens_est:,}")
    print(f"Daily budget (today): {_fmt_budget(summary.today_compressed_tokens_est, config.daily_budget_tokens, summary.daily_status)}")
    if args.days > 1 and config.daily_budget_tokens > 0:
        period_budget = config.daily_budget_tokens * args.days
        period_status = status_for_tokens(
            summary.period_compressed_tokens_est, period_budget, config.warn_ratio
        )
        print(
            f"Period vs {args.days} x daily budget: "
            + _fmt_budget(summary.period_compressed_tokens_est, period_budget, period_status)
        )

    print("\nTop tools by tokens consumed (compressed est.):")
    rows = top_tools(summary, limit=5)
    if not rows:
        print("  (no entries in period)")
    else:
        header = ("#", "tool", "raw", "consumed", "saved", "entries")
        table = [header] + [
            (str(i), tool, f"{raw:,}", f"{consumed:,}", f"{saved:,}", str(count))
            for i, (tool, raw, consumed, saved, count) in enumerate(rows, start=1)
        ]
        widths = [max(len(row[c]) for row in table) for c in range(len(header))]
        for row in table:
            print("  " + "  ".join(row[c].ljust(widths[c]) for c in range(len(header))))
    return 0


def _nearest_existing_ancestor(path: Path) -> Path:
    current = path
    while not current.exists() and current.parent != current:
        current = current.parent
    return current


def cmd_doctor(_args: argparse.Namespace) -> int:
    failures = 0
    print("QuotaGuard doctor")

    if sys.version_info >= (3, 10):
        print(f"[OK] python: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    else:
        failures += 1
        print(f"[FAIL] python: {sys.version.split()[0]} (QuotaGuard requires >= 3.10)")

    config_path = find_config()
    if config_path is None:
        config = QuotaGuardConfig(base_dir=Path.cwd().resolve())
        print("[OK] config: no .quotaguard.json found; built-in defaults will be used")
    else:
        try:
            config = load_config(config_path)
            print(f"[OK] config: {config_path} is valid")
        except Exception as exc:
            failures += 1
            config = QuotaGuardConfig(base_dir=config_path.resolve().parent)
            print(f"[FAIL] config: {config_path}: {exc}")

    ledger_path = config.resolved_ledger_path
    if not ledger_path.exists():
        print(f"[OK] ledger: {ledger_path} (missing; will be created on first hook)")
    else:
        try:
            count = sum(1 for _ in iter_entries(ledger_path))
            print(f"[OK] ledger: {ledger_path} ({count} valid entries)")
        except Exception as exc:
            failures += 1
            print(f"[FAIL] ledger: {ledger_path}: {exc}")

    artifacts_dir = config.resolved_artifacts_dir
    if artifacts_dir.exists() and not artifacts_dir.is_dir():
        failures += 1
        print(f"[FAIL] artifacts: {artifacts_dir} exists but is not a directory")
    elif artifacts_dir.exists() and not os.access(artifacts_dir, os.W_OK):
        failures += 1
        print(f"[FAIL] artifacts: {artifacts_dir} is not writable")
    elif artifacts_dir.exists():
        print(f"[OK] artifacts: {artifacts_dir} exists and is writable")
    else:
        ancestor = _nearest_existing_ancestor(artifacts_dir)
        if not os.access(ancestor, os.W_OK):
            failures += 1
            print(f"[FAIL] artifacts: {artifacts_dir} missing and nearest existing ancestor {ancestor} is not writable")
        else:
            print(f"[OK] artifacts: {artifacts_dir} (missing; will be created on first truncation)")

    print(f"doctor: {'FAIL' if failures else 'OK'} ({failures} failure(s))")
    return 1 if failures else 0


def cmd_clean(args: argparse.Namespace) -> int:
    config = load_config_lenient()

    artifacts_dir = config.resolved_artifacts_dir.resolve()
    base_dir = config.base_dir.resolve()
    if artifacts_dir == base_dir or artifacts_dir == artifacts_dir.anchor:
        print(
            f"[QuotaGuard] error: refusing to clean '{artifacts_dir}' "
            "(artifacts_dir must be a dedicated subdirectory, not the repo/root)",
            file=sys.stderr,
        )
        return 1

    if not artifacts_dir.is_dir():
        print(f"[QuotaGuard] nothing to clean: {artifacts_dir} does not exist")
        return 0

    cutoff = time.time() - args.older_than_days * 86_400
    removed = 0
    for path in sorted(artifacts_dir.rglob("*"), reverse=True):
        if path.is_file() and path.stat().st_mtime < cutoff:
            path.unlink()
            removed += 1
    print(f"[QuotaGuard] removed {removed} artifact file(s) older than {args.older_than_days} day(s) from {artifacts_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = {
        "init": cmd_init,
        "hook": cmd_hook,
        "hook-json": cmd_hook_json,
        "snippet": cmd_snippet,
        "doctor": cmd_doctor,
        "report": cmd_report,
        "clean": cmd_clean,
    }[args.command]
    return int(handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
