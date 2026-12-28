"""Append-only JSONL ledger of tool-output token estimates.

One JSON object per hook invocation. Budgets are evaluated against the
*compressed* (actually emitted) estimates: that is what the model consumes
from tool output passing through QuotaGuard. This v0.1 ledger deliberately
does not attempt to measure whole-model usage (reasoning, system prompts).
"""

from __future__ import annotations

import json
import os
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable, Iterator

from .config import QuotaGuardConfig
from .compressor import CompressionResult

STATUS_OK = "OK"
STATUS_WARN = "WARN"
STATUS_EXCEEDED = "EXCEEDED"

_ENTRY_FIELDS = (
    "timestamp",
    "repo",
    "task_id",
    "tool_name",
    "raw_tokens_est",
    "compressed_tokens_est",
    "saved_tokens_est",
    "artifact_path",
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


@dataclass(frozen=True)
class LedgerEntry:
    timestamp: str
    repo: str
    task_id: str
    tool_name: str
    raw_tokens_est: int
    compressed_tokens_est: int
    saved_tokens_est: int
    artifact_path: str | None

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "repo": self.repo,
            "task_id": self.task_id,
            "tool_name": self.tool_name,
            "raw_tokens_est": int(self.raw_tokens_est),
            "compressed_tokens_est": int(self.compressed_tokens_est),
            "saved_tokens_est": int(self.saved_tokens_est),
            "artifact_path": self.artifact_path,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "LedgerEntry":
        missing = [f for f in _ENTRY_FIELDS if f not in data]
        if missing:
            raise ValueError("missing field(s): " + ", ".join(missing))
        return cls(
            timestamp=str(data["timestamp"]),
            repo=str(data["repo"]),
            task_id=str(data["task_id"]),
            tool_name=str(data["tool_name"]),
            raw_tokens_est=int(data["raw_tokens_est"]),
            compressed_tokens_est=int(data["compressed_tokens_est"]),
            saved_tokens_est=int(data["saved_tokens_est"]),
            artifact_path=None if data["artifact_path"] is None else str(data["artifact_path"]),
        )

    @property
    def date(self):
        return parse_timestamp(self.timestamp).date()


def parse_timestamp(value: str) -> datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


@contextmanager
def _ledger_append_lock(ledger_path: Path):
    """Exclusive cross-process lock via a ``<ledger>.lock`` sidecar file.

    O_APPEND alone is atomic on POSIX but not between handles on Windows
    (concurrent writers overwrite each other's lines), hence the explicit
    lock: ``msvcrt.locking`` on Windows, ``fcntl.flock`` elsewhere.
    """
    lock_path = ledger_path.with_name(ledger_path.name + ".lock")
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o666)
    try:
        if os.name == "nt":
            import msvcrt

            if os.fstat(fd).st_size == 0:
                os.write(fd, b"L")
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            if os.name == "nt":
                import msvcrt

                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(fd, fcntl.LOCK_UN)
        except Exception:
            pass  # closing the fd releases the lock anyway
        os.close(fd)


