from __future__ import annotations

import io
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime as dt_class
from datetime import timedelta, timezone
from pathlib import Path

import quotaguard.compressor as compressor_module
from quotaguard.cli import main
from quotaguard.compressor import compress_output
from quotaguard.config import QuotaGuardConfig, load_config_lenient
from quotaguard.ledger import append_entry, iter_entries, read_entries, scan_usage_totals, summarize_entries

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TODAY = dt_class.now(timezone.utc).date()


def small_config(tmp_path, **overrides):
    values = dict(
        daily_budget_tokens=500_000,
        task_budget_tokens=100_000,
        warn_ratio=0.80,
        max_output_lines=150,
        max_output_chars=12_000,
        artifacts_dir=tmp_path / ".quotaguard" / "artifacts",
        ledger_path=tmp_path / ".quotaguard" / "ledger.jsonl",
        base_dir=tmp_path,
    )
    values.update(overrides)
    return QuotaGuardConfig(**values)


def write_config(tmp_path, **overrides):
    data = {
        "daily_budget_tokens": 500_000,
        "task_budget_tokens": 100_000,
        "warn_ratio": 0.80,
        "max_output_lines": 150,
        "max_output_chars": 12_000,
        "artifacts_dir": ".quotaguard/artifacts",
        "ledger_path": ".quotaguard/ledger.jsonl",
    }
    data.update(overrides)
    (tmp_path / ".quotaguard.json").write_text(json.dumps(data), encoding="utf-8")


# ---------------------------------------------------------------- extreme inputs

def test_single_giant_line_500kb_is_elided(tmp_path):
    raw = "x" * 500_000
    result = compress_output("bash", raw, small_config(tmp_path))
    assert result.truncated is True
    assert result.raw_lines == 1
    assert result.artifact_path.read_bytes() == raw.encode("utf-8")
    assert len(result.output_text) < 5_000
    assert "chars omitted" in result.output_text
    assert result.saved_tokens_est > 0


def test_many_long_lines_displayed_head_tail_are_elided(tmp_path):
    raw = "\n".join("x" * 6_000 for _ in range(100))  # 100 lines (<150) but ~600KB
    result = compress_output("bash", raw, small_config(tmp_path))
    assert result.truncated is True
    assert result.artifact_path.read_bytes() == raw.encode("utf-8")
    assert len(result.output_text) < 100_000  # head/tail lines elided, not emitted whole
    assert result.output_text.count("chars omitted") >= 1
    assert result.saved_tokens_est > 0


def test_crlf_artifact_is_byte_exact(tmp_path):
    raw = "\r\n".join(f"line {i:04d}" for i in range(1, 201))
    result = compress_output("bash", raw, small_config(tmp_path))
    assert result.truncated is True
    assert result.artifact_path.read_bytes() == raw.encode("utf-8")
    assert result.output_text.splitlines()[0] == "line 0001"
    assert result.output_text.splitlines()[-1] == "line 0200"


def test_unicode_emoji_round_trips(tmp_path):
    raw = "\n".join(f"🚀 línea {i:04d} — café ☕" for i in range(1, 201))
    result = compress_output("bash", raw, small_config(tmp_path))
    assert result.artifact_path.read_text(encoding="utf-8") == raw
    assert "🚀" in result.output_text
    assert "omitted 130 lines" in result.output_text


def test_lone_surrogate_never_crashes_compressor(tmp_path):
    raw = "\ud800bad surrogate line\n" * 200
    result = compress_output("bash", raw, small_config(tmp_path))
    assert result.truncated is True
    artifact_text = result.artifact_path.read_bytes().decode("utf-8")  # valid UTF-8 now
    assert "�" in artifact_text
    assert "omitted 130 lines" in result.output_text


def test_nul_and_invalid_utf8_via_real_subprocess_stdin(tmp_path, monkeypatch):
    write_config(tmp_path)
    monkeypatch.chdir(tmp_path)
    env = {**os.environ, "PYTHONPATH": str(PROJECT_ROOT)}
    proc = subprocess.run(
        [sys.executable, "-m", "quotaguard", "hook", "--tool", "bash"],
        input=b"\xff\xfe invalid \x00 bytes line\n" * 200,
        capture_output=True,
        cwd=tmp_path,
        env=env,
        timeout=60,
    )
    assert proc.returncode == 0
    assert b"omitted 130 lines" in proc.stdout
    assert b"\x00" in proc.stdout
    artifacts = list((tmp_path / ".quotaguard" / "artifacts").glob("*.log"))
    assert len(artifacts) == 1
    assert "�" in artifacts[0].read_bytes().decode("utf-8")


# ---------------------------------------------------------------- filenames

def test_windows_illegal_tool_name_chars_are_sanitized(tmp_path):
    tool = 'a/b:c*d?e"f<g>h|i\\j'
    result = compress_output(tool, "\n".join(f"l{i}" for i in range(200)), small_config(tmp_path))
    assert result.artifact_path.is_file()
    assert result.artifact_path.is_relative_to(small_config(tmp_path).resolved_artifacts_dir)
    assert not any(ch in result.artifact_path.name for ch in '\\/:*?"<>| ')


def test_absurdly_long_tool_name_stays_within_filename_limits(tmp_path):
    result = compress_output("t" * 500, "\n".join(f"l{i}" for i in range(200)), small_config(tmp_path))
    assert result.artifact_path.is_file()
    assert len(result.artifact_path.name) < 120


