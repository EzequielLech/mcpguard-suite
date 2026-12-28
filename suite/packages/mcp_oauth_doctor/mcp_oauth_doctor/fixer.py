"""Safe auto-fixes for scan findings (currently: resource trailing slash).

Fixes are computed fully in memory per file first; only then is a ``.bak``
copy of the original written and the new content atomically replaced.
``--dry-run`` records what would change without touching anything. Token
values are never part of a fix and never printed.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .scanner import Finding, _load_json_document, _parse_dotted_key, parse_section_header


class FixerError(ValueError):
    pass


@dataclass(frozen=True)
class FixRecord:
    config_path: str
    server_name: str | None
    field: str | None
    applied: bool  # False in dry-run mode


@dataclass
class FixResult:
    records: list
    backups: list  # list[Path]
    files_changed: int


def _atomic_write_bytes(dest: Path, payload: bytes) -> None:
    fd, tmp_name = tempfile.mkstemp(dir=dest.parent, prefix=".mcp-oauth-doctor-", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        view = memoryview(payload)
        while view:
            view = view[os.write(fd, view):]
        os.close(fd)
        fd = -1
        os.replace(tmp_path, dest)
    except BaseException:
        if fd >= 0:
            os.close(fd)
        tmp_path.unlink(missing_ok=True)
        raise


def _set_nested(data, fix_path: tuple, value: str) -> None:
    node = data
    for part in fix_path[:-1]:
        if not isinstance(node, dict) or part not in node:
            raise FixerError(f"fix target not found at {'/'.join(map(str, fix_path))}")
        node = node[part]
    if not isinstance(node, dict) or fix_path[-1] not in node:
        raise FixerError(f"fix target not found at {'/'.join(map(str, fix_path))}")
    node[fix_path[-1]] = value


def _fix_json_text(text: str, fixes: list[Finding]) -> str:
    data = _load_json_document(text)
    for finding in fixes:
        _set_nested(data, finding.fix_path, finding.fix_value)
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _toml_string(value: str) -> str:
    out = []
    for ch in value:
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif ord(ch) < 0x20 or ord(ch) == 0x7F:
            out.append(f"\\u{ord(ch):04X}")
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def _find_string_span(line: str, start: int) -> tuple[int, int] | None:
    """(start, end_exclusive) of a quoted string token at/after ``start``."""
    i = start
    while i < len(line) and line[i] in " \t":
        i += 1
    if i >= len(line) or line[i] not in "\"'":
        return None
    quote = line[i]
    j = i + 1
    while j < len(line):
        if quote == '"' and line[j] == "\\":
            j += 2
            continue
        if line[j] == quote:
            return (i, j + 1)
        j += 1
    return None


def _fix_toml_text(text: str, fixes: list[Finding]) -> str:
    lines = text.splitlines()
    for finding in fixes:
        section_path = list(finding.fix_path[:-1])
        key_name = finding.fix_path[-1]
        in_section = False
        replaced = False
        for idx, raw_line in enumerate(lines):
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            header = parse_section_header(stripped, idx + 1)
            if header is not None:
                in_section = header == section_path
                continue
            if not in_section:
                continue
            lhs, eq, _rhs = raw_line.partition("=")
            if not eq:
                continue
            try:
                lhs_keys = _parse_dotted_key(lhs.strip(), idx + 1)
            except ValueError:
                continue
            if lhs_keys != [key_name]:
                continue
            eq_at = raw_line.index("=")
            span = _find_string_span(raw_line, eq_at + 1)
            if span is None:
                raise FixerError(f"cannot safely rewrite value at {finding.field} (line {idx + 1})")
            new_line = raw_line[:span[0]] + _toml_string(finding.fix_value) + raw_line[span[1]:]
            lines[idx] = new_line
            replaced = True
            break
        if not replaced:
            raise FixerError(f"fix target not found at {'/'.join(map(str, finding.fix_path))}")
    return "\n".join(lines) + ("\n" if text.endswith("\n") or lines else "")


def _planned_contents(fixes_by_path: dict[str, list[Finding]], path_by_display: dict[str, Path]) -> dict[Path, bytes]:
    planned: dict[Path, bytes] = {}
    for display, fixes in fixes_by_path.items():
        path = path_by_display[display]
        if not path.is_file():
            raise FixerError(f"config file disappeared before fix: {path}")
        original = path.read_bytes()
        text = original.decode("utf-8")
        if path.suffix.lower() == ".toml":
            new_text = _fix_toml_text(text, fixes)
        else:
            new_text = _fix_json_text(text, fixes)
        planned[path] = new_text.encode("utf-8")
    return planned


def apply_fixes(findings, *, config_paths, dry_run: bool = False) -> FixResult:
    """Apply every fixable finding. ``config_paths`` maps display -> Path.

    The display paths on findings come from ``ScanReport``; callers pass a
    display->Path mapping built from the scanned paths (see cli).
    """
    fixable = [f for f in findings if f.fixable and f.fix_path and f.fix_value is not None]
    records = [
        FixRecord(f.config_path or "", f.server_name, f.field, applied=not dry_run)
        for f in fixable
    ]
    if not fixable:
        return FixResult(records=[], backups=[], files_changed=0)

    fixes_by_path: dict[str, list[Finding]] = {}
    for finding in fixable:
        fixes_by_path.setdefault(finding.config_path or "", []).append(finding)
    missing = [d for d in fixes_by_path if d not in config_paths]
    if missing:
        raise FixerError(f"cannot map finding(s) to a file: {missing}")

    planned = _planned_contents(fixes_by_path, config_paths)
    backups: list[Path] = []
    if not dry_run:
        for path, content in planned.items():
            original = path.read_bytes()
            if original == content:
                continue
            backup = Path(str(path) + ".bak")
            backup.write_bytes(original)
            backups.append(backup)
            _atomic_write_bytes(path, content)
    return FixResult(records=records, backups=backups, files_changed=0 if dry_run else len(planned))
