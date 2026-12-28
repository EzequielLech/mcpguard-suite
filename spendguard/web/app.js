
(function () {
  "use strict";

  var state = { result: null, source: "" };

  var views = ["connect", "spend", "remediate"];

  function showView(name) {
    if (views.indexOf(name) === -1) name = "connect";
    views.forEach(function (v) {
      var el = document.getElementById("view-" + v);
      if (el) el.hidden = v !== name;
    });
    document.querySelectorAll("[data-view]").forEach(function (a) {
      if (a.getAttribute("data-view") === name) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    if (name === "remediate" && state.result) renderRemediate();
  }

  function setStatus(message, isError) {
    var el = document.getElementById("status");
    if (!el) return;
    el.textContent = message || "";
    el.classList.toggle("error", Boolean(isError));
  }

  function setCopyStatus(message) {
    var el = document.getElementById("copy-status");
    if (el) el.textContent = message || "";
  }

  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).then(function () { return true; }, function () { return fallbackCopy(text); });
    }
    return Promise.resolve(fallbackCopy(text));
  }

  function fallbackCopy(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(area);
    return ok;
  }

  function badge(status) {
    var span = document.createElement("span");
    span.className = "badge " + status;
    span.textContent = status;
    return span;
  }

  function analyzePayload(payload, source) {
    var result;
    try {
      result = window.SpendGuardAnalyzer.analyze(payload);
    } catch (err) {
      setStatus("Could not analyze: " + err.message, true);
      return;
    }
    state.result = result;
    state.source = source || "";
    render(result);
    setStatus("Risk: " + result.risk_level + " · exposure $" + result.exposure_usd.toFixed(2));
    showView("spend");
  }

  function render(result) {
    document.getElementById("kpi-exposure").textContent = "$" + result.exposure_usd.toFixed(2);
    var riskEl = document.getElementById("kpi-risk");
    riskEl.textContent = result.risk_level;
    riskEl.className = result.risk_level === "critical" || result.risk_level === "high" ? "alert" : (result.risk_level === "medium" ? "warn" : "safe");
    document.getElementById("kpi-loops").textContent = String(result.summary.loops);
    var policyEl = document.getElementById("kpi-policy");
    policyEl.textContent = result.policy_diff.changes.length ? "changes recommended" : "ok";
    policyEl.className = result.policy_diff.changes.length ? "warn" : "safe";

    renderChart(result);
    renderTimeline(result);
    document.getElementById("safe-policy").textContent = JSON.stringify(result.safe_policy, null, 2);
  }

  function renderChart(result) {
    var host = document.getElementById("chart");
    host.textContent = "";
    var byTool = {};
    result.events.forEach(function (e) {
      byTool[e.tool] = (byTool[e.tool] || 0) + e.amount_usd;
    });
    var tools = Object.keys(byTool).sort();
    if (!tools.length) {
      host.textContent = "No spend events.";
      return;
    }
    tools.forEach(function (tool) {
      var spend = byTool[tool];
      var cap = result.safe_policy.per_tool_caps_usd[tool] || result.safe_policy.per_call_cap_usd || result.summary.daily_cap_usd || spend;
      var pct = Math.min(100, (spend / Math.max(cap, 0.01)) * 100);
      var row = document.createElement("div");
      row.className = "bar-row";

      var name = document.createElement("span");
      name.textContent = tool;

      var track = document.createElement("div");
      track.className = "bar-track";
      var fill = document.createElement("div");
      fill.className = "bar-fill" + (pct >= 100 ? " alert" : (pct >= 90 ? " warn" : ""));
      fill.style.width = pct + "%";
      track.appendChild(fill);

      var val = document.createElement("span");
      val.className = "bar-val";
      val.textContent = "$" + spend.toFixed(2) + " / $" + Number(cap).toFixed(2);

      row.appendChild(name);
      row.appendChild(track);
      row.appendChild(val);
      host.appendChild(row);
    });
  }

  function renderTimeline(result) {
    var host = document.getElementById("timeline");
    host.textContent = "";
    if (!result.events.length) {
      host.textContent = "No events.";
      return;
    }
    result.events.forEach(function (e) {
      var row = document.createElement("div");
      row.className = "event";

      var idx = document.createElement("span");
      idx.className = "idx";
      idx.textContent = String(e.index + 1);

      var body = document.createElement("div");
      var meta = document.createElement("div");
      meta.textContent = e.tool + " · " + e.chain + (e.to ? " · " + e.to.slice(0, 10) : "") + " · $" + e.amount_usd.toFixed(2);
      var rules = document.createElement("div");
      rules.className = "rules";
      rules.textContent = (e.rules.join(", ") || "ok") + " · " + e.hash;
      body.appendChild(meta);
      body.appendChild(rules);

      row.appendChild(idx);
      row.appendChild(body);
      row.appendChild(badge(e.status));
      host.appendChild(row);
    });
  }

  function renderRemediate() {
    var result = state.result;
    if (!result) return;
    var diff = document.getElementById("diff");
    diff.textContent = "";
    if (!result.policy_diff.changes.length) {
      diff.textContent = "No policy changes recommended.";
      return;
    }
    result.policy_diff.changes.forEach(function (c) {
      var row = document.createElement("div");
      row.className = "change";
      var rule = document.createElement("span");
      rule.className = "rule";
      rule.textContent = c.rule;
      var now = document.createElement("span");
      now.className = "now";
      now.textContent = JSON.stringify(c.current);
      var next = document.createElement("span");
      next.className = "next";
      next.textContent = JSON.stringify(c.recommended);
      row.appendChild(rule);
      row.appendChild(now);
      row.appendChild(next);
      diff.appendChild(row);
    });
  }

  function loadScenario(name) {
    fetch("fixtures/" + encodeURIComponent(name))
      .then(function (response) {
        if (!response.ok) throw new Error("HTTP " + response.status);
        return response.json();
      })
      .then(function (payload) {
        document.getElementById("input").value = JSON.stringify(payload, null, 2);
        analyzePayload(payload, name);
      })
      .catch(function (err) {
        setStatus("Could not load the scenario: " + err.message + " (serve this folder over HTTP)", true);
      });
  }

  function openCheckout(which) {
    var links = window.SPENDGUARD_LINKS || {};
    var url = which === "pro" ? links.pro : links.audit;
    var panel = document.getElementById("checkout");
    var body = document.getElementById("checkout-body");
    if (url) {
      window.open(url, "_blank", "noopener");
      return;
    }
    var amount = which === "pro" ? 49 : 150;
    var name = which === "pro" ? "SpendGuard Pro Self-Host" : "MCP Audit & Fix 48h";
    var wallet = window.SPENDGUARD_WALLET || "";
    body.innerHTML = "";
    var p = document.createElement("p");
    p.textContent = "No checkout URL is configured yet, so no payment is taken here. " + name + " is $" + amount + " USDT/USD. ";
    if (wallet) p.textContent += "Send USDT to " + wallet + " (" + (window.SPENDGUARD_NETWORK_HINT || "") + "). ";
    else p.textContent += "Configure window.SPENDGUARD_WALLET in config.js for a live address, or request an invoice below.";
    body.appendChild(p);

    var note = document.createElement("p");
    note.textContent = "Invoice request: state the product, amount, network, holder label and that you accept the 48h scope for the audit. You will receive the invoice (or a hosted checkout link) and, after payment verification, an Ed25519 license or the audit slot.";
    body.appendChild(note);

    var copy = document.getElementById("copy-invoice");
    copy.onclick = function () {
      var text = "Product: " + name + " ($" + amount + ")\nNetwork: \nHolder label: \nNotes: \n\nI accept the 48h scope (audit) or the one-time Pro license (self-host). Please send the invoice/checkout link.";
      copyText(text).then(function (ok) {
        setCopyStatus(ok ? "Invoice request copied." : "Copy failed; select the text manually.");
      });
    };
    panel.hidden = false;
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-view]").forEach(function (link) {
      link.addEventListener("click", function (event) {
        event.preventDefault();
        showView(link.getAttribute("data-view"));
      });
    });

    document.querySelectorAll(".scenario").forEach(function (button) {
      button.addEventListener("click", function () { loadScenario(button.getAttribute("data-scenario")); });
    });

    document.getElementById("analyze").addEventListener("click", function () {
      var raw = document.getElementById("input").value;
      try {
        analyzePayload(JSON.parse(raw), "pasted");
      } catch (err) {
        setStatus("Invalid JSON: " + err.message, true);
      }
    });

    document.getElementById("copy-policy").addEventListener("click", function () {
      if (!state.result) return setCopyStatus("Analyze an input first.");
      copyText(JSON.stringify(state.result.safe_policy, null, 2)).then(function (ok) {
        setCopyStatus(ok ? "Safe policy copied." : "Copy failed.");
      });
    });

    document.getElementById("copy-cli").addEventListener("click", function () {
      if (!state.result) return setCopyStatus("Analyze an input first.");
      var cmd = "python cli.py analyze " + (state.source || "input.json") + " --format markdown";
      copyText(cmd).then(function (ok) {
        setCopyStatus(ok ? "CLI command copied." : "Copy failed.");
      });
    });

    document.querySelectorAll("[data-buy]").forEach(function (button) {
      button.addEventListener("click", function () { openCheckout(button.getAttribute("data-buy")); });
    });

    document.getElementById("close-checkout").addEventListener("click", function () {
      document.getElementById("checkout").hidden = true;
    });

    var first = document.querySelector(".scenario");
    if (first) loadScenario(first.getAttribute("data-scenario"));
  });
})();
