"""Command-line interface for spendguard.

Examples:
    python -m spendguard analyze fixtures/loop_infinite.json
    python -m spendguard analyze fixtures/loop_infinite.json --markdown
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from engine import VERSION, analyze


def _markdown(result: dict) -> str:
    lines = [
        f"# SpendGuard {result['risk_level'].upper()}",
        "",
        f"- Exposure: ${result['exposure_usd']:,.2f}",
        f"- Events: {result['summary']['events']} "
        f"(blocked {result['summary']['blocked']}, warned {result['summary']['warned']})",
        f"- Loops: {result['summary']['loops']}",
        "",
        "| # | Status | Tool | Amount | Rules |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for event in result["events"]:
        lines.append(
            f"| {event['index'] + 1} | {event['status']} | {event['tool']} | "
            f"${event['amount_usd']:,.2f} | {', '.join(event['rules']) or 'ok'} |"
        )
    if result["policy_diff"]["changes"]:
        lines += ["", "## Recommended policy changes", ""]
        for change in result["policy_diff"]["changes"]:
            lines.append(f"- `{change['rule']}`: {change['current']} -> {change['recommended']} ({change['reason']})")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="spendguard", description="Analyze agent spend/loop risk.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("analyze", help="analyze a JSON input file")
    run.add_argument("path", type=Path)
    run.add_argument("--format", choices=("json", "markdown"), default="json")

    sub.add_parser("version", help="print the version")

    args = parser.parse_args(argv)
    if args.cmd == "version":
        print(VERSION)
        return 0

    try:
        payload = json.loads(args.path.read_text(encoding="utf-8"))
        result = analyze(payload)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"spendguard: {exc}", file=sys.stderr)
        return 2

    print(_markdown(result) if args.format == "markdown" else json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
