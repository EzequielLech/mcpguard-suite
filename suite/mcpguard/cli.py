"""Unified front door for the suite.

`mcpguard` is one CLI over four focused tools, so a developer installs one
thing and gets: sync, OAuth/token diagnosis, quota/context guard, and profile
management. Each sub-command delegates to the original implementation (no logic
duplication); only the surface, entitlement checks and aggregation are new.
"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .license import PRO_FEATURES, make_license, parse_license
from .pro import PRO_UPSELL, Pro, ProFeatureError, current_license, reset_cache

__all__ = ["main", "build_parser"]

# tool -> (import name, default sub-command when none is given)
TOOLS = {
    "sync": ("harnesssync", "sync"),
    "oauth": ("mcp_oauth_doctor", None),
    "quota": ("quotaguard", None),
    "profiles": ("agentprofiles", None),
}


def _import_tool(tool: str):
    from .tooling import resolve_tool

    try:
        return resolve_tool(tool)
    except ImportError as exc:
        raise SystemExit(
            f"'{tool}' is not installed in this environment ({exc}). "
            "Install the suite with `pip install mcpguard-suite` (which bundles all four tools) "
            "or run `mcpguard doctor` to see what is missing."
        ) from exc


def _dispatch(tool: str, sub: str | None, rest: list[str]) -> int:
    mod = _import_tool(tool)
    _, default_sub = TOOLS[tool]
    argv = [sub or default_sub or "--help"] + rest
    main = getattr(mod, "main", None) or getattr(mod, "cli").main
    return main(argv)


def _cmd_doctor(args) -> int:
    from .report import collect, render

    lic = current_license(args.license_file)
    data = collect(
        {
            "active": lic is not None,
            "tier": lic.payload.get("tier") if lic else "free",
            "features": sorted(lic.features) if lic else [],
        }
    )
    print(render(data, "md"))
    return 0 if data["healthy"] else 1


def _cmd_report(args) -> int:
    from .report import REPORT_FEATURE, collect, render

    pro = Pro(current_license(args.license_file))
    if not pro.allow(REPORT_FEATURE):
        raise ProFeatureError(
            "'reports' is a Pro/Team feature. It adds a JSON/Markdown report across all tools.",
            feature=REPORT_FEATURE,
        )
    lic = pro.license
    assert lic is not None
    data = collect(
        {
            "active": True,
            "tier": lic.payload.get("tier"),
            "features": sorted(lic.features),
            "holder": lic.payload.get("holder", ""),
        }
    )
    text = render(data, args.format)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"wrote {args.out}")
    else:
        print(text, end="" if args.format == "json" else "\n")
    return 0


def _cmd_team(args) -> int:
    """`mcpguard team init|check` — policy enforcement is Pro/Team."""
    from .team import check_policy, load_policy, write_policy

    if args.action == "init":
        path = write_policy(args.policy)
        print(f"policy written: {path}")
        print("edit it, then run: mcpguard team check")
        return 0

    pro = Pro(current_license(getattr(args, "license_file", None)))
    if not pro.allow("team_policy"):
        raise ProFeatureError(
            "'team_policy' is a Pro/Team feature. It adds a CI gate and team policy files.",
            feature="team_policy",
        )

    try:
        policy = load_policy(args.policy)
    except (OSError, ValueError) as exc:
        print(f"team check: {exc}", file=sys.stderr)
        return 2

    result = check_policy(policy, args.config or ["."])
    if result["violations"]:
        for violation in result["violations"]:
            print(f"{violation['path']}\t{violation['server'] or '-'}\t{violation['rule']}\t{violation['message']}")
        print(f"\n{result['scanned_configs']} config(s) scanned, {len(result['violations'])} violation(s).")
        return 1

    print(f"OK: {result['scanned_configs']} config(s) conform to the team policy.")
    if result["skipped_configs"]:
        print(f"skipped (unsupported/unreadable): {len(result['skipped_configs'])}")
    return 0


def _cmd_license(args) -> int:
    if args.license_action == "info":
        lic = current_license(args.license_file)
        if lic is None:
            print("License: free tier (no valid license found).")
            print(f"Pro/Team features available after unlock: {', '.join(sorted(PRO_FEATURES))}")
            print("Buy/activate: `mcpguard license info --help` or see the landing page.")
            return 0
        print(f"License: {lic.payload.get('tier', 'pro')} (valid)")
        print(f"  holder : {lic.payload.get('holder', '-')}")
        print(f"  issued : {lic.payload.get('issued', '-')}")
        print(f"  expires: {lic.payload.get('expires') or 'never'}")
        print(f"  features: {', '.join(sorted(lic.features))}")
        return 0
    if args.license_action == "verify":
        try:
            lic = parse_license(args.key)
        except Exception as exc:  # noqa: BLE001 - user-facing message
            print(f"invalid license: {exc}", file=sys.stderr)
            return 2
        print(f"valid license: tier={lic.payload.get('tier')} features={sorted(lic.features)}")
        return 0
    if args.license_action == "create":
        # Vendor-only: mints a license. Requires a signing seed on this machine.
        features = {f.strip() for f in args.features.split(",") if f.strip()}
        unknown = features - PRO_FEATURES - {"all"}
        if unknown:
            print(f"unknown feature(s): {', '.join(sorted(unknown))}", file=sys.stderr)
            return 2
        if not features:
            print("pass --features (e.g. reports,sync_multi_env) or --features all", file=sys.stderr)
            return 2
        try:
            key = make_license(features, holder=args.holder, expires=args.expires)
        except Exception as exc:  # noqa: BLE001
            print(f"cannot create license: {exc}", file=sys.stderr)
            print("set MCPG_VENDOR_KEY_HEX or MCPG_VENDOR_KEY_FILE to the vendor signing key.", file=sys.stderr)
            return 2
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(key + "\n")
            print(f"wrote license to {args.out}")
        else:
            print(key)
        return 0
    if args.license_action == "keygen":
        from .ed25519 import generate_keypair
        from .license import VENDOR_PUBLIC_KEY_HEX

        seed, pub = generate_keypair()
        print("NEW vendor keypair generated.")
        print(f"public key (update license.VENDOR_PUBLIC_KEY_HEX): {pub.hex()}")
        print(f"private seed (store offline, never commit): {seed.hex()}")
        print(f"(current embedded public key: {VENDOR_PUBLIC_KEY_HEX})")
        return 0
    parser = argparse.ArgumentParser(prog="mcpguard license")
    parser.print_help()
    return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mcpguard",
        description=(
            "One CLI for MCP config sync, OAuth/token diagnosis, quota/context guards "
            "and agent profiles across Claude Code, Cursor, Codex and OpenCode."
        ),
    )
    parser.add_argument("--version", action="version", version=f"mcpguard-suite {__version__}")
    parser.add_argument("--license-file", help="path to a license key (default: auto-detect)")
    sub = parser.add_subparsers(dest="tool", required=True)

    p_sync = sub.add_parser("sync", help="compile/sync MCP + instructions configs (HarnessSync)")
    p_sync.add_argument("subcommand", nargs="?", default=None, help="sync subcommand (e.g. init, doctor)")
    p_sync.add_argument("rest", nargs=argparse.REMAINDER, help="arguments passed to HarnessSync")

    p_oauth = sub.add_parser("oauth", help="diagnose/fix MCP OAuth and token config (MCP OAuth Doctor)")
    p_oauth.add_argument("subcommand", nargs="?", default=None, help="scan, fix or doctor")
    p_oauth.add_argument("rest", nargs=argparse.REMAINDER)

    p_quota = sub.add_parser("quota", help="compression/ledger/context guards (QuotaGuard)")
    p_quota.add_argument("subcommand", nargs="?", default=None, help="init, hook, report, clean, snippet, doctor")
    p_quota.add_argument("rest", nargs=argparse.REMAINDER)

    p_prof = sub.add_parser("profiles", help="agent profile management (AgentProfiles)")
    p_prof.add_argument("subcommand", nargs="?", default=None, help="create, list, use, pin, doctor")
    p_prof.add_argument("rest", nargs=argparse.REMAINDER)

    p_doc = sub.add_parser("doctor", help="run every tool's doctor and summarize")
    p_doc.add_argument("--license-file", default=None)

    p_serve = sub.add_parser(
        "serve",
        help="run the MCP server (JSON-RPC 2.0 over stdio); same as `mcpguard-mcp`",
    )

    p_rep = sub.add_parser("report", help="aggregated JSON/Markdown report (Pro)")
    p_rep.add_argument("--format", choices=["md", "json"], default="md")
    p_rep.add_argument("--out", help="write to file instead of stdout")
    p_rep.add_argument("--license-file", default=None)

    p_team = sub.add_parser("team", help="team policy (Pro): init a policy, enforce it in CI")
    p_team.add_argument("action", choices=["init", "check"])
    p_team.add_argument("--policy", default=".mcpguard/team.json", help="policy path (default: .mcpguard/team.json)")
    p_team.add_argument("--config", action="append", default=[], help="config file or directory (repeatable)")

    p_lic = sub.add_parser("license", help="inspect, verify or mint licenses")
    p_lic.add_argument("license_action", choices=["info", "verify", "create", "keygen"])
    p_lic.add_argument("key", nargs="?", help="license key (verify) or unused")
    p_lic.add_argument("--features", default="reports", help="create: comma-separated features or 'all'")
    p_lic.add_argument("--holder", default="", help="create: buyer/team label")
    p_lic.add_argument("--expires", default=None, help="create: ISO date or empty for never")
    p_lic.add_argument("--out", help="create: write the key to this file")
    p_lic.add_argument("--license-file", default=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:  # argparse --help/--version/errors
        return int(exc.code or 0)
    reset_cache()
    try:
        if args.tool == "serve":
            from .mcp_server import serve_forever

            return serve_forever()
        if args.tool == "team":
            return _cmd_team(args)
        if args.tool == "doctor":
            return _cmd_doctor(args)
        if args.tool == "report":
            return _cmd_report(args)
        if args.tool == "license":
            return _cmd_license(args)
        # passthrough tools
        sub = args.subcommand
        if sub is None:
            # show the tool's help instead of a bare error
            mod = _import_tool(args.tool)
            cli_mod = getattr(mod, "cli", None)
            if cli_mod is not None and hasattr(cli_mod, "build_parser"):
                cli_mod.build_parser().print_help()
                return 0
            print(f"mcpguard {args.tool}: missing subcommand", file=sys.stderr)
            return 2
        return _dispatch(args.tool, sub, args.rest)
    except ProFeatureError as exc:
        print(f"error: {exc}", file=sys.stderr)
        print(PRO_UPSELL, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130