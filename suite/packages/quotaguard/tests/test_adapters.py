from __future__ import annotations

import io
import json

import pytest

from quotaguard.adapters import extract_tool_output, process_hook_payload, serialize_payload
from quotaguard.cli import main
from quotaguard.config import QuotaGuardConfig
from quotaguard.ledger import read_entries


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


def small_config(tmp_path):
    return QuotaGuardConfig(
        daily_budget_tokens=100,
        task_budget_tokens=50,
        warn_ratio=0.80,
        max_output_lines=150,
        max_output_chars=12_000,
        artifacts_dir=tmp_path / ".quotaguard" / "artifacts",
        ledger_path=tmp_path / ".quotaguard" / "ledger.jsonl",
        base_dir=tmp_path,
    )


def big_output(n=500) -> str:
    return "\n".join(f"line {i:04d}: some tool output here" for i in range(1, n + 1))


def run_hook_json(monkeypatch, capsys, payload, *extra):
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    monkeypatch.setattr("sys.stdin", io.StringIO(raw))
    code = main(["hook-json", *extra])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def claude_payload(text, tool="Bash"):
    return {
        "session_id": "s-1",
        "cwd": "/some/repo",
        "hook_event_name": "PostToolUse",
        "tool_name": tool,
        "tool_input": {"command": "make test"},
        "tool_response": text,
    }


# ---------------------------------------------------------------- adapter API

def test_adapter_small_payload_logged_and_unchanged(tmp_path):
    payload = claude_payload("short output\nsecond line\n")
    result = process_hook_payload(payload, small_config(tmp_path), tool_format="claude", task_id="t1")
    assert result.found_text is True
    assert result.changed is False
    assert result.tool_name == "Bash"
    assert result.output_payload == payload
    assert result.entry is not None and result.entry.artifact_path is None
    entries = read_entries(tmp_path / ".quotaguard" / "ledger.jsonl")
    assert len(entries) == 1 and entries[0].tool_name == "Bash" and entries[0].task_id == "t1"


def test_adapter_no_text_and_non_dict_pass_through_without_logging(tmp_path):
    cfg = small_config(tmp_path)
    no_text = process_hook_payload({"tool_name": "Bash", "tool_input": {}}, cfg)
    assert no_text.found_text is False
    assert no_text.output_payload == {"tool_name": "Bash", "tool_input": {}}
    assert no_text.entry is None

    non_dict = process_hook_payload(["not", "a", "dict"], cfg)
    assert non_dict.output_payload == ["not", "a", "dict"]
    assert read_entries(cfg.resolved_ledger_path) == []


def test_adapter_text_blocks_list_is_joined_and_compressed(tmp_path):
    blocks = [{"type": "text", "text": f"line {i:04d}"} for i in range(1, 201)]
    payload = {"tool_name": "Read", "tool_response": blocks}
    result = process_hook_payload(payload, small_config(tmp_path))
    assert result.changed is True
    out = result.output_payload["tool_response"]
    assert len(out) == 1 and out[0]["type"] == "text"
    assert "omitted 130 lines" in out[0]["text"]
    assert out[0]["text"].splitlines()[-1] == "line 0200"


def test_extract_rejects_unknown_format():
    with pytest.raises(ValueError, match="unsupported tool format"):
        extract_tool_output({}, tool_format="bogus")


# ---------------------------------------------------------------- hook-json CLI

def test_hook_json_valid_payload_small_output(repo, monkeypatch, capsys):
    payload = claude_payload("hello\nworld\n")
    code, out, err = run_hook_json(monkeypatch, capsys, payload)
    assert code == 0
    assert json.loads(out) == payload
    assert err == ""
    entries = read_entries(repo / ".quotaguard" / "ledger.jsonl")
    assert len(entries) == 1 and entries[0].tool_name == "Bash"


