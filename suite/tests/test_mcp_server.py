"""Real JSON-RPC 2.0 over stdio tests: spawn the server and speak the protocol.

These are integration tests (subprocess), not unit mocks: they verify that the
stdio channel stays pure JSON-RPC, that initialize/tools/list/tools/call work,
and that failures use JSON-RPC error codes.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]  # suite/
SERVER_CMD = [sys.executable, "-m", "mcpguard", "serve"]

LANDING_URL = "https://landing-three-coral-17.vercel.app"
EXPECTED_TOOLS = {
    "mcpguard_doctor",
    "oauth_scan",
    "sync_check",
    "quota_report",
    "pro_status",
}


def _env() -> dict:
    """PYTHONPATH that lets the subprocess import mcpguard and the vendored packages."""
    roots = [str(REPO_ROOT)]
    for pkg in ("harnesssync", "mcp_oauth_doctor", "quotaguard", "agentprofiles"):
        cand = REPO_ROOT / "packages" / pkg
        if cand.is_dir():
            roots.append(str(cand))
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([*roots, env.get("PYTHONPATH", "")]).strip(os.pathsep)
    return env


def _session(messages: list[dict], timeout: int = 180) -> tuple[list[dict], str]:
    payload = "\n".join(json.dumps(m) for m in messages) + "\n"
    proc = subprocess.Popen(
        SERVER_CMD,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=_env(),
        cwd=str(REPO_ROOT),
    )
    try:
        out, err = proc.communicate(payload, timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
        pytest.fail("MCP server did not exit after stdin close (hang?)")
    lines = [json.loads(line) for line in out.splitlines() if line.strip()]
    return lines, err


def _request(method: str, id_: int, params: dict | None = None) -> dict:
    msg = {"jsonrpc": "2.0", "id": id_, "method": method}
    if params is not None:
        msg["params"] = params
    return msg


def _tool_call(name: str, arguments: dict | None = None, id_: int = 10) -> dict:
    return _request(
        "tools/call",
        id_,
        {"name": name, "arguments": arguments if arguments is not None else {}},
    )


def _text(result: dict) -> dict:
    assert "result" in result, result
    content = result["result"]["content"]
    assert content and content[0]["type"] == "text"
    return json.loads(content[0]["text"])


def _initialize(id_: int = 1) -> dict:
    return _request(
        "initialize",
        id_,
        {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "pytest", "version": "0"}},
    )


def test_initialize_lists_five_tools() -> None:
    lines, err = _session([_initialize(), _request("tools/list", 2)])
    assert len(lines) == 2, lines
    init = lines[0]["result"]
    assert init["protocolVersion"] == "2024-11-05"
    assert init["serverInfo"]["name"] == "mcpguard-suite"
    assert "tools" in init["capabilities"]

    names = [t["name"] for t in lines[1]["result"]["tools"]]
    assert set(names) == EXPECTED_TOOLS
    for tool in lines[1]["result"]["tools"]:
        assert tool["inputSchema"]["type"] == "object"
        assert tool["description"]


def test_tools_call_pro_status_without_license() -> None:
    lines, _ = _session([_initialize(), _tool_call("pro_status", id_=3)])
    payload = _text(lines[1])
    assert payload["licensed"] is False
    assert payload["tier"] == "free"
    assert payload["purchase_url"] == LANDING_URL
    assert isinstance(payload["features"], list)


def test_tools_call_doctor_returns_structured_json() -> None:
    lines, _ = _session([_initialize(), _tool_call("mcpguard_doctor", id_=4)])
    payload = _text(lines[1])
    assert "healthy" in payload
    assert isinstance(payload["tools"], list)
    assert payload["license"]["active"] is False
    # every tool entry identifies itself and carries its doctor result
    for entry in payload["tools"]:
        assert "name" in entry
        assert "doctor" in entry or "ok" in entry or "error" in entry


def test_tools_call_quota_report_is_structured() -> None:
    lines, _ = _session([_initialize(), _tool_call("quota_report", {"days": 1}, id_=5)])
    payload = _text(lines[1])
    assert payload["ok"] is True
    assert payload["days"] == 1
    assert isinstance(payload["daily_budget_tokens"], int)
    assert "period" in payload and "today" in payload
    assert isinstance(payload["by_tool_compressed"], dict)


def test_tools_call_oauth_scan_is_structured() -> None:
    lines, _ = _session([_initialize(), _tool_call("oauth_scan", id_=6)])
    payload = _text(lines[1])
    # Either a clean scan (ok) or a handled error, but never a raw traceback.
    assert "ok" in payload
    if payload["ok"]:
        assert "report" in payload
        assert "findings" in payload["report"] or "summary" in payload["report"]
    else:
        assert "error" in payload


def test_tools_call_sync_check_returns_drift_flag() -> None:
    lines, _ = _session([_initialize(), _tool_call("sync_check", id_=7)])
    payload = _text(lines[1])
    assert "ok" in payload and "drift" in payload and "exit_code" in payload
    assert payload["drift"] is (payload["exit_code"] != 0)


def test_unknown_tool_and_method_use_jsonrpc_codes() -> None:
    lines, _ = _session(
        [
            _initialize(),
            _tool_call("not_a_tool", id_=8),
            _request("resources/list", 9),
        ]
    )
    assert lines[1]["error"]["code"] == -32602
    assert lines[2]["error"]["code"] == -32601


def test_invalid_arguments_rejected() -> None:
    lines, _ = _session([_initialize(), _tool_call("quota_report", {"days": "many", "extra": 1}, id_=10)])
    assert lines[1]["error"]["code"] == -32602


def test_malformed_json_is_parse_error() -> None:
    proc = subprocess.Popen(
        SERVER_CMD,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=_env(),
        cwd=str(REPO_ROOT),
    )
    out, _ = proc.communicate('{"jsonrpc": 2.0, "id": 1\n', timeout=60)
    assert proc.returncode == 0
    response = json.loads(out.strip())
    assert response["error"]["code"] == -32700
    assert response["id"] is None


def test_notification_produces_no_response() -> None:
    lines, _ = _session(
        [
            _initialize(),
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            _tool_call("pro_status", id_=11),
        ]
    )
    assert len(lines) == 2, lines
    assert lines[1]["id"] == 11


def test_stdout_is_pure_json_rpc() -> None:
    lines, err = _session([_initialize(), _request("ping", 12)])
    assert all("jsonrpc" in line and "id" in line for line in lines)
    # No logs/warnings on stdout; stderr may carry warnings but must not emit JSON-RPC.
    for line in err.splitlines():
        assert not line.strip().startswith("{")