from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from quotaguard.cli import main
from quotaguard.ledger import read_entries

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def write_config(tmp_path, **overrides):
    data = {
        "daily_budget_tokens": 100,
        "task_budget_tokens": 50,
        "warn_ratio": 0.80,
        "max_output_lines": 150,
        "max_output_chars": 12_000,
        "artifacts_dir": ".quotaguard/artifacts",
        "ledger_path": ".quotaguard/ledger.jsonl",
    }
    data.update(overrides)
    (tmp_path / ".quotaguard.json").write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture()
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    write_config(tmp_path)
    return tmp_path


def run_hook(monkeypatch, capsys, text, *extra):
    monkeypatch.setattr("sys.stdin", io.StringIO(text))
    code = main(["hook", "--tool", "bash", "--task", "t1", *extra])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def big_output(n=500) -> str:
    return "\n".join(f"line {i:04d}: some tool output here" for i in range(1, n + 1))


# ---------------------------------------------------------------- init

def test_init_writes_valid_default_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["init"]) == 0
    data = json.loads((tmp_path / ".quotaguard.json").read_text(encoding="utf-8"))
    assert data["warn_ratio"] == 0.80
    assert data["max_output_lines"] == 150
    assert data["max_output_chars"] == 12_000
    assert data["ledger_path"] == ".quotaguard/ledger.jsonl"


def test_init_refuses_to_overwrite(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".quotaguard.json").write_text('{"keep": 1}', encoding="utf-8")
    assert main(["init"]) == 1
    assert (tmp_path / ".quotaguard.json").read_text(encoding="utf-8") == '{"keep": 1}'


# ---------------------------------------------------------------- hook

def test_hook_below_limit_passes_through_and_logs(repo, monkeypatch, capsys):
    text = "short output\nsecond line\n"
    code, out, err = run_hook(monkeypatch, capsys, text)
    assert code == 0
    assert out == text
    assert err == ""
    entries = read_entries(repo / ".quotaguard" / "ledger.jsonl")
    assert len(entries) == 1
    assert entries[0].tool_name == "bash" and entries[0].task_id == "t1"
    assert entries[0].artifact_path is None
    assert not list((repo / ".quotaguard" / "artifacts").glob("*.log")) if (repo / ".quotaguard" / "artifacts").exists() else True


def test_hook_compresses_500_lines_and_warns(repo, monkeypatch, capsys):
    code, out, err = run_hook(monkeypatch, capsys, big_output(500))
    assert code == 0  # WARN must not break the flow
    assert "omitted 430 lines" in out
    assert "line 0001" in out and "line 0500" in out
    assert "line 0250" not in out
    assert "WARN" in err or "EXCEEDED" in err

    artifacts = list((repo / ".quotaguard" / "artifacts").glob("*.log"))
    assert len(artifacts) == 1
    assert len(artifacts[0].read_text(encoding="utf-8").splitlines()) == 500

    entries = read_entries(repo / ".quotaguard" / "ledger.jsonl")
    assert len(entries) == 1
    assert entries[0].saved_tokens_est > 0
    assert entries[0].artifact_path.endswith(artifacts[0].name)


def test_hook_strict_returns_2_on_exceeded(repo, monkeypatch, capsys):
    # Tiny budgets in fixture config: a 500-line output exceeds both.
    code, out, err = run_hook(monkeypatch, capsys, big_output(500), "--strict")
    assert code == 2
    assert "EXCEEDED" in err
    assert "omitted 430 lines" in out


def test_hook_via_real_subprocess_stdin(tmp_path):
    write_config(tmp_path)
    env = {**os.environ, "PYTHONPATH": str(PROJECT_ROOT)}
    proc = subprocess.run(
        [sys.executable, "-m", "quotaguard", "hook", "--tool", "bash", "--task", "sub"],
        input=big_output(500),
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env=env,
        timeout=60,
    )
    assert proc.returncode == 0
    assert "omitted 430 lines" in proc.stdout
    assert "line 0500" in proc.stdout
    assert read_entries(tmp_path / ".quotaguard" / "ledger.jsonl")[0].saved_tokens_est > 0


# ---------------------------------------------------------------- report

def test_report_empty_ledger(repo, capsys):
    assert main(["report"]) == 0
    out = capsys.readouterr().out
    assert "Tokens consumed (compressed est.): 0" in out
    assert "[OK]" in out
    assert "unlimited" not in out  # fixture config sets a real budget


def test_report_shows_totals_status_and_top_tool(repo, monkeypatch, capsys):
    run_hook(monkeypatch, capsys, big_output(500))
    capsys.readouterr()
    assert main(["report"]) == 0
    out = capsys.readouterr().out
    assert "Tokens saved (est.): " in out
    assert "EXCEEDED" in out or "WARN" in out
    assert "bash" in out
    assert "%" in out


def test_report_rejects_zero_days(repo):
    with pytest.raises(SystemExit) as excinfo:
        main(["report", "--days", "0"])
    assert excinfo.value.code == 2


# ---------------------------------------------------------------- clean

def test_clean_removes_only_old_artifacts(repo, capsys):
    artifacts = repo / ".quotaguard" / "artifacts"
    artifacts.mkdir(parents=True)
    old = artifacts / "old.log"
    new = artifacts / "new.log"
    old.write_text("old", encoding="utf-8")
    new.write_text("new", encoding="utf-8")
    eight_days_ago = time.time() - 8 * 86_400
    os.utime(old, (eight_days_ago, eight_days_ago))

    assert main(["clean", "--older-than-days", "7"]) == 0
    out = capsys.readouterr().out
    assert "removed 1" in out
    assert not old.exists()
    assert new.exists()


def test_clean_without_artifacts_dir_is_noop(repo, capsys):
    assert main(["clean", "--older-than-days", "7"]) == 0
    assert "nothing to clean" in capsys.readouterr().out
