"""Deterministic spend, loop and destination analyzer.

Stdlib-only, Python 3.10+. Reads a JSON document with a config and a list of
events, applies the rules that mirror burncap's loop/budget breaker and
chainguard-style destination allowlisting, and returns a stable JSON result.

Loop detection prefers burncap.detector.LoopDetector when importable and falls
back to the same 3-repeats/60s rule otherwise. The stricter decision wins, so
results do not change depending on whether burncap is installed.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from datetime import datetime, timezone
from typing import Any

SCHEMA_RESULT = "spendguard.result/1"
VERSION = "0.1.0"

LOOP_WINDOW_SEC = 60
LOOP_REPEATS = 3
LOOP_PROJECTION_ITERS = 20
DEFAULT_PER_CALL_CAP = 10.0
DEFAULT_DAILY_CAP = 200.0

SENSITIVE_KEYS = {
    "api_key",
    "apikey",
    "token",
    "secret",
    "private_key",
    "password",
    "authorization",
    "seed",
}


def _canon(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sanitize(event: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in event.items() if k.lower() not in SENSITIVE_KEYS}


def _hash_event(event: dict[str, Any]) -> str:
    return hashlib.sha256(_canon(_sanitize(event)).encode("utf-8")).hexdigest()[:16]


def _parse_ts(value: Any, index: int) -> datetime:
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(float(value), tz=timezone.utc)
    text = str(value or "").strip()
    if not text:
        return datetime(2000, 1, 1, tzinfo=timezone.utc) + __import__("datetime").timedelta(seconds=index)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"event {index}: invalid timestamp {value!r}") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _load_loop_detector():
    """Return burncap's LoopDetector when importable, else None."""
    import sys

    candidates = [
        os.environ.get("BUNCAP_PATH", ""),
        "D:/Web3JobAgent",
        "D:/Web3JobAgent/burncap",
    ]
    for path in candidates:
        if path and path not in sys.path:
            sys.path.insert(0, path)
    try:
        from burncap.detector import LoopDetector  # type: ignore

        return LoopDetector
    except Exception:
        return None


