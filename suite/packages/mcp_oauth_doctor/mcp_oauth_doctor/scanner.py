"""Scan MCP client configs for OAuth/token mistakes. Zero network.

Findings never contain token/secret values: messages carry only codes,
field paths, token *type/length*, JWT ``exp`` timestamps, and URL origins
(scheme://host[:port]) for duplicate/mismatch reports.
"""

from __future__ import annotations

import base64
import binascii
import json
import re
import time
from dataclasses import dataclass, field, field as dc_field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urlunsplit

SEVERITY_ERROR = "error"
SEVERITY_WARN = "warn"
SEVERITY_INFO = "info"
_SEVERITY_ORDER = {SEVERITY_ERROR: 0, SEVERITY_WARN: 1, SEVERITY_INFO: 2}

_JWT_LIKE_RE = re.compile(r"^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*$")
_RESOURCE_KEYS = {"resource", "resourceurl", "resourceuri"}
_REFRESH_KEYS = {"refreshtoken", "refreshtokenvalue"}
_EXP_SOON_SECONDS = 7 * 86400

DEFAULT_CONFIG_RELS = (
    Path(".mcp.json"),
    Path(".cursor") / "mcp.json",
    Path(".codex") / "config.toml",
    Path(".vscode") / "mcp.json",
)
_HOME_CONFIG_RELS = (Path(".codex") / "config.toml", Path(".cursor") / "mcp.json")


@dataclass
class Finding:
    code: str
    severity: str
    message: str
    config_path: str | None = None
    server_name: str | None = None
    field: str | None = None
    fixable: bool = False
    # Internal fix instructions (never serialized).
    fix_path: tuple | None = dc_field(default=None, repr=False, compare=False)
    fix_value: str | None = dc_field(default=None, repr=False, compare=False)

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "config_path": self.config_path,
            "server": self.server_name,
            "field": self.field,
            "fixable": self.fixable,
        }


@dataclass
class ScanReport:
    configs: list
    servers_scanned: int
    findings: list

    @property
    def error_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == SEVERITY_ERROR)

    @property
    def warn_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == SEVERITY_WARN)

    @property
    def info_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == SEVERITY_INFO)

    def to_dict(self) -> dict:
        return {
            "configs": list(self.configs),
            "servers_scanned": self.servers_scanned,
            "summary": {
                "error": self.error_count,
                "warn": self.warn_count,
                "info": self.info_count,
            },
            "findings": [f.to_dict() for f in self.findings],
        }


@dataclass
class _ServerEntry:
    name: str
    data: dict
    prefix: tuple  # keys from document root to this server object


@dataclass
class _Document:
    path: Path
    display: str
    kind: str  # "json" | "toml"
    data: object
    servers: list


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return str(path)


def _norm_key(key: str) -> str:
    return re.sub(r"[^a-z0-9]", "", key.lower())


def _field_display(path: tuple) -> str:
    return ".".join(str(p) for p in path)


# --------------------------------------------------------------------- JWT utils