def append_entry(
    ledger_path: Path,
    *,
    repo: str,
    task_id: str,
    tool_name: str,
    raw_tokens_est: int,
    compressed_tokens_est: int,
    artifact_path: Path | str | None = None,
    timestamp: str | None = None,
) -> LedgerEntry:
    entry = LedgerEntry(
        timestamp=timestamp or utc_now_iso(),
        repo=repo,
        task_id=task_id,
        tool_name=tool_name,
        raw_tokens_est=int(raw_tokens_est),
        compressed_tokens_est=int(compressed_tokens_est),
        saved_tokens_est=int(raw_tokens_est) - int(compressed_tokens_est),
        artifact_path=None if artifact_path is None else str(artifact_path),
    )
    ledger_path = Path(ledger_path)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(entry.to_dict(), ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    # Locked append: seek-to-end + a single write under an exclusive
    # cross-process lock, so concurrent hook/hook-json invocations on
    # Windows and POSIX alike can neither lose nor interleave lines.
    with _ledger_append_lock(ledger_path):
        fd = os.open(ledger_path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o666)
        try:
            os.lseek(fd, 0, os.SEEK_END)
            written = os.write(fd, payload)
        finally:
            os.close(fd)
    if written != len(payload):
        raise OSError(f"short write to ledger {ledger_path}: {written}/{len(payload)} bytes")
    return entry


def append_result(
    ledger_path: Path,
    result: CompressionResult,
    *,
    repo: str,
    task_id: str,
    tool_name: str,
    timestamp: str | None = None,
) -> LedgerEntry:
    return append_entry(
        ledger_path,
        repo=repo,
        task_id=task_id,
        tool_name=tool_name,
        raw_tokens_est=result.raw_tokens_est,
        compressed_tokens_est=result.compressed_tokens_est,
        artifact_path=result.artifact_path,
        timestamp=timestamp,
    )


def iter_entries(ledger_path: Path) -> Iterator[LedgerEntry]:
    """Stream entries line by line (O(1) memory regardless of ledger size).

    Decoding uses ``errors="replace"`` so a stray invalid byte surfaces as a
    precise corrupt-line error instead of an opaque decode crash.
    """
    ledger_path = Path(ledger_path)
    if not ledger_path.is_file():
        return
    with ledger_path.open("r", encoding="utf-8", errors="replace") as handle:
        for lineno, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                yield LedgerEntry.from_dict(json.loads(line))
            except (json.JSONDecodeError, ValueError, TypeError) as exc:
                raise ValueError(f"corrupt ledger {ledger_path}:{lineno}: {exc}") from exc


def read_entries(ledger_path: Path) -> list[LedgerEntry]:
    return list(iter_entries(ledger_path))


def scan_usage_totals(
    ledger_path: Path,
    task_id: str,
    *,
    today=None,
) -> tuple[int, int]:
    """Best-effort ``(daily_used, task_used)`` compressed-token totals.

    Streaming and corrupt-line tolerant: used on the hot hook path after an
    append, where a pre-existing corrupt line must degrade to an approximate
    alert instead of failing the invocation. ``report``/``doctor`` stay
    strict and surface corruption properly.
    """
    ledger_path = Path(ledger_path)
    if not ledger_path.is_file():
        return (0, 0)
    today = today or datetime.now(timezone.utc).date()
    daily_used = 0
    task_used = 0
    with ledger_path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                data = json.loads(line)
                used = data["compressed_tokens_est"]
                if isinstance(used, bool) or not isinstance(used, int):
                    continue
                if parse_timestamp(str(data["timestamp"])).date() == today:
                    daily_used += used
                if str(data["task_id"]) == task_id:
                    task_used += used
            except Exception:
                continue
    return (daily_used, task_used)


def status_for_tokens(used_est: int, budget_tokens: int, warn_ratio: float) -> str:
    """OK / WARN (>= warn_ratio of budget) / EXCEEDED (>= budget). Budget 0 = unlimited."""
    if budget_tokens <= 0:
        return STATUS_OK
    if used_est >= budget_tokens:
        return STATUS_EXCEEDED
    if used_est >= warn_ratio * budget_tokens:
        return STATUS_WARN
    return STATUS_OK


def usage_percent(used_est: int, budget_tokens: int) -> float | None:
    if budget_tokens <= 0:
        return None
    return 100.0 * used_est / budget_tokens


@dataclass(frozen=True)
class LedgerSummary:
    today: object  # datetime.date
    days: int
    period_entries: int
    period_raw_tokens_est: int
    period_compressed_tokens_est: int
    period_saved_tokens_est: int
    today_entries: int
    today_raw_tokens_est: int
    today_compressed_tokens_est: int
    today_saved_tokens_est: int
    daily_status: str
    by_task_compressed: dict
    by_task_status: dict
    by_tool_compressed: dict
    by_tool_raw: dict
    by_tool_saved: dict
    by_tool_entries: dict
    by_task_all_time: dict


def summarize_entries(
    entries: Iterable[LedgerEntry],
    config: QuotaGuardConfig,
    *,
    today=None,
    days: int = 1,
) -> LedgerSummary:
    """Aggregate the last ``days`` days (including today) plus all-time task totals.

    Single streaming pass over ``entries`` (a list is fine, but a generator
    from :func:`iter_entries` keeps memory O(1) on huge ledgers); each
    entry's timestamp is parsed exactly once.
    """
    today = today or datetime.now(timezone.utc).date()
    window_start = today - timedelta(days=max(days - 1, 0))

    period_entries = 0
    period_raw = period_compressed = period_saved = 0
    today_entries = 0
    today_raw = today_compressed = today_saved = 0
    by_task_compressed: dict[str, int] = {}
    by_tool_compressed: dict[str, int] = {}
    by_tool_raw: dict[str, int] = {}
    by_tool_saved: dict[str, int] = {}
    by_tool_entries: dict[str, int] = {}
    task_totals: dict[str, int] = {}  # all-time (a task may span midnight)

    for entry in entries:
        task_totals[entry.task_id] = task_totals.get(entry.task_id, 0) + entry.compressed_tokens_est
        entry_date = entry.date
        if entry_date == today:
            today_entries += 1
            today_raw += entry.raw_tokens_est
            today_compressed += entry.compressed_tokens_est
            today_saved += entry.saved_tokens_est
        if window_start <= entry_date <= today:
            period_entries += 1
            period_raw += entry.raw_tokens_est
            period_compressed += entry.compressed_tokens_est
            period_saved += entry.saved_tokens_est
            by_task_compressed[entry.task_id] = by_task_compressed.get(entry.task_id, 0) + entry.compressed_tokens_est
            by_tool_compressed[entry.tool_name] = by_tool_compressed.get(entry.tool_name, 0) + entry.compressed_tokens_est
            by_tool_raw[entry.tool_name] = by_tool_raw.get(entry.tool_name, 0) + entry.raw_tokens_est
            by_tool_saved[entry.tool_name] = by_tool_saved.get(entry.tool_name, 0) + entry.saved_tokens_est
            by_tool_entries[entry.tool_name] = by_tool_entries.get(entry.tool_name, 0) + 1

    by_task_status = {
        task: status_for_tokens(total, config.task_budget_tokens, config.warn_ratio)
        for task, total in task_totals.items()
    }

    return LedgerSummary(
        today=today,
        days=days,
        period_entries=period_entries,
        period_raw_tokens_est=period_raw,
        period_compressed_tokens_est=period_compressed,
        period_saved_tokens_est=period_saved,
        today_entries=today_entries,
        today_raw_tokens_est=today_raw,
        today_compressed_tokens_est=today_compressed,
        today_saved_tokens_est=today_saved,
        daily_status=status_for_tokens(today_compressed, config.daily_budget_tokens, config.warn_ratio),
        by_task_compressed=by_task_compressed,
        by_task_status=by_task_status,
        by_tool_compressed=by_tool_compressed,
        by_tool_raw=by_tool_raw,
        by_tool_saved=by_tool_saved,
        by_tool_entries=by_tool_entries,
        by_task_all_time=task_totals,
    )


def task_total_compressed(entries: Iterable[LedgerEntry], task_id: str) -> int:
    return sum(e.compressed_tokens_est for e in entries if e.task_id == task_id)


def top_tools(summary: LedgerSummary, limit: int = 5) -> list[tuple[str, int, int, int, int]]:
    """(tool, raw, compressed, saved, entries) ranked by compressed desc, then raw, then name."""
    rows = [
        (
            tool,
            summary.by_tool_raw.get(tool, 0),
            summary.by_tool_compressed.get(tool, 0),
            summary.by_tool_saved.get(tool, 0),
            summary.by_tool_entries.get(tool, 0),
        )
        for tool in summary.by_tool_compressed
    ]
    rows.sort(key=lambda r: (-r[2], -r[1], r[0]))
    return rows[:limit]
