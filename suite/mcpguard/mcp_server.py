"""MCP server: JSON-RPC 2.0 over stdio, stdlib-only, zero third-party deps.

Exposes the suite as real MCP tools so the product can be listed in MCP
directories (Glama, Smithery, mcp.so, awesome-mcp-*) and called from any MCP
client (Claude Code, Cursor, Codex, OpenCode, MCP Inspector).

Transport: newline-delimited JSON-RPC 2.0 on stdin/stdout. Logs/warnings go to
stderr so the channel stays pure JSON. No network, no auth, no telemetry.

Protocol version: 2024-11-05 (broad client support). The server is stateless
between calls: each tools/call re-reads the local config/license, so changes take
effect on the next call without restart.
"""

from __future__ import annotations

import importlib
import json
import os
import sys
from typing import Any, Callable

from . import __version__
from .pro import current_license

__all__ = ["TOOLS", "handle_request", "main", "serve_forever"]

PROTOCOL_VERSION = "2024-11-05"
SERVER_NAME = "mcpguard-suite"
LANDING_URL = "https://landing-three-coral-17.vercel.app"
REPO_URL = "https://github.com/EzequielLech/mcpguard-suite"

# Optional per-tool arguments. Keep them small and explicit.
TOOL_ARGUMENTS: dict[str, dict[str, Any]] = {
    "mcpguard_doctor": {"type": "object", "properties": {}, "additionalProperties": False},
    "oauth_scan": {
        "type": "object",
        "properties": {
            "config": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Optional config file/directories to scan (default: auto-discover).",
            }
        },
        "additionalProperties": False,
    },
    "sync_check": {
        "type": "object",
        "properties": {
            "config": {
                "type": "string",
                "description": "Optional path to the harnesssync config (default: auto-discover).",
            }
        },
        "additionalProperties": False,
    },
    "quota_report": {
        "type": "object",
        "properties": {
            "days": {
                "type": "integer",
                "minimum": 1,
                "maximum": 30,
                "description": "Days to include (default 1, today included).",
            }
        },
        "additionalProperties": False,
    },
    "pro_status": {"type": "object", "properties": {}, "additionalProperties": False},
}


def _tool(name: str, description: str, *, long_description: str = "") -> dict:
    schema = TOOL_ARGUMENTS.get(name, {"type": "object", "properties": {}, "additionalProperties": False})
    return {
        "name": name,
        "description": description + (f"\n\n{long_description}" if long_description else ""),
        "inputSchema": schema,
    }


TOOLS: list[dict] = [
    _tool(
        "mcpguard_doctor",
        "Run the full suite diagnostic and return structured JSON.",
        long_description=(
            "Runs every bundled tool's doctor (harnesssync, mcp-oauth-doctor, quotaguard, "
            "agentprofiles) and aggregates health, versions and license state. Read-only."
        ),
    ),
    _tool(
        "oauth_scan",
        "Scan MCP configs for OAuth/token problems without printing secrets.",
        long_description=(
            "Uses mcp-oauth-doctor. Findings are redacted; safe fixes are NOT applied here. "
            "Use `mcpguard oauth fix` (with .bak backups) for that."
        ),
    ),
    _tool(
        "sync_check",
        "Check MCP/instruction configs for drift across Cursor, Claude Code, Codex and OpenCode.",
        long_description=(
            "Runs `harnesssync sync --check`. Exit code 0 means no drift; non-zero lists stale "
            "files. Read-only. Use `mcpguard sync` to regenerate."
        ),
    ),
    _tool(
        "quota_report",
        "Return the current quota/context ledger report (tokens, savings, daily status).",
        long_description=(
            "Reads the local QuotaGuard ledger and aggregates the last N days. "
            "Read-only."
        ),
    ),
    _tool(
        "pro_status",
        "Report Pro/Team license status (offline Ed25519) and where to buy if not licensed.",
        long_description=(
            "No secrets are returned. If no valid license is present, the response includes "
            "the landing URL for purchase/activation."
        ),
    ),
]

_TOOL_BY_NAME = {tool["name"]: tool for tool in TOOLS}


# --------------------------------------------------------------------------- #
# handlers: each returns a JSON-serializable dict
# --------------------------------------------------------------------------- #