def test_hook_json_large_output_is_compressed(repo, monkeypatch, capsys):
    raw_text = big_output(500)
    payload = claude_payload(raw_text)
    code, out, err = run_hook_json(monkeypatch, capsys, payload, "--task", "demo")
    assert code == 0  # WARN/EXCEEDED must not break the session without --strict

    decoded = json.loads(out)  # stdout stays valid JSON
    compressed = decoded["tool_response"]
    assert "omitted 430 lines" in compressed
    assert "line 0001" in compressed and "line 0500" in compressed
    assert "line 0250" not in compressed
    # untouched payload fields survive
    assert decoded["session_id"] == "s-1"
    assert decoded["tool_input"] == {"command": "make test"}
    assert decoded["tool_name"] == "Bash"

    artifacts = list((repo / ".quotaguard" / "artifacts").glob("*.log"))
    assert len(artifacts) == 1
    assert artifacts[0].read_text(encoding="utf-8") == raw_text

    entries = read_entries(repo / ".quotaguard" / "ledger.jsonl")
    assert len(entries) == 1
    assert entries[0].task_id == "demo"
    assert entries[0].saved_tokens_est > 0


def test_hook_json_nested_dict_response_preserves_sibling_keys(repo, monkeypatch, capsys):
    payload = claude_payload({"output": big_output(500), "exitCode": 0})
    code, out, err = run_hook_json(monkeypatch, capsys, payload)
    assert code == 0
    decoded = json.loads(out)
    assert "omitted 430 lines" in decoded["tool_response"]["output"]
    assert decoded["tool_response"]["exitCode"] == 0


def test_hook_json_payload_without_text_passes_through_safely(repo, monkeypatch, capsys):
    payload = {"session_id": "s-1", "tool_name": "Bash", "tool_input": {"command": "ls"}}
    code, out, err = run_hook_json(monkeypatch, capsys, payload)
    assert code == 0
    assert json.loads(out) == payload
    assert "WARN" not in err and "EXCEEDED" not in err
    assert read_entries(repo / ".quotaguard" / "ledger.jsonl") == []


def test_hook_json_invalid_json_passes_raw_through(repo, monkeypatch, capsys):
    code, out, err = run_hook_json(monkeypatch, capsys, "this is not json")
    assert code == 0
    assert out == "this is not json"
    assert "invalid JSON" in err
    assert read_entries(repo / ".quotaguard" / "ledger.jsonl") == []


def test_hook_json_codex_format_tool_output(repo, monkeypatch, capsys):
    payload = {"tool_name": "shell", "tool_output": big_output(500)}
    code, out, err = run_hook_json(monkeypatch, capsys, payload, "--tool-format", "codex")
    assert code == 0
    decoded = json.loads(out)
    assert "omitted 430 lines" in decoded["tool_output"]
    entries = read_entries(repo / ".quotaguard" / "ledger.jsonl")
    assert entries[0].tool_name == "shell"


def test_hook_json_strict_returns_2_on_exceeded_but_still_emits_json(repo, monkeypatch, capsys):
    payload = claude_payload(big_output(500))
    code, out, err = run_hook_json(monkeypatch, capsys, payload, "--strict")
    assert code == 2
    assert "EXCEEDED" in err
    decoded = json.loads(out)
    assert "omitted 430 lines" in decoded["tool_response"]


def test_serialize_payload_round_trips_unicode(tmp_path):
    payload = {"tool_name": "Bash", "tool_response": "salida con acentos y ñ"}
    assert json.loads(serialize_payload(payload)) == payload


# ---------------------------------------------------------------- snippet

def test_snippet_prints_claude_and_shell_blocks(capsys):
    assert main(["snippet"]) == 0
    out = capsys.readouterr().out
    assert ".claude/settings.json" in out
    assert '"PostToolUse"' in out
    assert "quotaguard hook-json --tool-format claude" in out
    assert "PowerShell" in out
    assert "quotaguard-hook" in out
    assert "bash" in out
    assert "hook-json --tool-format codex" in out
