"""Team policy (Pro/Team): a small, readable policy for MCP configs + CI gate.

Free tier: single environment, no policy enforcement.
Pro/Team: `mcpguard team init` writes a policy; `mcpguard team check` enforces it
and exits non-zero so CI can block a merge.

Honest scope: JSON MCP configs only (keys "mcpServers" or "servers"). TOML-based
Codex configs are reported as unsupported, never silently ignored. This is a
static policy check, not a runtime authorization system.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

__all__ = [
    "DEFAULT_POLICY_PATH",
    "check_policy",
    "default_policy",
    "load_policy",
    "write_policy",
]

DEFAULT_POLICY_PATH = Path(".mcpguard/team.json")

_SECRET_WORDS = ("token", "secret", "password", "passwd", "api_key", "apikey", "authorization", "credential")
_PLACEHOLDER_MARKERS = ("${", "$", "%", "<", ">", "env:", "ENV:", "{{")


def default_policy() -> dict:
    return {
        "v": 1,
        "description": "mcpguard team policy (Pro/Team)",
        "allow_transports": ["stdio", "http"],
        "require_https": True,
        "allowed_servers": None,
        "forbidden_env_patterns": list(_SECRET_WORDS),
        "require_no_literal_secrets": True,
    }


def write_policy(path: str | Path = DEFAULT_POLICY_PATH, policy: dict | None = None) -> Path:
    target = Path(path).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    data = default_policy() if policy is None else policy
    target.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return target


def load_policy(path: str | Path = DEFAULT_POLICY_PATH) -> dict:
    target = Path(path).expanduser()
    if not target.is_file():
        raise FileNotFoundError(f"policy not found: {target} (run `mcpguard team init`)")
    data = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("v") != 1:
        raise ValueError('policy must be a JSON object with "v": 1')
    policy = default_policy()
    policy.update({k: v for k, v in data.items() if k in policy and k != "description"})
    return policy


def _expand(paths: list[str]) -> list[Path]:
    out: list[Path] = []
    for raw in paths or []:
        p = Path(raw).expanduser()
        if p.is_dir():
            out.extend(sorted(q for q in p.rglob("*.json") if q.is_file()))
        elif p.is_file():
            out.append(p)
    return out


def _servers_in(document: dict) -> dict[str, dict]:
    for key in ("mcpServers", "servers"):
        value = document.get(key)
        if isinstance(value, dict):
            return {str(k): v for k, v in value.items() if isinstance(v, dict)}
    return {}


def _transport(server: dict) -> str:
    transport = server.get("type") or server.get("transport")
    if isinstance(transport, dict):
        transport = transport.get("type")
    if isinstance(transport, str) and transport:
        return transport.lower()
    if server.get("url") or server.get("serverUrl") or server.get("httpUrl"):
        return "http"
    if server.get("command"):
        return "stdio"
    return "unknown"


def _url(server: dict) -> str:
    for key in ("url", "serverUrl", "httpUrl"):
        value = server.get(key)
        if isinstance(value, str):
            return value
    return ""


def check_policy(policy: dict, paths: list[str]) -> dict:
    """Enforce a policy over JSON MCP configs. Returns a structured result."""
    if not isinstance(policy, dict):
        raise ValueError("policy must be an object")

    allow = {str(t).lower() for t in policy.get("allow_transports", ["stdio", "http"])}
    require_https = bool(policy.get("require_https", True))
    allowed = policy.get("allowed_servers")
    allowed_set = {str(s) for s in allowed} if isinstance(allowed, list) and allowed else None
    forbidden = [str(p).lower() for p in policy.get("forbidden_env_patterns", list(_SECRET_WORDS))]
    no_literal = bool(policy.get("require_no_literal_secrets", True))

    files = _expand(paths)
    violations: list[dict] = []
    skipped: list[str] = []
    scanned = 0

    for path in files:
        if path.suffix.lower() != ".json":
            skipped.append(str(path))
            continue
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            violations.append({"path": str(path), "server": None, "rule": "parse", "message": f"cannot parse JSON: {exc}"})
            continue
        if not isinstance(document, dict):
            skipped.append(str(path))
            continue
        servers = _servers_in(document)
        if not servers:
            skipped.append(str(path))
            continue
        scanned += 1

        for name, server in servers.items():
            transport = _transport(server)
            if allowed_set and name not in allowed_set:
                violations.append({
                    "path": str(path), "server": name, "rule": "allowed_servers",
                    "message": f"server not in allowed_servers: {name}",
                })
            if transport not in allow:
                violations.append({
                    "path": str(path), "server": name, "rule": "transport",
                    "message": f"transport '{transport}' not allowed (allowed: {sorted(allow)})",
                })
            url = _url(server)
            if require_https and url.lower().startswith("http://"):
                violations.append({
                    "path": str(path), "server": name, "rule": "https",
                    "message": "plain http URL is not allowed; use https or stdio",
                })

            env = server.get("env")
            if isinstance(env, dict):
                for key, value in env.items():
                    lowered = key.lower()
                    if not any(word in lowered for word in forbidden):
                        continue
                    if not no_literal:
                        continue
                    text = "" if value is None else str(value)
                    if text and not any(marker in text for marker in _PLACEHOLDER_MARKERS):
                        violations.append({
                            "path": str(path), "server": name, "rule": "literal_secret",
                            "message": f"env {key} looks like a literal secret; use a placeholder/env reference",
                        })

    return {
        "ok": not violations,
        "scanned_configs": scanned,
        "skipped_configs": skipped,
        "violations": violations,
        "policy": {"allow_transports": sorted(allow), "require_https": require_https, "allowed_servers": allowed_set},
    }
