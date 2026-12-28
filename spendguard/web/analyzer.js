
/* SpendGuard browser analyzer.
 * Port of the rules in ../engine.py (same thresholds, same statuses).
 * The UI hash is a correlation id (FNV-1a); the Python audit uses SHA-256.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.SpendGuardAnalyzer = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var LOOP_WINDOW_SEC = 60;
  var LOOP_REPEATS = 3;
  var LOOP_PROJECTION_ITERS = 20;
  var DEFAULT_PER_CALL_CAP = 10;
  var DEFAULT_DAILY_CAP = 200;
  var SENSITIVE = {
    api_key: 1, apikey: 1, token: 1, secret: 1, private_key: 1,
    password: 1, authorization: 1, seed: 1
  };

  function canon(value) {
    if (value === null || typeof value !== "object") return JSON.stringify(value);
    if (Array.isArray(value)) return "[" + value.map(canon).join(",") + "]";
    var keys = Object.keys(value).sort();
    return "{" + keys.map(function (k) { return JSON.stringify(k) + ":" + canon(value[k]); }).join(",") + "}";
  }

  function sanitize(event) {
    var out = {};
    Object.keys(event).forEach(function (k) {
      if (!SENSITIVE[k.toLowerCase()]) out[k] = event[k];
    });
    return out;
  }

  function fnv1a(text) {
    var h = 0x811c9dc5;
    for (var i = 0; i < text.length; i++) {
      h ^= text.charCodeAt(i);
      h = (h * 0x01000193) >>> 0;
    }
    return ("00000000" + h.toString(16)).slice(-8);
  }

  function num(value, fallback) {
    var n = typeof value === "number" ? value : parseFloat(value);
    return Number.isFinite(n) ? n : fallback;
  }

  function round2(value) {
    return Math.round((value + Number.EPSILON) * 100) / 100;
  }

  function analyze(payload) {
    if (!payload || typeof payload !== "object") throw new Error("input must be a JSON object");
    var config = payload.config || {};
    var eventsIn = payload.events;
    if (!Array.isArray(eventsIn)) throw new Error("config.events must be a list");

    var dailyCap = num(config.daily_cap_usd, 0) || null;
    var perCallCap = num(config.per_call_cap_usd, 0) || null;
    var allowedDest = new Set((config.allowed_destinations || []).map(String));
    var allowedChains = new Set((config.allowed_chains || []).map(String));
    var perToolCaps = {};
    Object.keys(config.per_tool_caps_usd || {}).forEach(function (k) {
      var v = num(config.per_tool_caps_usd[k], 0);
      if (v > 0) perToolCaps[k] = v;
    });

    var loopCounts = new Map();
    var eventsOut = [];
    var loops = [];
    var total = 0, cumulative = 0, loopProjection = 0;

    eventsIn.forEach(function (raw, index) {
      if (!raw || typeof raw !== "object") throw new Error("event " + index + " must be an object");
      var event = sanitize(raw);
      var tool = String(event.tool || event.name || "unknown");
      var chain = String(event.chain || "unknown");
      var destination = String(event.to || event.destination || "");
      var amount = num(event.amount_usd !== undefined ? event.amount_usd : event.amount, 0);
      var tsValue = event.ts;
      var tsMs = tsValue === undefined || tsValue === null || tsValue === ""
        ? Date.UTC(2000, 0, 1) + index * 1000
        : (typeof tsValue === "number" ? tsValue : Date.parse(String(tsValue).replace("Z", "+00:00")));
      if (!Number.isFinite(tsMs)) throw new Error("event " + index + ": invalid timestamp");
      var ts = new Date(tsMs);

      total += amount;
      cumulative += amount;

      var reasons = [];
      var details = [];

      if (destination && allowedDest.size && !allowedDest.has(destination)) {
        reasons.push("destination_not_allowed");
        details.push("destination is not allowlisted");
      }
      if (chain !== "unknown" && allowedChains.size && !allowedChains.has(chain)) {
        reasons.push("chain_not_allowed");
        details.push("chain is not allowlisted");
      }
      if (perCallCap && amount > perCallCap) {
        reasons.push("per_call_cap");
        details.push("$" + amount.toFixed(2) + " exceeds per-call cap $" + perCallCap.toFixed(2));
      }
      if (perToolCaps[tool] && amount > perToolCaps[tool]) {
        reasons.push("per_tool_cap");
        details.push("$" + amount.toFixed(2) + " exceeds per-tool cap $" + perToolCaps[tool].toFixed(2));
      }

      var key = tool + ":" + (event.args_hash || "");
      var entry = loopCounts.get(key) || [];
      entry.push(tsMs);
      entry = entry.filter(function (t) { return tsMs - t <= LOOP_WINDOW_SEC * 1000; });
      loopCounts.set(key, entry);
      if (entry.length >= LOOP_REPEATS) {
        reasons.push("loop");
        details.push(tool + " repeated " + LOOP_REPEATS + "+ times in " + LOOP_WINDOW_SEC + "s");
      }

      if (dailyCap) {
        if (cumulative > dailyCap) {
          reasons.push("daily_cap");
          details.push("cumulative $" + cumulative.toFixed(2) + " exceeds daily cap $" + dailyCap.toFixed(2));
        } else if (cumulative >= dailyCap * 0.9) {
          reasons.push("daily_cap_near");
          details.push("cumulative $" + cumulative.toFixed(2) + " is near daily cap $" + dailyCap.toFixed(2));
        }
      }

      var blocking = {
        destination_not_allowed: 1, chain_not_allowed: 1, per_call_cap: 1,
        per_tool_cap: 1, loop: 1, daily_cap: 1
      };
      var status = reasons.length === 0 ? "PASS" : (reasons.some(function (r) { return blocking[r]; }) ? "BLOCKED" : "WARN");

      eventsOut.push({
        index: index,
        ts: new Date(tsMs).toISOString(),
        tool: tool,
        chain: chain,
        to: destination,
        args_hash: String(event.args_hash || ""),
        amount_usd: Math.round(amount * 1e6) / 1e6,
        status: status,
        hash: fnv1a(canon(sanitize(raw))).slice(0, 16),
        rules: reasons,
        message: details.join("; ") || "ok"
      });
    });

    loopCounts.forEach(function (entry, key) {
      if (entry.length < LOOP_REPEATS) return;
      var tool = key.split(":")[0];
      loops.push({
        key: key,
        tool: tool,
        count: entry.length,
        window_sec: LOOP_WINDOW_SEC,
        first_ts: new Date(entry[0]).toISOString(),
        last_ts: new Date(entry[entry.length - 1]).toISOString()
      });
      var amounts = eventsOut.filter(function (e) {
        return (e.tool + ":" + (e.args_hash || "")) === key;
      }).map(function (e) { return e.amount_usd; });
      var avg = amounts.length ? amounts.reduce(function (a, b) { return a + b; }, 0) / amounts.length : 0;
      loopProjection += LOOP_PROJECTION_ITERS * avg;
    });

    loops.sort(function (a, b) { return a.key.localeCompare(b.key); });

    var exposure = Math.round((eventsOut.reduce(function (sum, e) {
      return sum + (e.status === "BLOCKED" || e.status === "WARN" ? e.amount_usd : 0);
    }, 0) + loopProjection) * 1e6) / 1e6;

    var blockedRules = [];
    eventsOut.forEach(function (e) { if (e.status === "BLOCKED") e.rules.forEach(function (r) { blockedRules.push(r); }); });
    var risk;
    if (blockedRules.some(function (r) { return r === "destination_not_allowed" || r === "chain_not_allowed"; })) risk = "critical";
    else if (loops.length || blockedRules.some(function (r) { return r === "per_call_cap" || r === "per_tool_cap" || r === "daily_cap"; })) risk = "high";
    else if (eventsOut.some(function (e) { return e.status === "WARN"; })) risk = "medium";
    else risk = "low";

    var maxAmount = eventsOut.reduce(function (m, e) { return Math.max(m, e.amount_usd); }, 0);
    var recommendedDaily = total
      ? Math.min(dailyCap || DEFAULT_DAILY_CAP, Math.max(50, Math.ceil(total * 0.75)))
      : (dailyCap || DEFAULT_DAILY_CAP);
    var recommendedPerCall = maxAmount
      ? Math.min(perCallCap || DEFAULT_PER_CALL_CAP, Math.max(1, round2(maxAmount * 0.5)))
      : perCallCap;

    var perToolRecommended = {};
    Object.keys(perToolCaps).forEach(function (tool) { perToolRecommended[tool] = perToolCaps[tool]; });
    eventsOut.forEach(function (e) {
      if (perToolRecommended[e.tool] === undefined) perToolRecommended[e.tool] = recommendedPerCall;
    });
    Object.keys(perToolRecommended).forEach(function (tool) {
      var toolMax = eventsOut.reduce(function (m, e) { return e.tool === tool ? Math.max(m, e.amount_usd) : m; }, 0);
      perToolRecommended[tool] = Math.min(
        perToolRecommended[tool] || recommendedPerCall,
        Math.max(1, round2(toolMax * 0.5))
      );
    });

    var blockedDestinations = Array.from(new Set(
      eventsOut.filter(function (e) {
        return e.to && e.status === "BLOCKED" && e.rules.indexOf("destination_not_allowed") !== -1;
      }).map(function (e) { return e.to; })
    )).sort();

    var changes = [];
    if (Math.abs(recommendedDaily - (dailyCap || DEFAULT_DAILY_CAP)) > 1e-9) {
      changes.push({ rule: "daily_cap_usd", current: dailyCap, recommended: round2(recommendedDaily), reason: "cap below 75% of observed spend" });
    }
    if (recommendedPerCall !== null && Math.abs(recommendedPerCall - (perCallCap || DEFAULT_PER_CALL_CAP)) > 1e-9) {
      changes.push({ rule: "per_call_cap_usd", current: perCallCap, recommended: round2(recommendedPerCall), reason: "cap at 50% of largest observed call" });
    }
    Object.keys(perToolRecommended).sort().forEach(function (tool) {
      var old = perToolCaps[tool];
      if (old === undefined || Math.abs(perToolRecommended[tool] - old) > 1e-9) {
        changes.push({ rule: "per_tool_caps_usd." + tool, current: old === undefined ? null : old, recommended: round2(perToolRecommended[tool]), reason: "per-tool cap" });
      }
    });
    if (blockedDestinations.length) {
      changes.push({ rule: "blocked_destinations", current: [], recommended: blockedDestinations, reason: "destinations observed but not allowlisted" });
    }
    if (loops.length) {
      changes.push({ rule: "loop_guard", current: null, recommended: { window_sec: LOOP_WINDOW_SEC, repeats: 2 }, reason: "repeated tool calls detected" });
    }

    var recommended = {
      daily_cap_usd: round2(recommendedDaily),
      per_call_cap_usd: recommendedPerCall === null ? null : round2(recommendedPerCall),
      per_tool_caps_usd: perToolRecommended,
      allowed_destinations: Array.from(allowedDest).sort(),
      blocked_destinations: blockedDestinations,
      allowed_chains: Array.from(allowedChains).sort(),
      loop_guard: loops.length ? { window_sec: LOOP_WINDOW_SEC, repeats: 2 } : null
    };

    return {
      schema: "spendguard.result/1",
      tool: "spendguard",
      version: "0.1.0",
      input_hash: fnv1a(canon(payload)).slice(0, 16),
      risk_level: risk,
      exposure_usd: exposure,
      exposure_breakdown: {
        blocked_usd: Math.round(eventsOut.reduce(function (s, e) { return s + (e.status === "BLOCKED" ? e.amount_usd : 0); }, 0) * 1e6) / 1e6,
        warned_usd: Math.round(eventsOut.reduce(function (s, e) { return s + (e.status === "WARN" ? e.amount_usd : 0); }, 0) * 1e6) / 1e6,
        loop_projection_usd: Math.round(loopProjection * 1e6) / 1e6
      },
      summary: {
        events: eventsOut.length,
        total_spend_usd: Math.round(total * 1e6) / 1e6,
        blocked: eventsOut.filter(function (e) { return e.status === "BLOCKED"; }).length,
        warned: eventsOut.filter(function (e) { return e.status === "WARN"; }).length,
        loops: loops.length,
        daily_cap_usd: dailyCap
      },
      loops: loops,
      events: eventsOut,
      policy_diff: { current: config, recommended: recommended, changes: changes },
      safe_policy: recommended,
      meta: { loop_engine: "browser-port" }
    };
  }

  return { analyze: analyze, constants: { LOOP_WINDOW_SEC: LOOP_WINDOW_SEC, LOOP_REPEATS: LOOP_REPEATS } };
});