def _tool_doctor(arguments: dict) -> dict:
    from .report import collect

    state = _license_state()
    return collect(state)


def _license_state() -> dict:
    lic = current_license()
    if lic is None:
        return {"active": False, "tier": "free", "features": []}
    return {
        "active": True,
        "tier": lic.payload.get("tier", "pro"),
        "holder": lic.payload.get("holder", ""),
        "issued": lic.payload.get("issued", ""),
        "expires": lic.payload.get("expires"),
        "features": sorted(lic.features),
    }


def _tool_oauth_scan(arguments: dict) -> dict:
    import contextlib
    import importlib
    import io

    from .tooling import resolve_tool

    mod = resolve_tool("oauth")
    cli = importlib.import_module(f"{mod.__name__}.cli")
    main = getattr(cli, "main", None)
    if main is None:
        raise RuntimeError("mcp-oauth-doctor cli.main not found")

    argv = ["scan"]
    configs = arguments.get("config") or []
    for path in configs:
        argv += ["--config", str(path)]
    argv += ["--json"]

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        code = main(argv)
    raw = buf.getvalue().strip()
    if code != 0:
        return {"ok": False, "exit_code": code, "output": raw[-4000:]}
    try:
        report = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {"ok": False, "exit_code": code, "error": f"non-JSON scanner output: {exc}", "output": raw[-4000:]}
    if isinstance(report, dict) and "error" in report and "findings" not in report:
        return {"ok": False, "exit_code": code, "error": report.get("error"), "output": raw[-4000:]}
    return {"ok": True, "exit_code": 0, "report": report}


def _tool_sync_check(arguments: dict) -> dict:
    import contextlib
    import importlib
    import io

    from .tooling import resolve_tool

    mod = resolve_tool("sync")
    cli = importlib.import_module(f"{mod.__name__}.cli")
    main = getattr(cli, "main", None)
    if main is None:
        raise RuntimeError("harnesssync cli.main not found")

    argv = ["sync"]
    config = arguments.get("config")
    if config:
        argv += ["--config", str(config)]
    argv += ["--check"]

    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    output = (out.getvalue() + err.getvalue()).strip()
    return {
        "ok": code == 0,
        "exit_code": code,
        "drift": code != 0,
        "output": output[-4000:],
        "hint": (
            "No drift."
            if code == 0
            else "Drift detected. Run `mcpguard sync` to regenerate, then re-run this check."
        ),
    }


def _tool_quota_report(arguments: dict) -> dict:
    days = int(arguments.get("days") or 1)

    from .tooling import resolve_tool

    quota = resolve_tool("quota")
    config_mod = importlib.import_module(f"{quota.__name__}.config")
    ledger_mod = importlib.import_module(f"{quota.__name__}.ledger")

    load_config = config_mod.load_config
    read_entries = ledger_mod.read_entries
    summarize_entries = ledger_mod.summarize_entries

    config = load_config()
    entries = read_entries(config.resolved_ledger_path)
    summary = summarize_entries(entries, config, days=days)

    def bucket(mapping: dict) -> dict:
        return {str(k): int(v) for k, v in dict(mapping).items()}

    return {
        "ok": True,
        "ledger_path": str(config.resolved_ledger_path),
        "days": days,
        "daily_budget_tokens": config.daily_budget_tokens,
        "task_budget_tokens": config.task_budget_tokens,
        "warn_ratio": config.warn_ratio,
        "period": {
            "entries": summary.period_entries,
            "raw_tokens_est": summary.period_raw_tokens_est,
            "compressed_tokens_est": summary.period_compressed_tokens_est,
            "saved_tokens_est": summary.period_saved_tokens_est,
        },
        "today": {
            "entries": summary.today_entries,
            "raw_tokens_est": summary.today_raw_tokens_est,
            "compressed_tokens_est": summary.today_compressed_tokens_est,
            "saved_tokens_est": summary.today_saved_tokens_est,
        },
        "daily_status": summary.daily_status,
        "by_tool_compressed": bucket(summary.by_tool_compressed),
        "by_tool_saved": bucket(summary.by_tool_saved),
        "by_task_compressed": bucket(summary.by_task_compressed),
    }


