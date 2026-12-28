"""Native hook payload adapters (Claude Code / Codex PostToolUse JSON).

Contract (v0.2): the client sends a JSON object on stdin, e.g.::

    {"tool_name": "Bash", "tool_input": {...}, "tool_response": "...output..."}

QuotaGuard extracts the tool-output text, runs it through the same
deterministic compressor + ledger as the plain ``hook`` command, and writes
back the same JSON object with the text replaced by its compressed form.
Payloads without extractable text (or non-object payloads) pass through
unchanged and are **not** logged: a hook must never break a session because
a payload shape surprised us.

Alerts are not injected into the payload (unknown fields can upset strict
clients); the CLI reports them on stderr and via ``--strict`` exit code 2,
exactly like ``quotaguard hook``.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from typing import Any

from .compressor import CompressionResult, compress_output
from .config import QuotaGuardConfig
from .ledger import (
    STATUS_OK,
    LedgerEntry,
    append_result,
    scan_usage_totals,
    status_for_tokens,
)

SUPPORTED_FORMATS = ("claude", "codex", "generic")

# Top-level keys searched (in order) for tool-output text, per format.
_TEXT_KEYS: dict[str, tuple[str, ...]] = {
    "claude": ("tool_response", "tool_output", "tool_result", "output", "result", "content"),
    "codex": ("tool_output", "tool_response", "output", "result", "tool_result", "content"),
    "generic": ("tool_output", "tool_response", "output", "result", "tool_result", "content"),
}
# Sub-keys searched when the value at a text key is an object.
_TEXT_SUBKEYS = ("output", "content", "text", "result")


@dataclass(frozen=True)
class ExtractedOutput:
    tool_name: str | None
    text: str
    # Path of dict keys to the text; for "text_blocks" it is (top_key,) and
    # the whole value is replaced by a single text block.
    location: tuple[str, ...]
    kind: str = "field"  # "field" | "text_blocks"


@dataclass(frozen=True)
class HookJsonResult:
    output_payload: Any
    found_text: bool
    changed: bool
    tool_name: str
    compression: CompressionResult | None = None
    entry: LedgerEntry | None = None
    daily_status: str = STATUS_OK
    task_status: str = STATUS_OK
    daily_used_est: int = 0
    task_used_est: int = 0


def _extract_tool_name(payload: dict) -> str | None:
    for key in ("tool_name", "toolName", "name"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    tool = payload.get("tool")
    if isinstance(tool, str) and tool.strip():
        return tool.strip()
    if isinstance(tool, dict):
        name = tool.get("name")
        if isinstance(name, str) and name.strip():
            return name.strip()
    return None


def _block_text(item: Any) -> str | None:
    if not isinstance(item, dict):
        return None
    for key in ("text", "content"):
        value = item.get(key)
        if isinstance(value, str):
            return value
    return None


def extract_tool_output(payload: Any, tool_format: str = "claude") -> ExtractedOutput | None:
    """Find tool-output text in a hook payload. ``None`` = nothing usable."""
    if tool_format not in _TEXT_KEYS:
        raise ValueError(f"unsupported tool format: {tool_format!r} (expected one of {SUPPORTED_FORMATS})")
    if not isinstance(payload, dict):
        return None
    tool_name = _extract_tool_name(payload)
    for key in _TEXT_KEYS[tool_format]:
        if key not in payload:
            continue
        value = payload[key]
        if isinstance(value, str):
            return ExtractedOutput(tool_name, value, (key,))
        if isinstance(value, dict):
            for subkey in _TEXT_SUBKEYS:
                sub = value.get(subkey)
                if isinstance(sub, str):
                    return ExtractedOutput(tool_name, sub, (key, subkey))
            continue
        if isinstance(value, list) and value:
            blocks = [_block_text(item) for item in value]
            if all(block is not None for block in blocks):
                return ExtractedOutput(tool_name, "\n".join(blocks), (key,), kind="text_blocks")
            continue
    return None


def _set_at_location(payload: dict, extracted: ExtractedOutput, new_text: str) -> None:
    if extracted.kind == "text_blocks":
        payload[extracted.location[0]] = [{"type": "text", "text": new_text}]
        return
    node = payload
    for key in extracted.location[:-1]:
        node = node[key]  # extraction guaranteed this path exists as dicts
    node[extracted.location[-1]] = new_text


def _repo_name(config: QuotaGuardConfig) -> str:
    return config.base_dir.name or str(config.base_dir)


def process_hook_payload(
    payload: Any,
    config: QuotaGuardConfig,
    *,
    tool_format: str = "claude",
    task_id: str = "default",
    explicit_tool: str | None = None,
    repo: str | None = None,
) -> HookJsonResult:
    """Compress + log the tool output inside ``payload``; never raises on shape surprises.

    Shape surprises (non-dict payload, no text field, empty text) return the
    payload unchanged with ``found_text=False`` and no ledger entry.
    """
    extracted = extract_tool_output(payload, tool_format)
    if extracted is None or extracted.text == "":
        return HookJsonResult(
            output_payload=copy.deepcopy(payload),
            found_text=False,
            changed=False,
            tool_name=(explicit_tool or "").strip() or "tool",
        )

    tool_name = (explicit_tool or "").strip() or extracted.tool_name or "tool"
    task_id = (task_id or "").strip() or "default"

    compression = compress_output(tool_name, extracted.text, config)
    ledger_path = config.resolved_ledger_path
    entry = append_result(
        ledger_path,
        compression,
        repo=repo or _repo_name(config),
        task_id=task_id,
        tool_name=tool_name,
    )

    output_payload = copy.deepcopy(payload)
    _set_at_location(output_payload, extracted, compression.output_text)

    daily_used, task_used = scan_usage_totals(ledger_path, task_id)
    return HookJsonResult(
        output_payload=output_payload,
        found_text=True,
        changed=compression.truncated,
        tool_name=tool_name,
        compression=compression,
        entry=entry,
        daily_status=status_for_tokens(daily_used, config.daily_budget_tokens, config.warn_ratio),
        task_status=status_for_tokens(task_used, config.task_budget_tokens, config.warn_ratio),
        daily_used_est=daily_used,
        task_used_est=task_used,
    )


def parse_payload(raw: str) -> Any:
    """Parse JSON hook input. Raises ``json.JSONDecodeError`` on invalid input."""
    return json.loads(raw)


def serialize_payload(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False)
