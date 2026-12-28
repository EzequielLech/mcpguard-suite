from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from quotaguard.config import QuotaGuardConfig
from quotaguard.ledger import (
    STATUS_EXCEEDED,
    STATUS_OK,
    STATUS_WARN,
    append_entry,
    read_entries,
    status_for_tokens,
    summarize_entries,
    task_total_compressed,
    top_tools,
)

TODAY = datetime.now(timezone.utc).date()


def ts(days_ago: int = 0) -> str:
    day = TODAY - timedelta(days=days_ago)
    return f"{day.isoformat()}T12:00:00Z"


def cfg(daily=100, task=50, warn=0.8):
    return QuotaGuardConfig(
        daily_budget_tokens=daily,
        task_budget_tokens=task,
        warn_ratio=warn,
        base_dir=Path("."),
    )


def add(path, *, compressed, raw=None, task="t1", tool="bash", when=0, artifact=None):
    return append_entry(
        path,
        repo="repo",
        task_id=task,
        tool_name=tool,
        raw_tokens_est=compressed * 4 if raw is None else raw,
        compressed_tokens_est=compressed,
        artifact_path=artifact,
        timestamp=ts(when),
    )


def test_append_creates_file_and_round_trips(tmp_path):
    ledger = tmp_path / ".quotaguard" / "ledger.jsonl"
    entry = add(ledger, compressed=25)
    assert ledger.is_file()
    lines = ledger.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    data = json.loads(lines[0])
    assert data == entry.to_dict()
    assert data["saved_tokens_est"] == data["raw_tokens_est"] - data["compressed_tokens_est"]
    assert data["artifact_path"] is None

    add(ledger, compressed=10, tool="grep", artifact=tmp_path / "a.log")
    entries = read_entries(ledger)
    assert [e.tool_name for e in entries] == ["bash", "grep"]
    assert entries[1].artifact_path.endswith("a.log")


def test_read_missing_ledger_returns_empty(tmp_path):
    assert read_entries(tmp_path / "missing.jsonl") == []


def test_corrupt_ledger_line_raises_with_lineno(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    add(ledger, compressed=1)  # valid line 1
    with ledger.open("a", encoding="utf-8") as handle:
        handle.write("{broken\n")  # corrupt line 2
    with pytest.raises(ValueError, match=":2:"):
        read_entries(ledger)


def test_status_thresholds_and_boundaries():
    assert status_for_tokens(0, 100, 0.8) == STATUS_OK
    assert status_for_tokens(79, 100, 0.8) == STATUS_OK
    assert status_for_tokens(80, 100, 0.8) == STATUS_WARN
    assert status_for_tokens(99, 100, 0.8) == STATUS_WARN
    assert status_for_tokens(100, 100, 0.8) == STATUS_EXCEEDED
    assert status_for_tokens(10_000, 0, 0.8) == STATUS_OK  # 0 = unlimited


def test_daily_and_task_aggregation(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    add(ledger, compressed=30, task="t1", tool="bash")
    add(ledger, compressed=20, task="t1", tool="grep")
    add(ledger, compressed=10, task="t2", tool="bash")
    add(ledger, compressed=999, task="t1", tool="bash", when=3)  # outside today

    entries = read_entries(ledger)
    assert task_total_compressed(entries, "t1") == 30 + 20 + 999

    summary = summarize_entries(entries, cfg(daily=100, task=50, warn=0.8), today=TODAY, days=1)
    assert summary.today_compressed_tokens_est == 60
    assert summary.daily_status == STATUS_OK  # 60/100 < 80%
    assert summary.by_task_compressed == {"t1": 50, "t2": 10}
    assert summary.by_task_status["t1"] == STATUS_EXCEEDED  # all-time 1049 >= 50
    assert summary.by_task_status["t2"] == STATUS_OK

    top = top_tools(summary)
    assert top[0][0] == "bash" and top[0][2] == 40  # compressed today/period


def test_days_window_includes_older_entries(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    add(ledger, compressed=10, when=0)
    add(ledger, compressed=20, when=2)
    add(ledger, compressed=40, when=9)
    entries = read_entries(ledger)
    summary = summarize_entries(entries, cfg(daily=100), today=TODAY, days=3)
    assert summary.period_compressed_tokens_est == 30
    assert summary.today_compressed_tokens_est == 10