def test_artifact_collision_gets_numeric_suffix(tmp_path, monkeypatch):
    class Frozen(dt_class):
        @classmethod
        def now(cls, tz=None):
            return dt_class(2026, 12, 26, 12, 0, 0, tzinfo=timezone.utc)

    monkeypatch.setattr(compressor_module, "datetime", Frozen)
    cfg = small_config(tmp_path)
    raw = "\n".join(f"l{i}" for i in range(200))
    first = compress_output("bash", raw, cfg)
    second = compress_output("bash", raw, cfg)
    assert first.artifact_path != second.artifact_path
    assert second.artifact_path.name.endswith("_2.log")
    assert first.artifact_path.read_text(encoding="utf-8") == raw
    assert second.artifact_path.read_text(encoding="utf-8") == raw
    assert not list(cfg.resolved_artifacts_dir.glob(".partial-*"))  # no temp leftovers


# ---------------------------------------------------------------- concurrency

def test_concurrent_ledger_appends_never_interleave(tmp_path):
    ledger = tmp_path / ".quotaguard" / "ledger.jsonl"

    def append_many(worker):
        for i in range(25):
            append_entry(
                ledger,
                repo="repo",
                task_id="t1",
                tool_name=f"tool-{worker}-{i}",
                raw_tokens_est=40,
                compressed_tokens_est=10,
            )

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(append_many, range(8)))

    entries = read_entries(ledger)  # raises if any line interleaved/corrupt
    assert len(entries) == 200
    assert len({e.tool_name for e in entries}) == 200


# ---------------------------------------------------------------- corrupt config / ledger

def test_lenient_config_falls_back_to_defaults_with_warning(tmp_path):
    (tmp_path / ".quotaguard.json").write_text("{not json", encoding="utf-8")
    warn = io.StringIO()
    cfg = load_config_lenient(start_dir=tmp_path, warn_stream=warn)
    assert cfg.daily_budget_tokens == 500_000
    assert cfg.base_dir == tmp_path.resolve()
    assert "ignoring invalid config" in warn.getvalue()


def test_hook_with_corrupt_config_warns_but_still_compresses(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".quotaguard.json").write_text("{broken", encoding="utf-8")
    monkeypatch.setattr("sys.stdin", io.StringIO("\n".join(f"l{i}" for i in range(200))))
    assert main(["hook", "--tool", "bash"]) == 0
    captured = capsys.readouterr()
    assert "omitted 130 lines" in captured.out  # defaults: max_output_lines=150
    assert "ignoring invalid config" in captured.err
    assert len(read_entries(tmp_path / ".quotaguard" / "ledger.jsonl")) == 1


def test_scan_usage_totals_tolerates_corrupt_lines(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    append_entry(
        ledger, repo="r", task_id="t1", tool_name="bash",
        raw_tokens_est=400, compressed_tokens_est=100,
        timestamp=f"{TODAY.isoformat()}T12:00:00Z",
    )
    with ledger.open("a", encoding="utf-8") as handle:
        handle.write("{corrupt\n")
    daily, task = scan_usage_totals(ledger, "t1", today=TODAY)
    assert (daily, task) == (100, 100)


def test_summarize_streams_from_iter_entries(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    for i in range(50):
        append_entry(
            ledger, repo="r", task_id="t1", tool_name="bash",
            raw_tokens_est=40, compressed_tokens_est=10,
            timestamp=f"{TODAY.isoformat()}T12:00:00Z",
        )
    yesterday = (TODAY - timedelta(days=1)).isoformat()
    append_entry(
        ledger, repo="r", task_id="t1", tool_name="bash",
        raw_tokens_est=40, compressed_tokens_est=10,
        timestamp=f"{yesterday}T12:00:00Z",
    )
    summary = summarize_entries(iter_entries(ledger), small_config(tmp_path), today=TODAY, days=1)
    assert summary.today_entries == 50
    assert summary.today_compressed_tokens_est == 500
    assert summary.by_task_all_time["t1"] == 510
    assert len(list(iter_entries(tmp_path / "missing.jsonl"))) == 0


# ---------------------------------------------------------------- deep JSON / doctor

def test_hook_json_deeply_nested_payload_passes_through(tmp_path, monkeypatch, capsys):
    write_config(tmp_path)
    monkeypatch.chdir(tmp_path)
    raw = '{"tool_name":"Bash","tool_response":' + "[" * 2000 + "]" * 2000 + "}"
    monkeypatch.setattr("sys.stdin", io.StringIO(raw))
    assert main(["hook-json"]) == 0
    assert capsys.readouterr().out == raw


def test_doctor_ok_on_valid_setup(tmp_path, monkeypatch, capsys):
    write_config(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["doctor"]) == 0
    out = capsys.readouterr().out
    assert "[OK] config" in out and "[OK] ledger" in out and "[OK] artifacts" in out
    assert "doctor: OK" in out


def test_doctor_fails_on_corrupt_config(tmp_path, monkeypatch, capsys):
    (tmp_path / ".quotaguard.json").write_text("{bad", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert main(["doctor"]) == 1
    out = capsys.readouterr().out
    assert "[FAIL] config" in out
    assert "doctor: FAIL" in out


def test_doctor_fails_on_corrupt_ledger(tmp_path, monkeypatch, capsys):
    write_config(tmp_path)
    (tmp_path / ".quotaguard").mkdir()
    (tmp_path / ".quotaguard" / "ledger.jsonl").write_text("{broken\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert main(["doctor"]) == 1
    out = capsys.readouterr().out
    assert "[FAIL] ledger" in out