def _num(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def analyze(payload: Any) -> dict[str, Any]:
    """Analyze a spendguard input document and return a deterministic result."""
    if not isinstance(payload, dict):
        raise ValueError("input must be a JSON object")
    config = payload.get("config") or {}
    events_in = payload.get("events")
    if not isinstance(events_in, list):
        raise ValueError("config.events must be a list")

    daily_cap = _num(config.get("daily_cap_usd"), 0.0) or None
    per_call_cap = _num(config.get("per_call_cap_usd"), 0.0) or None
    allowed_destinations = {str(d) for d in (config.get("allowed_destinations") or []) if d}
    allowed_chains = {str(c) for c in (config.get("allowed_chains") or []) if c}
    per_tool_caps = {
        str(k): _num(v, 0.0)
        for k, v in (config.get("per_tool_caps_usd") or {}).items()
        if _num(v, 0.0) > 0
    }

    LoopDetector = _load_loop_detector()
    detector = None
    if LoopDetector is not None:
        try:
            detector = LoopDetector(max_usd=1e12, max_repeats=LOOP_REPEATS, max_tool_loops=4)
        except Exception:
            detector = None

    loop_counts: dict[str, list[Any]] = {}
    events_out: list[dict[str, Any]] = []
    loops: list[dict[str, Any]] = []
    total = 0.0
    cumulative = 0.0
    loop_projection = 0.0
    loop_keys: set[str] = set()

    for index, raw in enumerate(events_in):
        if not isinstance(raw, dict):
            raise ValueError(f"event {index} must be an object")
        event = _sanitize(raw)
        tool = str(event.get("tool") or event.get("name") or "unknown")
        chain = str(event.get("chain") or "unknown")
        destination = str(event.get("to") or event.get("destination") or "")
        amount = _num(event.get("amount_usd", event.get("amount")), 0.0)
        model = str(event.get("model") or "unknown")
        ts = _parse_ts(event.get("ts"), index)
        total += amount
        cumulative += amount

        reasons: list[str] = []
        details: list[str] = []

        if destination and allowed_destinations and destination not in allowed_destinations:
            reasons.append("destination_not_allowed")
            details.append(f"destination {destination[:10]}... is not allowlisted")
        if chain != "unknown" and allowed_chains and chain not in allowed_chains:
            reasons.append("chain_not_allowed")
            details.append(f"chain {chain} is not allowlisted")
        if per_call_cap and amount > per_call_cap:
            reasons.append("per_call_cap")
            details.append(f"${amount:.2f} exceeds per-call cap ${per_call_cap:.2f}")
        tool_cap = per_tool_caps.get(tool)
        if tool_cap and amount > tool_cap:
            reasons.append("per_tool_cap")
            details.append(f"${amount:.2f} exceeds per-tool cap ${tool_cap:.2f} for {tool}")

        body = {
            "model": model,
            "messages": [{"role": "assistant", "content": f"{tool} {event.get('args_hash', '')}".strip()}],
            "tools": [{"type": "function", "function": {"name": tool}}],
        }
        key = f"{tool}:{event.get('args_hash', '')}"
        entry = loop_counts.setdefault(key, [])
        entry.append(ts)
        entry[:] = [t for t in entry if (ts - t).total_seconds() <= LOOP_WINDOW_SEC]
        internal_loop = len(entry) >= LOOP_REPEATS

        loop_blocked = False
        if detector is not None:
            try:
                decision = detector.evaluate_request(body)
                loop_blocked = not bool(getattr(decision, "allowed", True))
            except Exception:
                loop_blocked = False
        loop_blocked = loop_blocked or internal_loop
        if loop_blocked:
            reasons.append("loop")
            details.append(f"{tool} repeated {LOOP_REPEATS}+ times in {LOOP_WINDOW_SEC}s")

        if daily_cap:
            if cumulative > daily_cap:
                reasons.append("daily_cap")
                details.append(f"cumulative ${cumulative:.2f} exceeds daily cap ${daily_cap:.2f}")
            elif cumulative >= daily_cap * 0.9:
                reasons.append("daily_cap_near")
                details.append(f"cumulative ${cumulative:.2f} is near daily cap ${daily_cap:.2f}")

        status = "PASS" if not reasons else ("BLOCKED" if any(
            r in {
                "destination_not_allowed",
                "chain_not_allowed",
                "per_call_cap",
                "per_tool_cap",
                "loop",
                "daily_cap",
            } for r in reasons
        ) else "WARN")

        events_out.append(
            {
                "index": index,
                "ts": ts.isoformat().replace("+00:00", "Z"),
                "tool": tool,
                "chain": chain,
                "to": destination,
                "args_hash": str(event.get("args_hash", "")),
                "amount_usd": round(amount, 6),
                "status": status,
                "hash": _hash_event(raw),
                "rules": reasons,
                "message": "; ".join(details) or "ok",
            }
        )

        if status == "BLOCKED" and "loop" in reasons:
            loop_keys.add(f"{tool}:{event.get('args_hash', '')}")

    for key in sorted(loop_keys):
        tool = key.split(":", 1)[0]
        entries = loop_counts.get(key, [])
        if len(entries) >= LOOP_REPEATS:
            loops.append(
                {
                    "key": key,
                    "tool": tool,
                    "count": len(entries),
                    "window_sec": LOOP_WINDOW_SEC,
                    "first_ts": entries[0].isoformat().replace("+00:00", "Z"),
                    "last_ts": entries[-1].isoformat().replace("+00:00", "Z"),
                }
            )
            amounts = [e["amount_usd"] for e in events_out if f"{e['tool']}:{e.get('args_hash', '')}" == key]
            avg = sum(amounts) / len(amounts) if amounts else 0.0
            loop_projection += LOOP_PROJECTION_ITERS * avg

    exposure = round(
        sum(e["amount_usd"] for e in events_out if e["status"] in ("BLOCKED", "WARN")) + loop_projection,
        6,
    )

    blocked_rules = [r for e in events_out for r in e["rules"] if e["status"] == "BLOCKED"]
    if any(r in {"destination_not_allowed", "chain_not_allowed"} for r in blocked_rules):
        risk = "critical"
    elif loops or any(r in {"per_call_cap", "per_tool_cap", "daily_cap"} for r in blocked_rules):
        risk = "high"
    elif any(e["status"] == "WARN" for e in events_out):
        risk = "medium"
    else:
        risk = "low"

    max_amount = max((e["amount_usd"] for e in events_out), default=0.0)
    recommended_daily = min(daily_cap or DEFAULT_DAILY_CAP, max(50.0, math.ceil(total * 0.75))) if total else (daily_cap or DEFAULT_DAILY_CAP)
    recommended_per_call = (
        min(per_call_cap or DEFAULT_PER_CALL_CAP, max(1.0, round(max_amount * 0.5, 2)))
        if max_amount
        else per_call_cap
    )
    per_tool_recommended = {
        tool: min(cap or recommended_per_call, max(1.0, round(max(
            (e["amount_usd"] for e in events_out if e["tool"] == tool), default=0.0
        ) * 0.5, 1.0), 2))
        for tool, cap in per_tool_caps.items()
    }
    for tool in {e["tool"] for e in events_out}:
        per_tool_recommended.setdefault(tool, recommended_per_call)

    blocked_destinations = sorted(
        {e["to"] for e in events_out if e["to"] and e["status"] == "BLOCKED" and "destination_not_allowed" in e["rules"]}
    )

    changes = []
    if abs(recommended_daily - (daily_cap or DEFAULT_DAILY_CAP)) > 1e-9:
        changes.append(
            {
                "rule": "daily_cap_usd",
                "current": daily_cap,
                "recommended": round(recommended_daily, 2),
                "reason": "cap below 75% of observed spend",
            }
        )
    if recommended_per_call is not None and abs(recommended_per_call - (per_call_cap or DEFAULT_PER_CALL_CAP)) > 1e-9:
        changes.append(
            {
                "rule": "per_call_cap_usd",
                "current": per_call_cap,
                "recommended": round(recommended_per_call, 2),
                "reason": "cap at 50% of largest observed call",
            }
        )
    for tool, cap in sorted(per_tool_recommended.items()):
        old = per_tool_caps.get(tool)
        if old is None or abs(cap - old) > 1e-9:
            changes.append(
                {"rule": f"per_tool_caps_usd.{tool}", "current": old, "recommended": round(cap, 2), "reason": "per-tool cap"}
            )
    if blocked_destinations:
        changes.append(
            {
                "rule": "blocked_destinations",
                "current": [],
                "recommended": blocked_destinations,
                "reason": "destinations observed but not allowlisted",
            }
        )
    if loops:
        changes.append(
            {
                "rule": "loop_guard",
                "current": None,
                "recommended": {"window_sec": LOOP_WINDOW_SEC, "repeats": 2},
                "reason": "repeated tool calls detected",
            }
        )

    recommended = {
        "daily_cap_usd": round(recommended_daily, 2),
        "per_call_cap_usd": round(recommended_per_call, 2) if recommended_per_call is not None else None,
        "per_tool_caps_usd": {k: round(v, 2) for k, v in sorted(per_tool_recommended.items())},
        "allowed_destinations": sorted(allowed_destinations),
        "blocked_destinations": blocked_destinations,
        "allowed_chains": sorted(allowed_chains),
        "loop_guard": {"window_sec": LOOP_WINDOW_SEC, "repeats": 2} if loops else None,
    }

    return {
        "schema": SCHEMA_RESULT,
        "tool": "spendguard",
        "version": VERSION,
        "input_hash": hashlib.sha256(_canon(payload).encode("utf-8")).hexdigest()[:16],
        "risk_level": risk,
        "exposure_usd": exposure,
        "exposure_breakdown": {
            "blocked_usd": round(sum(e["amount_usd"] for e in events_out if e["status"] == "BLOCKED"), 6),
            "warned_usd": round(sum(e["amount_usd"] for e in events_out if e["status"] == "WARN"), 6),
            "loop_projection_usd": round(loop_projection, 6),
        },
        "summary": {
            "events": len(events_out),
            "total_spend_usd": round(total, 6),
            "blocked": sum(1 for e in events_out if e["status"] == "BLOCKED"),
            "warned": sum(1 for e in events_out if e["status"] == "WARN"),
            "loops": len(loops),
            "daily_cap_usd": daily_cap,
        },
        "loops": loops,
        "events": events_out,
        "policy_diff": {"current": config, "recommended": recommended, "changes": changes},
        "safe_policy": recommended,
        "meta": {"loop_engine": "burncap" if detector is not None else "fallback"},
    }
