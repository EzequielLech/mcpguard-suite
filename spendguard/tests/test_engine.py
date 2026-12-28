"""Engine tests: the three real fixtures plus edge cases."""

from __future__ import annotations

import json
import pathlib

import pytest

from engine import analyze

FIXTURES = pathlib.Path(__file__).resolve().parents[1] / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_loop_infinite_is_detected_with_projection():
    result = analyze(_load("loop_infinite.json"))
    assert result["risk_level"] == "high"
    assert len(result["loops"]) == 1
    assert result["loops"][0]["count"] == 8
    assert [e["status"] for e in result["events"]][:2] == ["PASS", "PASS"]
    assert all(e["status"] == "BLOCKED" for e in result["events"][2:])
    assert result["exposure_breakdown"]["loop_projection_usd"] > 0
    assert result["exposure_usd"] == pytest.approx(10.4, rel=1e-6)
    assert any(c["rule"] == "loop_guard" for c in result["policy_diff"]["changes"])


def test_risky_cap_is_high_and_differs_from_current():
    result = analyze(_load("risky_cap.json"))
    assert result["risk_level"] == "high"
    assert result["summary"]["blocked"] == 1
    assert result["summary"]["warned"] == 1
    assert result["exposure_usd"] == pytest.approx(360.0, rel=1e-6)
    rules = {c["rule"] for c in result["policy_diff"]["changes"]}
    assert "daily_cap_usd" in rules
    assert "per_call_cap_usd" in rules


def test_invalid_destination_is_critical():
    result = analyze(_load("invalid_destination.json"))
    assert result["risk_level"] == "critical"
    assert result["events"][-1]["status"] == "BLOCKED"
    assert "destination_not_allowed" in result["events"][-1]["rules"]
    assert result["exposure_usd"] == pytest.approx(200.0, rel=1e-6)
    assert result["safe_policy"]["blocked_destinations"] == [
        "0xbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    ]


def test_output_is_deterministic():
    payload = _load("loop_infinite.json")
    assert analyze(payload) == analyze(json.loads(json.dumps(payload)))


def test_secrets_are_redacted_from_output():
    payload = _load("invalid_destination.json")
    payload["events"][0]["api_key"] = "sk-live-should-not-appear"
    text = json.dumps(analyze(payload))
    assert "sk-live-should-not-appear" not in text


def test_malformed_input_raises_clean_error():
    with pytest.raises(ValueError):
        analyze([])
    with pytest.raises(ValueError):
        analyze({"config": {}})
    with pytest.raises(ValueError):
        analyze({"events": "not-a-list"})


def test_burncap_engine_is_used_when_available():
    try:
        import burncap.detector  # noqa: F401
    except Exception:
        pytest.skip("burncap not available")
    assert analyze(_load("loop_infinite.json"))["meta"]["loop_engine"] == "burncap"
