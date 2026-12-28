from __future__ import annotations

import pytest

from quotaguard.config import QuotaGuardConfig


@pytest.fixture()
def small_config(tmp_path):
    """Config with tiny budgets/limits so thresholds are easy to hit."""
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


def write_config(tmp_path, **overrides):
    import json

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
