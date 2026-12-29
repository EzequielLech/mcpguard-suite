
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
    if (name === "connect") {
      var tryEl = document.getElementById("try");
      if (tryEl) setTimeout(function () { tryEl.scrollIntoView({behavior: "smooth", block: "start"}); }, 0);
    }
    if (name === "remediate") {
      var remEl = document.getElementById("view-remediate");
      if (remEl) setTimeout(function () { remEl.scrollIntoView({behavior: "smooth", block: "start"}); }, 0);
    }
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

  function paymentConfig() {
      var p = window.SPENDGUARD_PAYMENT || {};
      return {
        network: p.network || "",
        wallet: p.wallet || "",
        issueUrl: p.issueUrl || "https://github.com/EzequielLech/mcpguard-suite/issues/new",
        solscan: p.solscan || "",
        supports: p.supports || "",
        pro: p.pro || { usd: 49, label: "SpendGuard Pro Self-Host" },
        audit: p.audit || { usd: 150, label: "MCP Audit & Fix 48h" }
      };
    }

  function detailRow(label, value) {
    var row = document.createElement("div");
    row.className = "pay-row";
    var labelEl = document.createElement("span");
    labelEl.className = "pay-label";
    labelEl.textContent = label;
    var valueEl = document.createElement("span");
    valueEl.className = "pay-value";
    valueEl.textContent = value;
    row.appendChild(labelEl);
    row.appendChild(valueEl);
    return row;
  }

  function openCheckout(which) {
    var cfg = paymentConfig();
    var item = which === "pro" ? cfg.pro : cfg.audit;
    var amount = Number((item && item.usd) || (which === "pro" ? 49 : 150));
    var name = (item && item.label) || (which === "pro" ? "SpendGuard Pro Self-Host" : "MCP Audit & Fix 48h");
    var links = window.SPENDGUARD_LINKS || {};
    var hosted = which === "pro" ? links.pro : links.audit;
    var panel = document.getElementById("checkout");
    var body = document.getElementById("checkout-body");
    if (hosted) {
      window.open(hosted, "_blank", "noopener");
      return;
    }

    panel.hidden = false;
    body.textContent = "";

    var intro = document.createElement("p");
    intro.textContent = name + " — $" + amount + " USDT. Complete the payment, then open the confirmation issue with your tx hash.";
    body.appendChild(intro);

    var details = document.getElementById("payment-details");
    details.textContent = "";
    details.appendChild(detailRow("Amount", "$" + amount + " USDT"));
    details.appendChild(detailRow("Product", name));

    if (cfg.wallet) {
      details.appendChild(detailRow("Network", cfg.network || "not configured"));
      var addrRow = document.createElement("div");
      addrRow.className = "pay-row";
      var labelEl = document.createElement("span");
      labelEl.className = "pay-label";
      labelEl.textContent = "USDT address";
      var valueWrap = document.createElement("span");
      var valueEl = document.createElement("span");
      valueEl.className = "pay-value";
      valueEl.textContent = cfg.wallet;
      var copySmall = document.createElement("button");
      copySmall.className = "secondary copy-small";
      copySmall.textContent = "Copy";
      copySmall.addEventListener("click", function () {
        copyText(cfg.wallet).then(function (ok) {
          document.getElementById("checkout-status").textContent = ok ? "Address copied." : "Copy failed.";
        });
      });
      valueWrap.appendChild(valueEl);
      valueWrap.appendChild(copySmall);
      addrRow.appendChild(labelEl);
      addrRow.appendChild(valueWrap);
      details.appendChild(addrRow);

            if (cfg.solscan) {
              var scanLink = document.createElement("p");
              scanLink.className = "solscan";
              var scanAnchor = document.createElement("a");
              scanAnchor.href = cfg.solscan;
              scanAnchor.target = "_blank";
              scanAnchor.rel = "noopener noreferrer";
              scanAnchor.textContent = "Verify the address on Solscan";
              scanLink.appendChild(scanAnchor);
              details.appendChild(scanLink);
            }

            var warn = document.createElement("p");
            warn.className = "warn";
            warn.textContent = "This is a Solana address for SPL USDT. Do not send on Ethereum/TRC20. Verify the network and the full address before sending; wrong network may lose funds.";
            details.appendChild(warn);
    } else {
      details.appendChild(detailRow("Network", "not configured"));
      var note = document.createElement("p");
      note.className = "warn";
      note.textContent = "No wallet is configured yet in config.js. Use the invoice request: we will send the exact address and network. Nothing is paid until you receive it.";
      details.appendChild(note);
    }

    var after = document.createElement("p");
    after.textContent = "After sending: open the confirmation issue, include your tx hash and sender wallet, and we will verify it before issuing the Ed25519 license (Pro) or confirming the 48h audit slot.";
    body.appendChild(after);

        var delivery = document.getElementById("delivery");
        delivery.textContent = "";
        var deliveryTitle = document.createElement("h4");
        deliveryTitle.textContent = "What happens next";
        delivery.appendChild(deliveryTitle);
        var steps = document.createElement("ol");
        [
          "Copy the address and send exactly $" + amount + " USDT on " + (cfg.network || "the configured network") + ".",
          "Open “Open confirmation issue” and include your tx hash and sender wallet.",
          "We verify the transaction on Solana and reply in the issue with the license (Pro) or the audit slot (Audit).",
          "If anything does not arrive or verify, use the refund policy below."
        ].forEach(function (text) {
          var li = document.createElement("li");
          li.textContent = text;
          steps.appendChild(li);
        });
        delivery.appendChild(steps);

        var refund = document.createElement("p");
        refund.className = "refund";
        refund.textContent = "Refund policy: Pro — full refund within 7 days if the archive/license does not arrive or does not verify. Audit — full refund if we do not deliver the agreed report within 48h of scope confirmation. Scope is confirmed in writing before payment.";
        delivery.appendChild(refund);

        if (cfg.supports) {
          var support = document.createElement("p");
          support.className = "support";
          support.textContent = cfg.supports;
          delivery.appendChild(support);
        }

        document.getElementById("copy-address").hidden = !cfg.wallet;
    document.getElementById("copy-address").addEventListener("click", function () {
      if (!cfg.wallet) return;
      copyText(cfg.wallet).then(function (ok) {
        document.getElementById("checkout-status").textContent = ok ? "Address copied." : "Copy failed.";
      });
    });

    document.getElementById("open-issue").addEventListener("click", function () {
      var title = "[Payment] " + name + " ($" + amount + " USDT)";
      var bodyText = [
        "Product: " + name,
        "Amount: $" + amount + " USDT",
        "Network: " + (cfg.network || "not configured"),
        "Wallet: " + (cfg.wallet || "to be provided in the invoice"),
        "Tx hash:",
        "Sender wallet:",
                "Scope / notes (for the audit: repo/URL or config bundle, agent framework, chains, key workflows):",
                "Notes:",
        "",
        "I have sent or am about to send the payment. Please verify the transaction and issue the Ed25519 license (Pro) or confirm the 48h audit slot."
      ].join("\n");
      window.open(cfg.issueUrl + "?title=" + encodeURIComponent(title) + "&body=" + encodeURIComponent(bodyText), "_blank", "noopener");
    });

    document.getElementById("copy-invoice").onclick = function () {
      var text = "Product: " + name + " ($" + amount + " USDT)\nNetwork: " + (cfg.network || "") + "\nBuyer label: \nNotes: \n\nPlease send the invoice/receipt with the exact address and network, and confirm the refund policy and delivery timing.";
      copyText(text).then(function (ok) {
        document.getElementById("checkout-status").textContent = ok ? "Invoice request copied." : "Copy failed; select the text manually.";
      });
    };

    document.getElementById("checkout-status").textContent = "";
  }

  document.addEventListener("DOMContentLoaded", function () {
      var initial = (location.hash || "").match(/^#view-(connect|spend|remediate)$/);
      if (initial && initial[1] !== "connect") showView(initial[1]);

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
          button.addEventListener("click", function () {
            var which = button.getAttribute("data-buy");
            showView("remediate");
            openCheckout(which);
            requestAnimationFrame(function () {
              document.getElementById("checkout").scrollIntoView({behavior: "smooth", block: "start"});
            });
          });
        });

        document.querySelectorAll("[data-demo]").forEach(function (button) {
          button.addEventListener("click", function () {
            loadScenario(button.getAttribute("data-demo"));
          });
        });

    document.getElementById("close-checkout").addEventListener("click", function () {
      document.getElementById("checkout").hidden = true;
    });

    var goRemediate = document.getElementById("go-remediate");
    if (goRemediate) goRemediate.addEventListener("click", function () { showView("remediate"); });
  });
})();
