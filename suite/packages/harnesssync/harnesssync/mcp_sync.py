"""Single-source MCP server definitions -> per-client config files.

Source of truth (``.mcp.source.json``)::

    {
      "servers": {
        "filesystem": {
          "transport": "stdio",
          "command": "npx",
          "args": ["-y", "@modelcontextprotocol/server-filesystem", "C:\\\\repos\\\\demo"],
          "env": {"NODE_ENV": "production"}
        },
        "docs": {
          "transport": "http",
          "url": "https://example.com/mcp",
          "headers": {"Authorization": "Bearer ..."}
        }
      }
    }

Outputs are deterministic (servers and keys sorted, LF line endings):
Claude ``.mcp.json``, Cursor ``.cursor/mcp.json``, Codex
``.codex/config.toml`` (escaped by hand — stdlib has no TOML *writer*, and
``tomllib`` only exists on 3.11+), and OpenCode ``opencode.json`` (merged
into an existing file's other top-level keys when one is present).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from .config import loads_strict_json

SUPPORTED_TARGETS = ("claude", "cursor", "codex", "opencode")

_SERVER_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_ENV_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SERVER_KEYS = {"transport", "type", "command", "args", "env", "cwd", "url", "headers"}


class McpSourceError(ValueError):
    pass


@dataclass
class McpServer:
    name: str
    transport: str  # "stdio" | "http"
    command: str | None = None
    args: tuple = ()
    env: dict = field(default_factory=dict)
    cwd: str | None = None
    url: str | None = None
    headers: dict = field(default_factory=dict)


def _reject_nul(value, where: str) -> None:
    if isinstance(value, str):
        if "\x00" in value:
            raise McpSourceError(f"{where}: NUL characters are not allowed")
    elif isinstance(value, dict):
        for k, v in value.items():
            _reject_nul(k, where)
            _reject_nul(v, where)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _reject_nul(item, where)


def _string_map(value, field_name: str, server_name: str) -> dict:
    if value is None:
        return {}
    if not isinstance(value, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in value.items()):
        raise McpSourceError(f"server {server_name!r}: '{field_name}' must be an object of string -> string")
    _reject_nul(value, f"server {server_name!r} '{field_name}'")
    return dict(value)


def _parse_server(name: str, entry) -> McpServer:
    where = f"server {name!r}"
    if not _SERVER_NAME_RE.match(name):
        raise McpSourceError(f"{where}: invalid server name (allowed: letters, digits, '.', '_', '-', max 64)")
    if not isinstance(entry, dict):
        raise McpSourceError(f"{where}: definition must be a JSON object")
    unknown = sorted(set(entry) - _SERVER_KEYS)
    if unknown:
        raise McpSourceError(f"{where}: unknown key(s) {unknown} (allowed: {sorted(_SERVER_KEYS)})")
    _reject_nul(entry, where)

    transport = entry.get("transport", entry.get("type"))
    if transport is None:
        transport = "http" if entry.get("url") else "stdio" if entry.get("command") else None
    if transport not in ("stdio", "http"):
        raise McpSourceError(f"{where}: 'transport' must be 'stdio' or 'http', got {transport!r}")

    if transport == "stdio":
        if entry.get("url"):
            raise McpSourceError(f"{where}: stdio servers must not set 'url'")
        command = entry.get("command")
        if not isinstance(command, str) or not command.strip():
            raise McpSourceError(f"{where}: stdio servers require a non-empty 'command' string")
        if any(ch in command for ch in "\r\n"):
            raise McpSourceError(f"{where}: 'command' must not contain newlines")
        args = entry.get("args", [])
        if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
            raise McpSourceError(f"{where}: 'args' must be a list of strings")
        env = _string_map(entry.get("env"), "env", name)
        for key in env:
            if not _ENV_KEY_RE.match(key):
                raise McpSourceError(f"{where}: invalid env var name {key!r}")
        cwd = entry.get("cwd")
        if cwd is not None and not isinstance(cwd, str):
            raise McpSourceError(f"{where}: 'cwd' must be a string path")
        return McpServer(name=name, transport="stdio", command=command, args=tuple(args), env=env, cwd=cwd)

    # http
    for key in ("command", "args", "env", "cwd"):
        if entry.get(key) not in (None, "", [], {}):
            raise McpSourceError(f"{where}: http servers must not set '{key}'")
    url = entry.get("url")
    if not isinstance(url, str) or not url.strip():
        raise McpSourceError(f"{where}: http servers require a 'url' string")
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise McpSourceError(f"{where}: 'url' must be an http(s) URL with a host, got {url!r}")
    if any(ch.isspace() for ch in url):
        raise McpSourceError(f"{where}: 'url' must not contain whitespace")
    headers = _string_map(entry.get("headers"), "headers", name)
    for key in headers:
        if not key or ":" in key or any(ch in key for ch in "\r\n"):
            raise McpSourceError(f"{where}: invalid header name {key!r}")
    return McpServer(name=name, transport="http", url=url, headers=headers)


def load_mcp_source(path: Path) -> dict[str, McpServer]:
    """Load and validate ``.mcp.source.json``; returns servers sorted by name."""
    path = Path(path)
    if not path.is_file():
        raise McpSourceError(f"MCP source file not found: {path}")
    data = loads_strict_json(path.read_text(encoding="utf-8"), str(path))
    if not isinstance(data, dict):
        raise McpSourceError("MCP source root must be a JSON object with a 'servers' object")
    unknown = sorted(set(data) - {"servers"})
    if unknown:
        raise McpSourceError(f"MCP source: unknown top-level key(s) {unknown} (allowed: ['servers'])")
    servers = data.get("servers")
    if not isinstance(servers, dict):
        raise McpSourceError("MCP source: 'servers' must be an object mapping names to definitions")
    parsed = {name: _parse_server(name, entry) for name, entry in servers.items()}
    return {name: parsed[name] for name in sorted(parsed)}


# ------------------------------------------------------------------- emitters

def _json_dumps(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def _claude_like(server: McpServer) -> dict:
    if server.transport == "stdio":
        out: dict = {"command": server.command}
        if server.args:
            out["args"] = list(server.args)
        if server.env:
            out["env"] = dict(server.env)
        if server.cwd:
            out["cwd"] = server.cwd
        return out
    out = {"type": "http", "url": server.url}
    if server.headers:
        out["headers"] = dict(server.headers)
    return out


def _opencode_like(server: McpServer) -> dict:
    if server.transport == "stdio":
        out: dict = {"type": "local", "command": [server.command, *server.args]}
        if server.env:
            out["environment"] = dict(server.env)
        if server.cwd:
            out["cwd"] = server.cwd
        return out
    out = {"type": "remote", "url": server.url, "enabled": True}
    if server.headers:
        out["headers"] = dict(server.headers)
    return out


def _toml_string(value: str) -> str:
    """TOML basic string with full escaping (safe for Windows paths/quotes)."""
    parts = []
    for ch in value:
        if ch == '"':
            parts.append('\\"')
        elif ch == "\\":
            parts.append("\\\\")
        elif ch == "\n":
            parts.append("\\n")
        elif ch == "\r":
            parts.append("\\r")
        elif ch == "\t":
            parts.append("\\t")
        elif ch == "\b":
            parts.append("\\b")
        elif ch == "\f":
            parts.append("\\f")
        elif ord(ch) < 0x20 or ord(ch) == 0x7F:
            parts.append(f"\\u{ord(ch):04X}")
        else:
            parts.append(ch)
    return '"' + "".join(parts) + '"'


def _toml_string_array(values) -> str:
    return "[" + ", ".join(_toml_string(v) for v in values) + "]"


def _toml_inline_table(mapping: dict) -> str:
    if not mapping:
        return "{}"
    items = ", ".join(f"{key} = {_toml_string(value)}" for key, value in sorted(mapping.items()))
    return "{ " + items + " }"


def render_codex_toml(servers: dict[str, McpServer], source_name: str = ".mcp.source.json") -> str:
    lines = [f"# Generated by HarnessSync - do not edit directly. Source: {source_name}"]
    for name in sorted(servers):
        server = servers[name]
        lines.append("")
        lines.append(f"[mcp_servers.{_toml_string(name)}]")
        if server.transport == "stdio":
            lines.append(f"command = {_toml_string(server.command or '')}")
            if server.args:
                lines.append(f"args = {_toml_string_array(server.args)}")
            if server.env:
                lines.append(f"env = {_toml_inline_table(server.env)}")
            if server.cwd:
                lines.append(f"cwd = {_toml_string(server.cwd)}")
        else:
            lines.append(f"url = {_toml_string(server.url or '')}")
            if server.headers:
                lines.append(f"headers = {_toml_inline_table(server.headers)}")
    return "\n".join(lines) + "\n"


def build_mcp_outputs(
    servers: dict[str, McpServer],
    targets,
    *,
    existing_opencode_text: str | None = None,
    source_name: str = ".mcp.source.json",
) -> dict[str, str]:
    """target name -> file content, in canonical target order."""
    unknown = [t for t in targets if t not in SUPPORTED_TARGETS]
    if unknown:
        raise McpSourceError(f"unknown MCP target(s): {unknown} (supported: {list(SUPPORTED_TARGETS)})")
    wanted = [t for t in SUPPORTED_TARGETS if t in targets]
    outputs: dict[str, str] = {}
    for target in wanted:
        if target in ("claude", "cursor"):
            outputs[target] = _json_dumps({"mcpServers": {n: _claude_like(s) for n, s in servers.items()}})
        elif target == "codex":
            outputs[target] = render_codex_toml(servers, source_name=source_name)
        elif target == "opencode":
            mcp_obj = {n: _opencode_like(s) for n, s in servers.items()}
            if existing_opencode_text is not None:
                existing = loads_strict_json(existing_opencode_text, "existing opencode.json")
                if not isinstance(existing, dict):
                    raise McpSourceError("existing opencode.json must be a JSON object to merge into")
                merged = dict(existing)
                merged["mcp"] = mcp_obj
                outputs[target] = _json_dumps(merged)
            else:
                outputs[target] = _json_dumps({"mcp": mcp_obj})
    return outputs


def validate_generated_mcp(content: str, target: str) -> None:
    """Raise ValueError if generated content is not parseable for its format."""
    if target == "codex":
        try:
            import tomllib  # Python 3.11+
        except ModuleNotFoundError:
            return  # no stdlib TOML parser on 3.10; emitter escaping is covered by tests
        tomllib.loads(content)
    else:
        parsed = loads_strict_json(content, f"generated {target} config")
        if not isinstance(parsed, dict):
            raise ValueError(f"generated {target} config must be a JSON object")