def decode_jwt_payload(token: str) -> dict | None:
    """Decode (no signature verification, no network) the payload segment."""
    parts = token.split(".")
    if len(parts) != 3:
        return None
    segment = parts[1]
    segment += "=" * (-len(segment) % 4)
    try:
        raw = base64.urlsafe_b64decode(segment.encode("ascii"))
        payload = json.loads(raw.decode("utf-8", errors="replace"))
    except (binascii.Error, ValueError, UnicodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _exp_iso(exp) -> str | None:
    try:
        return datetime.fromtimestamp(float(exp), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (OverflowError, OSError, ValueError):
        return None


def _origin_of(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return None
    port = f":{parsed.port}" if parsed.port else ""
    return f"{parsed.scheme.lower()}://{parsed.hostname.lower()}{port}"


def _normalized_url_key(url: str):
    parsed = urlparse(url)
    return (
        parsed.scheme.lower(),
        (parsed.hostname or "").lower(),
        parsed.port,
        parsed.path.rstrip("/") or "/",
        parsed.query,
    )


def strip_resource_trailing_slash(url: str) -> str | None:
    """Resource URL without trailing slash(es) on its path; None if malformed."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return None
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path.rstrip("/"), parsed.query, parsed.fragment))


# --------------------------------------------------------------------- TOML subset
# stdlib has no TOML parser on 3.10 (tomllib lands in 3.11, used when present).
# This subset parser covers typical Codex configs: sections, strings, arrays,
# inline tables, ints/floats/bools and comments.

def _strip_toml_comment(line: str) -> str:
    in_str = None
    escaped = False
    for i, ch in enumerate(line):
        if in_str == '"':
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = None
        elif in_str == "'":
            if ch == "'":
                in_str = None
        elif ch in "\"'":
            in_str = ch
        elif ch == "#":
            return line[:i]
    return line


def _bracket_depth(text: str) -> int:
    depth = 0
    in_str = None
    escaped = False
    for ch in text:
        if in_str == '"':
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = None
        elif in_str == "'":
            if ch == "'":
                in_str = None
        elif ch in "\"'":
            in_str = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
    return depth


def _split_top_level_commas(text: str) -> list[str]:
    parts, depth, in_str, escaped, start = [], 0, None, False, 0
    for i, ch in enumerate(text):
        if in_str == '"':
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = None
        elif in_str == "'":
            if ch == "'":
                in_str = None
        elif ch in "\"'":
            in_str = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(text[start:i])
            start = i + 1
    parts.append(text[start:])
    return [p.strip() for p in parts if p.strip()]


def _parse_basic_string(token: str, lineno: int) -> str:
    out = []
    i = 1
    escapes = {'"': '"', "\\": "\\", "n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f"}
    while i < len(token):
        ch = token[i]
        if ch == '"':
            if token[i + 1:].strip():
                raise ValueError(f"TOML line {lineno}: trailing characters after string")
            return "".join(out)
        if ch == "\\":
            i += 1
            if i >= len(token):
                break
            esc = token[i]
            if esc in escapes:
                out.append(escapes[esc])
            elif esc == "u":
                out.append(chr(int(token[i + 1:i + 5], 16)))
                i += 4
            elif esc == "U":
                out.append(chr(int(token[i + 1:i + 9], 16)))
                i += 8
            else:
                raise ValueError(f"TOML line {lineno}: invalid escape \\{esc}")
        else:
            out.append(ch)
        i += 1
    raise ValueError(f"TOML line {lineno}: unterminated string")


def _parse_toml_value(token: str, lineno: int):
    token = token.strip()
    if token.startswith('"'):
        return _parse_basic_string(token, lineno)
    if token.startswith("'"):
        if len(token) < 2 or not token.endswith("'"):
            raise ValueError(f"TOML line {lineno}: unterminated literal string")
        return token[1:-1]
    if token.startswith("[") and token.endswith("]"):
        inner = token[1:-1].strip()
        return [_parse_toml_value(p, lineno) for p in _split_top_level_commas(inner)] if inner else []
    if token.startswith("{") and token.endswith("}"):
        inner = token[1:-1].strip()
        table = {}
        for part in _split_top_level_commas(inner) if inner else []:
            key_token, eq, val_token = part.partition("=")
            if not eq:
                raise ValueError(f"TOML line {lineno}: invalid inline table entry")
            table[_parse_toml_key(key_token.strip(), lineno)] = _parse_toml_value(val_token, lineno)
        return table
    if token == "true":
        return True
    if token == "false":
        return False
    try:
        return int(token.replace("_", ""), 0)
    except ValueError:
        pass
    try:
        return float(token.replace("_", ""))
    except ValueError:
        return token


def _parse_dotted_key(text: str, lineno: int) -> list[str]:
    segments = []
    i = 0
    text = text.strip()
    while i < len(text):
        if text[i] in " \t":
            i += 1
        elif text[i] == '"':
            end = i + 1
            while end < len(text):
                if text[end] == "\\":
                    end += 2
                    continue
                if text[end] == '"':
                    break
                end += 1
            segments.append(_parse_basic_string(text[i:end + 1], lineno))
            i = end + 1
        elif text[i] == "'":
            end = text.find("'", i + 1)
            if end < 0:
                raise ValueError(f"TOML line {lineno}: unterminated quoted key")
            segments.append(text[i + 1:end])
            i = end + 1
        else:
            end = i
            while end < len(text) and text[end] not in ". \t":
                end += 1
            segments.append(text[i:end])
            i = end
        while i < len(text) and text[i] in " \t":
            i += 1
        if i < len(text):
            if text[i] != ".":
                raise ValueError(f"TOML line {lineno}: invalid key {text!r}")
            i += 1
    return [s for s in segments if s != ""]


def _parse_toml_key(token: str, lineno: int) -> str:
    parts = _parse_dotted_key(token, lineno)
    if len(parts) != 1:
        raise ValueError(f"TOML line {lineno}: expected a single key, got {token!r}")
    return parts[0]


def parse_section_header(stripped: str, lineno: int) -> list[str] | None:
    if not (stripped.startswith("[") and stripped.endswith("]")):
        return None
    inner = stripped[1:-1].strip()
    if inner.startswith("["):  # array-of-tables header: treat inner as path
        inner = inner[1:-1].strip()
    return _parse_dotted_key(inner, lineno)


def _parse_toml_subset(text: str) -> dict:
    root: dict = {}
    current = root
    buffer: str | None = None
    buffer_lineno = 0
    depth = 0

    def assign(statement: str, lineno: int):
        key_token, eq, value_token = statement.partition("=")
        if not eq:
            raise ValueError(f"TOML line {lineno}: expected 'key = value'")
        keys = _parse_dotted_key(key_token.strip(), lineno)
        if not keys:
            raise ValueError(f"TOML line {lineno}: empty key")
        node = current
        for part in keys[:-1]:
            node = node.setdefault(part, {})
            if not isinstance(node, dict):
                raise ValueError(f"TOML line {lineno}: key conflict at {part!r}")
        if keys[-1] in node:
            raise ValueError(f"TOML line {lineno}: duplicate key {keys[-1]!r}")
        node[keys[-1]] = _parse_toml_value(value_token.strip(), lineno)

    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = _strip_toml_comment(raw_line)
        if buffer is None:
            stripped = line.strip()
            if not stripped:
                continue
            section = parse_section_header(stripped, lineno)
            if section is not None:
                current = root
                for part in section:
                    current = current.setdefault(part, {})
                    if not isinstance(current, dict):
                        raise ValueError(f"TOML line {lineno}: section conflict at {part!r}")
                continue
            buffer, buffer_lineno, depth = line.strip(), lineno, _bracket_depth(line)
            if depth <= 0:
                assign(buffer, buffer_lineno)
                buffer = None
        else:
            buffer += " " + line.strip()
            depth += _bracket_depth(line)
            if depth <= 0:
                assign(buffer, buffer_lineno)
                buffer = None
    if buffer is not None:
        raise ValueError(f"TOML line {buffer_lineno}: unterminated value")
    return root


def _load_toml_document(text: str):
    try:
        import tomllib  # Python 3.11+
    except ModuleNotFoundError:
        return _parse_toml_subset(text)
    return tomllib.loads(text)


# --------------------------------------------------------------------- JSON utils

class _DuplicateKeyError(ValueError):
    pass


def _no_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise _DuplicateKeyError("duplicate JSON key")
        obj[key] = value
    return obj


def _load_json_document(text: str):
    return json.loads(text, object_pairs_hook=_no_duplicates)


# --------------------------------------------------------------------- scanning

def _finding(code, severity, message, doc, server_name=None, field_path=None, fixable=False, fix_path=None, fix_value=None):
    return Finding(
        code=code,
        severity=severity,
        message=message,
        config_path=doc.display if doc else None,
        server_name=server_name,
        field=_field_display(field_path) if field_path else None,
        fixable=fixable,
        fix_path=fix_path,
        fix_value=fix_value,
    )


def _servers_from_json(doc: _Document, findings: list) -> list[_ServerEntry]:
    data = doc.data
    if not isinstance(data, dict):
        findings.append(_finding("CONFIG_STRUCTURE_ERROR", SEVERITY_ERROR, "config root must be a JSON object", doc))
        return []
    wrapper = None
    for candidate in ("mcpServers", "servers", "mcp"):
        if isinstance(data.get(candidate), dict):
            wrapper = candidate
            break
    entries = []
    if wrapper is not None:
        items = data[wrapper].items()
        prefix = (wrapper,)
    elif data and all(isinstance(v, dict) for v in data.values()):
        items = data.items()
        prefix = ()
    else:
        findings.append(_finding("CONFIG_STRUCTURE_ERROR", SEVERITY_ERROR, "no mcpServers/servers object found", doc))
        return []
    for name, value in items:
        if not isinstance(value, dict):
            findings.append(_finding("SERVER_NOT_OBJECT", SEVERITY_ERROR, f"server definition for '{name}' must be an object", doc, str(name)))
            continue
        entries.append(_ServerEntry(name=str(name), data=value, prefix=prefix + (str(name),) if prefix else (str(name),)))
    return entries


def _servers_from_toml(doc: _Document, findings: list) -> list[_ServerEntry]:
    data = doc.data
    servers_obj = data.get("mcp_servers") if isinstance(data, dict) else None
    if not isinstance(servers_obj, dict):
        return []
    entries = []
    for name, value in servers_obj.items():
        if not isinstance(value, dict):
            findings.append(_finding("SERVER_NOT_OBJECT", SEVERITY_ERROR, f"server definition for '{name}' must be a table", doc, str(name)))
            continue
        entries.append(_ServerEntry(name=str(name), data=value, prefix=("mcp_servers", str(name))))
    return entries


def _is_tokenish(norm_key: str, parent_norm: str) -> bool:
    return (
        "token" in norm_key
        or norm_key in ("authorization", "auth", "apikey", "xapikey")
        or parent_norm in ("headers", "env", "environment")
        or norm_key in ("password", "passwd", "secret")
    )


def _token_candidates(norm_key: str, parent_norm: str, value: str):
    text = value.strip()
    low = text.lower()
    if low.startswith("bearer "):
        return [(text[7:].strip(), "Bearer")]
    if "token" in norm_key or norm_key in ("apikey", "xapikey"):
        return [(text, "token")]
    if parent_norm in ("headers", "env", "environment") and ("api" in norm_key or "auth" in norm_key):
        return [(text, "credential")]
    return []


def _analyze_token(doc, entry, field_path, parent_norm, key, value, ctx):
    norm = _norm_key(key)
    for token, kind in _token_candidates(norm, parent_norm, value):
        if not token:
            continue
        looks_jwt = bool(_JWT_LIKE_RE.match(token))
        if looks_jwt:
            payload = decode_jwt_payload(token)
            if payload is None:
                ctx.findings.append(_finding(
                    "JWT_MALFORMED", SEVERITY_WARN,
                    f"{kind} token looks like a JWT but its payload cannot be decoded (type=JWT, len={len(token)})",
                    doc, entry.name, field_path))
                continue
            ctx.jwt_payloads.append((payload, field_path))
            exp = payload.get("exp")
            if isinstance(exp, bool) or not isinstance(exp, (int, float)):
                ctx.findings.append(_finding(
                    "JWT_NO_EXPIRY", SEVERITY_WARN,
                    f"{kind} JWT has no numeric 'exp' claim (type=JWT, len={len(token)}); expiry cannot be checked",
                    doc, entry.name, field_path))
                continue
            when = _exp_iso(exp)
            now = ctx.now_ts
            if exp <= now:
                days = (now - float(exp)) / 86400
                ctx.findings.append(_finding(
                    "JWT_EXPIRED", SEVERITY_ERROR,
                    f"{kind} JWT is expired (type=JWT, len={len(token)}, exp={when}, expired {days:.1f}d ago)",
                    doc, entry.name, field_path))
            elif exp - now <= _EXP_SOON_SECONDS:
                days = (float(exp) - now) / 86400
                ctx.findings.append(_finding(
                    "JWT_EXPIRING_SOON", SEVERITY_WARN,
                    f"{kind} JWT expires soon (type=JWT, len={len(token)}, exp={when}, in {days:.1f}d)",
                    doc, entry.name, field_path))
        elif "token" in norm:
            ctx.findings.append(_finding(
                "TOKEN_EXPIRY_UNKNOWN", SEVERITY_WARN,
                f"{kind} credential is opaque (type=opaque, len={len(token)}); expiry cannot be determined locally",
                doc, entry.name, field_path))


@dataclass
class _ScanContext:
    findings: list = field(default_factory=list)
    url_refs: dict = field(default_factory=dict)  # normalized -> list[(origin, location)]
    jwt_payloads: list = field(default_factory=list)  # (payload, field_path)
    resources: list = field(default_factory=list)  # (normalized, field_path)
    now_ts: float = 0.0


def _check_resource(doc, entry, field_path, value, ctx: _ScanContext):
    text = value.strip()
    parsed = urlparse(text)
    if any(ch.isspace() for ch in text) or parsed.scheme not in ("http", "https") or not parsed.hostname:
        ctx.findings.append(_finding(
            "MALFORMED_URL", SEVERITY_ERROR,
            "resource value is not a valid http(s) URL",
            doc, entry.name, field_path))
        return
    normalized = strip_resource_trailing_slash(text)
    if normalized is not None:
        ctx.resources.append((normalized, field_path))
    if parsed.path.endswith("/"):
        ctx.findings.append(_finding(
            "RESOURCE_TRAILING_SLASH", SEVERITY_WARN,
            "resource URL ends with '/'; some authorization servers (e.g. Entra ID) reject the trailing slash in the resource parameter",
            doc, entry.name, field_path,
            fixable=normalized is not None,
            fix_path=entry.prefix + field_path,
            fix_value=normalized))


def _check_url(doc, entry, field_path, value, ctx: _ScanContext):
    text = value.strip()
    parsed = urlparse(text)
    if any(ch.isspace() for ch in text) or parsed.scheme not in ("http", "https") or not parsed.hostname:
        ctx.findings.append(_finding(
            "MALFORMED_URL", SEVERITY_ERROR,
            "server URL is not a valid http(s) URL",
            doc, entry.name, field_path))
        return
    if parsed.username or parsed.password:
        ctx.findings.append(_finding(
            "URL_CONTAINS_USERINFO", SEVERITY_WARN,
            "server URL embeds userinfo credentials; move credentials to headers/OAuth instead",
            doc, entry.name, field_path))
    origin = _origin_of(text)
    if origin:
        location = f"{doc.display}:{entry.name}"
        ctx.url_refs.setdefault(_normalized_url_key(text), []).append((origin, location))


def _scan_server(doc, entry: _ServerEntry, ctx: _ScanContext):
    data = entry.data
    lower_keys = {str(k).lower() for k in data}
    has_command = "command" in lower_keys
    has_url = "url" in lower_keys
    if not has_command and not has_url:
        # Remote servers in some clients omit 'url' until OAuth discovery;
        # stdio servers without command cannot launch either way.
        ctx.findings.append(_finding(
            "MISSING_COMMAND_OR_URL", SEVERITY_ERROR,
            "server entry declares neither 'command' (stdio) nor 'url' (http)",
            doc, entry.name))

    state = {"explicit_oauth": False, "refresh_present": False, "resource_present": False}

    def walk(node, path, parent_key):
        parent_norm = _norm_key(parent_key) if parent_key else ""
        if isinstance(node, dict):
            for key, value in node.items():
                key_text = str(key)
                norm = _norm_key(key_text)
                child_path = path + (key_text,)
                if norm in _RESOURCE_KEYS and isinstance(value, str):
                    state["explicit_oauth"] = True
                    state["resource_present"] = True
                    _check_resource(doc, entry, child_path, value, ctx)
                if norm == "url" and isinstance(value, str):
                    _check_url(doc, entry, child_path, value, ctx)
                if norm in _REFRESH_KEYS:
                    state["refresh_present"] = True
                    if isinstance(value, str) and value.strip():
                        ctx.findings.append(_finding(
                            "REFRESH_TOKEN_IN_CONFIG", SEVERITY_WARN,
                            f"refresh token stored in plaintext config (type=token, len={len(value.strip())}); prefer client secure storage",
                            doc, entry.name, child_path))
                if norm == "oauth":
                    state["explicit_oauth"] = True
                    if not isinstance(value, dict):
                        ctx.findings.append(_finding(
                            "OAUTH_STRUCTURE_ERROR", SEVERITY_ERROR,
                            "'oauth' must be an object (e.g. {resource, clientId, scopes})",
                            doc, entry.name, child_path))
                        continue
                if isinstance(value, str) and value.strip():
                    if norm == "authorization":
                        scheme = value.strip().split(None, 1)[0]
                        scheme_label = scheme if scheme.isalpha() and len(scheme) <= 20 else "custom"
                        ctx.findings.append(_finding(
                            "AUTH_HEADER_PRESENT", SEVERITY_INFO,
                            f"Authorization header present (scheme={scheme_label}, len={len(value.strip())}); value redacted",
                            doc, entry.name, child_path))
                    if _is_tokenish(norm, parent_norm):
                        _analyze_token(doc, entry, child_path, parent_norm, key_text, value, ctx)
                walk(value, child_path, key_text)
        elif isinstance(node, list):
            for item in node:
                walk(item, path, parent_key)

    walk(data, (), "")

    if state["explicit_oauth"] and not state["refresh_present"]:
        ctx.findings.append(_finding(
            "OAUTH_NO_REFRESH_TOKEN", SEVERITY_WARN,
            "OAuth/resource is configured but no refresh token was found in this config; "
            "if the client does not store/rotate refresh tokens separately, connections will expire until manual re-auth",
            doc, entry.name))

    if ctx.resources and ctx.jwt_payloads:
        resource_set = set(ctx.resources[i][0] for i in range(len(ctx.resources)))
        for payload, jwt_field in ctx.jwt_payloads:
            aud = payload.get("aud")
            aud_values = aud if isinstance(aud, list) else [aud] if isinstance(aud, str) else []
            normalized_auds = {strip_resource_trailing_slash(str(a)) for a in aud_values}
            normalized_auds.discard(None)
            if normalized_auds and not (normalized_auds & resource_set):
                ctx.findings.append(_finding(
                    "TOKEN_AUDIENCE_MISMATCH", SEVERITY_WARN,
                    "JWT 'aud' claim does not match any configured resource URL (values redacted to origins in duplicate reports)",
                    doc, entry.name, jwt_field))
                break


def _load_document(path: Path, findings: list) -> _Document | None:
    display = _display_path(path)
    suffix = path.suffix.lower()
    kind = "toml" if suffix == ".toml" else "json"
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        findings.append(Finding("CONFIG_PARSE_ERROR", SEVERITY_ERROR, "config is not valid UTF-8", config_path=display))
        return None
    except OSError as exc:
        findings.append(Finding("CONFIG_PARSE_ERROR", SEVERITY_ERROR, f"config cannot be read ({exc.__class__.__name__})", config_path=display))
        return None
    try:
        data = _load_toml_document(text) if kind == "toml" else _load_json_document(text)
    except Exception as exc:  # JSONDecodeError / TOMLDecodeError / ValueError from subset parser
        if isinstance(exc, json.JSONDecodeError):
            message = f"invalid JSON at line {exc.lineno} column {exc.colno}: {exc.msg}"
        else:
            message = f"invalid {kind.upper()} config: {exc}"
        findings.append(Finding("CONFIG_PARSE_ERROR", SEVERITY_ERROR, message, config_path=display))
        return None
    return _Document(path=path, display=display, kind=kind, data=data, servers=[])


def scan_configs(paths) -> ScanReport:
    ctx = _ScanContext(now_ts=time.time())
    findings = ctx.findings
    documents: list[_Document] = []
    servers_scanned = 0
    server_name_locations: dict[str, list[str]] = {}

    for raw_path in paths:
        path = Path(raw_path)
        doc = _load_document(path, findings)
        if doc is None:
            continue
        doc.servers = _servers_from_toml(doc, findings) if doc.kind == "toml" else _servers_from_json(doc, findings)
        documents.append(doc)
        for entry in doc.servers:
            servers_scanned += 1
            server_name_locations.setdefault(entry.name, []).append(doc.display)
            _scan_server(doc, entry, ctx)

    for normalized, refs in ctx.url_refs.items():
        if len(refs) > 1:
            origin = refs[0][0]
            locations = ", ".join(loc for _o, loc in refs)
            findings.append(Finding(
                "DUPLICATE_URL", SEVERITY_WARN,
                f"same MCP server URL ({origin}) used by: {locations}; clients that key connectors by URL cannot hold both accounts in one configuration",
                server_name=None, field="url"))

    for name, locations in server_name_locations.items():
        if len(set(locations)) > 1:
            findings.append(Finding(
                "DUPLICATE_SERVER_NAME", SEVERITY_WARN,
                f"server name '{name}' is defined in multiple configs: {', '.join(sorted(set(locations)))}",
                server_name=name))

    findings.sort(key=lambda f: (
        f.config_path or "",
        f.server_name or "",
        _SEVERITY_ORDER.get(f.severity, 9),
        f.code,
        f.field or "",
        f.message,
    ))
    return ScanReport(
        configs=[doc.display for doc in documents],
        servers_scanned=servers_scanned,
        findings=findings,
    )


def default_config_candidates(cwd: Path | None = None, home: Path | None = None) -> list[Path]:
    cwd = Path(cwd or Path.cwd())
    home = Path(home or Path.home())
    found: list[Path] = []
    seen: set[Path] = set()
    for base, rels in ((cwd, DEFAULT_CONFIG_RELS), (home, _HOME_CONFIG_RELS)):
        for rel in rels:
            candidate = base / rel
            if candidate.is_file():
                key = candidate.resolve()
                if key not in seen:
                    seen.add(key)
                    found.append(candidate)
    return found


def resolve_config_paths(values) -> list[Path]:
    """Expand --config files/dirs. Raises FileNotFoundError for missing paths."""
    resolved: list[Path] = []
    seen: set[Path] = set()
    for value in values:
        path = Path(value).expanduser()
        if not path.exists():
            raise FileNotFoundError(f"config path not found: {value}")
        candidates = [path] if path.is_file() else [path / rel for rel in DEFAULT_CONFIG_RELS if (path / rel).is_file()]
        if path.is_dir() and not candidates:
            raise FileNotFoundError(f"no known MCP config files found in directory: {value}")
        for candidate in candidates:
            key = candidate.resolve()
            if key not in seen:
                seen.add(key)
                resolved.append(candidate)
    return resolved