def _tool_pro_status(_arguments: dict) -> dict:
    state = _license_state()
    return {
        "licensed": state["active"],
        "tier": state["tier"],
        "features": state["features"],
        "holder": state.get("holder", ""),
        "expires": state.get("expires"),
        "purchase_url": LANDING_URL,
        "docs_url": REPO_URL + "/blob/main/suite/docs",
        "note": (
            "Pro/Team: multi-env sync, team CI policies, encrypted profiles, reports."
            if state["active"]
            else "Free tier active. Buy/activate Pro: see purchase_url (one-time license, verified offline)."
        ),
    }


HANDLERS: dict[str, Callable[[dict], dict]] = {
    "mcpguard_doctor": _tool_doctor,
    "oauth_scan": _tool_oauth_scan,
    "sync_check": _tool_sync_check,
    "quota_report": _tool_quota_report,
    "pro_status": _tool_pro_status,
}


# --------------------------------------------------------------------------- #
# JSON-RPC plumbing
# --------------------------------------------------------------------------- #

def _error(code: int, message: str, request_id: Any) -> dict:
    return {"jsonrpc": "2.0", "error": {"code": code, "message": message}, "id": request_id}


def _result(result: Any, request_id: Any) -> dict:
    return {"jsonrpc": "2.0", "result": result, "id": request_id}


def _tool_result(payload: dict, *, is_error: bool = False) -> dict:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, sort_keys=True)}],
        "isError": is_error,
    }


def handle_request(message: dict) -> dict | None:
    """Handle one JSON-RPC message. Returns a response dict, or None for notifications."""
    method = message.get("method")
    request_id = message.get("id")

    if method is None:
        return _error(-32600, "Invalid request: missing method", request_id)

    # Notifications: no response.
    if request_id is None:
        return None

    if method == "initialize":
        return _result(
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": __version__},
            },
            request_id,
        )

    if method == "ping":
        return _result({}, request_id)

    if method == "tools/list":
        return _result({"tools": TOOLS}, request_id)

    if method == "tools/call":
        params = message.get("params") or {}
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(name, str) or name not in _TOOL_BY_NAME:
            return _error(-32602, f"Unknown tool: {name!r}", request_id)
        schema = TOOL_ARGUMENTS.get(name)
        if schema is not None and not _args_valid(arguments, schema):
            return _error(
                -32602,
                f"Invalid arguments for {name!r}: expected object with {sorted(schema.get('properties', {}))}",
                request_id,
            )
        handler = HANDLERS[name]
        try:
            payload = handler(arguments)
            return _result(_tool_result(payload), request_id)
        except Exception as exc:  # noqa: BLE001 - tool failures are data, not transport errors
            return _result(_tool_result({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, is_error=True), request_id)

    return _error(-32601, f"Method not found: {method}", request_id)


def _args_valid(arguments: dict, schema: dict) -> bool:
    """Minimal JSON Schema validation for the flat, optional-arg tools."""
    if not isinstance(arguments, dict):
        return False
    properties = schema.get("properties", {})
    if set(arguments) - set(properties):
        return False
    for key, value in arguments.items():
        expected = properties.get(key, {}).get("type")
        if expected == "object" and not isinstance(value, dict):
            return False
        if expected == "string" and not isinstance(value, str):
            return False
        if expected == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
            return False
        if expected == "array" and not isinstance(value, list):
            return False
        if expected == "boolean" and not isinstance(value, bool):
            return False
    days_spec = properties.get("days")
    if days_spec and isinstance(arguments.get("days"), int):
        low = days_spec.get("minimum", 1)
        high = days_spec.get("maximum", 30)
        if not (low <= arguments["days"] <= high):
            return False
    return True


def serve_forever(stdin=None, stdout=None) -> int:
    """Read JSON-RPC messages from stdin and write responses to stdout."""
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout

    def send(payload: dict) -> None:
        stdout.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")
        stdout.flush()

    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            send(_error(-32700, "Parse error: invalid JSON", None))
            continue
        if not isinstance(message, dict):
            send(_error(-32600, "Invalid request: expected object", None))
            continue
        response = handle_request(message)
        if response is not None:
            send(response)
    return 0


def main(argv: list[str] | None = None) -> int:
    # `mcpguard-mcp` and `mcpguard serve` both land here; no arguments are used.
    return serve_forever()

if __name__ == "__main__":
    raise SystemExit(main())
