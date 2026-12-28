"""Aggregated, copy-pasteable health report (Pro feature).

Aggregates the four tools in the suite into one machine-readable or Markdown
document. Free users get `mcpguard doctor` (quick, human-readable); the JSON
report with license metadata is a Pro capability, which keeps the free CLI fast
and the paid value obvious.
"""

from __future__ import annotations

import contextlib
import datetime
import importlib
import io
import json
import platform

from .tooling import resolve_tool

__all__ = ["collect", "render", "REPORT_FEATURE"]

REPORT_FEATURE = "reports"

TOOLS = (
    ("harnesssync", "harnesssync"),
    ("mcp-oauth-doctor", "mcp_oauth_doctor"),
    ("quotaguard", "quotaguard"),
    ("agentprofiles", "agentprofiles"),
)


def _version(mod) -> str:
    return getattr(mod, "__version__", None) or "unknown"


def _run_doctor(cli_main) -> dict:
    result: dict = {"ok": False, "error": None}
    try:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = cli_main(["doctor"])
        result["ok"] = code == 0
        result["exit_code"] = code
        if not result["ok"]:
            result["output"] = buf.getvalue().strip()[-2000:]
    except Exception as exc:  # noqa: BLE001 - reported, never swallowed silently
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def _tool_entry(display_name: str, module_key: str) -> dict:
    try:
        mod = resolve_tool(module_key)
        cli = importlib.import_module(f"{mod.__name__}.cli")
        main = getattr(cli, "main", None)
        if main is None:
            raise RuntimeError("cli.main not found")
        doctor = _run_doctor(main)
    except Exception as exc:  # noqa: BLE001
        return {
            "name": display_name,
            "version": None,
            "doctor": {"ok": False, "error": f"{type(exc).__name__}: {exc}"},
        }
    return {"name": display_name, "version": _version(mod), "doctor": doctor}


def collect(license_info: dict | None = None) -> dict:
    entries = [_tool_entry(name, mod) for name, mod in TOOLS]
    return {
        "tool": "mcpguard-suite",
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "license": license_info or {"active": False},
        "tools": entries,
        "healthy": all(e["doctor"].get("ok") for e in entries),
    }


def render(data: dict, fmt: str = "md") -> str:
    if fmt == "json":
        return json.dumps(data, indent=2, sort_keys=True)

    lines = [
        "# mcpguard-suite report",
        "",
        f"- generated: {data['generated_at']}",
        f"- python: {data['python']} ({data['platform']})",
        f"- license: {'active' if data['license'].get('active') else 'free tier'}",
        f"- healthy: {'yes' if data['healthy'] else 'NO'}",
        "",
        "| tool | version | doctor |",
        "| --- | --- | --- |",
    ]
    for tool in data["tools"]:
        doctor = tool["doctor"]
        if doctor.get("ok"):
            status = "ok"
        else:
            status = f"FAILED ({doctor.get('error') or doctor.get('exit_code')})"
        lines.append(f"| {tool['name']} | {tool['version']} | {status} |")

    if not data["healthy"]:
        lines += ["", "## Failures", ""]
        for tool in data["tools"]:
            doctor = tool["doctor"]
            if not doctor.get("ok"):
                lines += [f"### {tool['name']}", "", "```"]
                lines.append((doctor.get("output") or doctor.get("error") or "")[:4000])
                lines.append("```")
                lines.append("")
    return "\n".join(lines)