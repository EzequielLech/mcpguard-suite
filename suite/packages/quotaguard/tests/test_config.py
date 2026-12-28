from __future__ import annotations

import json

import pytest

from quotaguard.config import QuotaGuardConfig, load_config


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
    path = tmp_path / ".quotaguard.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_defaults_when_no_config_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cfg = load_config(start_dir=tmp_path)
    assert cfg.daily_budget_tokens == 500_000
    assert cfg.task_budget_tokens == 100_000
    assert cfg.warn_ratio == 0.80
    assert cfg.max_output_lines == 150
    assert cfg.max_output_chars == 12_000
    assert cfg.resolved_artifacts_dir == tmp_path / ".quotaguard" / "artifacts"
    assert cfg.resolved_ledger_path == tmp_path / ".quotaguard" / "ledger.jsonl"


def test_load_json_resolves_paths_against_config_dir(tmp_path):
    write_config(tmp_path, daily_budget_tokens=1234, warn_ratio=0.5)
    cfg = load_config(start_dir=tmp_path)
    assert cfg.daily_budget_tokens == 1234
    assert cfg.warn_ratio == 0.5
    assert cfg.task_budget_tokens == 50
    assert cfg.resolved_ledger_path == tmp_path / ".quotaguard" / "ledger.jsonl"


def test_find_config_walks_up_from_subdirectory(tmp_path):
    write_config(tmp_path, daily_budget_tokens=777)
    subdir = tmp_path / "a" / "b"
    subdir.mkdir(parents=True)
    cfg = load_config(start_dir=subdir)
    assert cfg.daily_budget_tokens == 777
    assert cfg.base_dir == tmp_path.resolve()


@pytest.mark.parametrize(
    "override",
    [
        {"warn_ratio": 0},
        {"warn_ratio": 1.5},
        {"warn_ratio": "high"},
        {"daily_budget_tokens": -1},
        {"daily_budget_tokens": 12.5},
        {"daily_budget_tokens": True},
        {"max_output_lines": 10},  # below HEAD+TAIL display minimum
        {"max_output_chars": 0},
        {"ledgr_path": ".quotaguard/ledger.jsonl"},  # typo -> unknown key
    ],
)
def test_invalid_config_values_are_rejected(tmp_path, override):
    write_config(tmp_path, **override)
    with pytest.raises(ValueError):
        load_config(start_dir=tmp_path)


def test_invalid_json_is_rejected(tmp_path):
    (tmp_path / ".quotaguard.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        load_config(start_dir=tmp_path)


def test_missing_explicit_config_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "nope.json")


def test_config_round_trip_via_to_dict(tmp_path):
    write_config(tmp_path)
    cfg = load_config(start_dir=tmp_path)
    clone = QuotaGuardConfig.from_dict(json.loads(json.dumps(cfg.to_dict())), base_dir=cfg.base_dir)
    assert clone.to_dict() == cfg.to_dict()
