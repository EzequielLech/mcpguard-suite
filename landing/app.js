// Buy links: replace these with your real checkout URLs (Polar.sh or PayGate USDT).
// Empty string = button is disabled with an explicit "not configured" state.
window.MCPGUARD_LINKS = {
  pro: "",
  audit: "",
};

window.MCPGUARD_I18N = {
  en: {
    "nav.tools": "Tools", "nav.pricing": "Pricing", "nav.install": "Install", "nav.cta": "Get Pro",
    "hero.kicker": "Open-core MCP toolkit · Python 3.10+ · stdlib only",
    "hero.title": "Stop fixing broken MCP configs and leaking OAuth tokens across Cursor, Claude Code & Codex.",
    "hero.lead": "mcpguard-suite is one command that compiles your instructions and MCP servers to every editor, scans configs for token leaks and unsafe OAuth wiring, guards your context budget, and manages agent profiles — with actionable errors that say exactly what to fix.",
    "hero.cta": "Install it", "hero.secondary": "See pricing",
    "hero.note": "Real output from this repository's CI, not a mockup.",
    "tools.title": "One CLI, four tools, no duplication",
    "tools.lead": "Each sub-command delegates to the tool that already works. The suite adds a single surface, entitlement checks and aggregation.",
    "tools.sync": "Compile one AGENTS.md + MCP source into Claude Code, Codex, Cursor and OpenCode configs. `--check` is a CI gate that exits 1 on drift.",
    "tools.oauth": "Scan MCP configs for secrets and unsafe OAuth wiring, then apply safe fixes with .bak backups. Output is redacted by design.",
    "tools.quota": "Compress tool output before it hits context, log it, and inspect token estimates from a local ledger.",
    "tools.profiles": "Create, switch and pin agent profiles, with duplicate-MCP and path checks.",
    "pricing.title": "Free core, paid Pro/Team",
    "pricing.lead": "The free tools stay free and open source. Pro is a one-time license, verified offline with Ed25519 — no account, no server.",
    "pricing.free": "Install free", "pricing.pro": "Buy Pro", "pricing.audit": "Request audit",
    "pricing.pronote": "Also $29 for team/enterprise bundles. License file: MCPG1.…, valid offline.",
    "pricing.tax": "Prices in USD; checkout supports USDT (non-custodial) and, via Polar.sh (Merchant of Record), card payments in USD.",
    "install.title": "Install in one minute",
    "install.py": "From PyPI (when published)",
    "install.src": "From a checkout (stdlib only)",
    "install.first": "First run",
    "install.win": "Windows: use PowerShell or WSL. No Node, no Docker, no account required.",
    "buy.title": "Buy and activate without a server",
    "buy.s1": "Buy Pro ($19 USD/USDT) or the Audit/Fix Express ($150) via the checkout link.",
    "buy.s2": "Receive your MCPG1.… license key (email or direct link).",
    "buy.s3": "Activate offline: `mcpguard license info`, or set MCPG_LICENSE.",
    "buy.s4": "Use Pro features. Renewal is only needed if you bought an expiring license.",
    "buy.buy": "Buy Pro — $19 USDT/USD", "buy.audit": "Audit/Fix Express — $150",
    "buy.polar": "Card payments: Polar.sh (Merchant of Record, $0 fixed platform fee). Crypto: non-custodial USDT invoice to the merchant wallet.",
    "faq.title": "FAQ",
    "faq.q1": "Does it send my configs anywhere?",
    "faq.a1": "No. The free core is stdlib-only and local. Pro license verification is offline: the public key is compiled in.",
    "faq.q2": "Is this really Ed25519?",
    "faq.a2": "Yes. Licenses are signed and verified with Ed25519 (RFC 8032) using a vendored, audited pure-Python implementation; test vectors match OpenSSL output.",
    "faq.q3": "What happens to my license if I lose my machine?",
    "faq.a3": "The license is a file, not a lock. Keep it (or the email it arrived in) and re-activate on any machine.",
    "faq.q4": "Does it work with OpenCode and Cursor?",
    "faq.a4": "Yes: sync writes to Claude Code, Codex, Cursor and OpenCode targets; the OAuth tool scans the MCP configs those clients use.",
  },
  es: {
    "nav.tools": "Herramientas", "nav.pricing": "Precios", "nav.install": "Instalación", "nav.cta": "Pro",
    "hero.kicker": "Herramienta open-core MCP · Python 3.10+ · solo stdlib",
    "hero.title": "Deja de arreglar configs MCP rotas y filtrar tokens OAuth entre Cursor, Claude Code y Codex.",
    "hero.lead": "mcpguard-suite es un solo comando que compila tus instrucciones y servidores MCP a cada editor, escanea configs por filtraciones y OAuth inseguro, cuida tu presupuesto de contexto y gestiona perfiles de agente — con errores accionables que dicen exactamente qué arreglar.",
    "hero.cta": "Instalar", "hero.secondary": "Ver precios",
    "hero.note": "Salida real de la CI de este repositorio, no un mockup.",
    "tools.title": "Un CLI, cuatro herramientas, sin duplicación",
    "tools.lead": "Cada sub-comando delega en la herramienta que ya funciona. La suite añade una superficie única, controles de licencia y agregación.",
    "tools.sync": "Compila un AGENTS.md + fuente MCP en configs de Claude Code, Codex, Cursor y OpenCode. `--check` es una puerta de CI que falla (exit 1) si hay drift.",
    "tools.oauth": "Escanea configs MCP por secretos y OAuth inseguro y aplica arreglos seguros con backups .bak. La salida se redacta por diseño.",
    "tools.quota": "Comprime la salida de herramientas antes de que entre en contexto, la registra y revisa estimaciones de tokens desde un ledger local.",
    "tools.profiles": "Crea, cambia y fija perfiles de agente, con cheques de MCP duplicados y rutas.",
    "pricing.title": "Core gratis, Pro/Team de pago",
    "pricing.lead": "Las herramientas gratuitas siguen siendo gratis y open source. Pro es una licencia de pago único verificada offline con Ed25519 — sin cuenta, sin servidor.",
    "pricing.free": "Instalar gratis", "pricing.pro": "Comprar Pro", "pricing.audit": "Solicitar auditoría",
    "pricing.pronote": "También $29 para equipos/empresas. Licencia: MCPG1.…, válida offline.",
    "pricing.tax": "Precios en USD; el checkout soporta USDT (no custodial) y, vía Polar.sh (Merchant of Record), tarjeta en USD.",
    "install.title": "Instala en un minuto",
    "install.py": "Desde PyPI (cuando se publique)",
    "install.src": "Desde un checkout (solo stdlib)",
    "install.first": "Primer uso",
    "install.win": "Windows: usa PowerShell o WSL. Sin Node, sin Docker, sin cuenta.",
    "buy.title": "Compra y activa sin servidor",
    "buy.s1": "Compra Pro ($19 USD/USDT) o Audit/Fix Express ($150) con el enlace de checkout.",
    "buy.s2": "Recibe tu licencia MCPG1.… (correo o enlace directo).",
    "buy.s3": "Activa offline: `mcpguard license info`, o define MCPG_LICENSE.",
    "buy.s4": "Usa funciones Pro. La renovación solo aplica si compraste una licencia con caducidad.",
    "buy.buy": "Comprar Pro — $19 USDT/USD", "buy.audit": "Audit/Fix Express — $150",
    "buy.polar": "Tarjeta: Polar.sh (Merchant of Record, comisión fija $0). Cripto: factura USDT no custodial a la wallet del comercio.",
    "faq.title": "Preguntas frecuentes",
    "faq.q1": "¿Envían mis configs a algún lado?",
    "faq.a1": "No. El core gratuito es solo stdlib y local. La verificación de licencia Pro es offline: la clave pública va compilada.",
    "faq.q2": "¿Esto es realmente Ed25519?",
    "faq.a2": "Sí. Las licencias se firman y verifican con Ed25519 (RFC 8032) usando una implementación pura Python vendorizada y auditada; los vectores de prueba coinciden con OpenSSL.",
    "faq.q3": "¿Qué pasa si pierdo mi máquina?",
    "faq.a3": "La licencia es un archivo, no un candado. Consérvala (o el correo donde llegó) y reactívala en cualquier máquina.",
    "faq.q4": "¿Funciona con OpenCode y Cursor?",
    "faq.a4": "Sí: sync escribe en destinos de Claude Code, Codex, Cursor y OpenCode; la herramienta OAuth escanea las configs MCP que usan esos clientes.",
  },
};

(function () {
  var links = window.MCPGUARD_LINKS || {};
  document.querySelectorAll("[data-email-to]").forEach(function (a) {
    var url = a.getAttribute("data-pro") === "audit" ? links.audit : links.pro;
    if (url) {
      a.href = url;
    } else {
      a.href = "#";
      a.setAttribute("aria-disabled", "true");
      a.style.opacity = "0.55";
      a.textContent = (a.textContent || "") + " (checkout pending)";
    }
  });

  var lang = "en";
  try { lang = localStorage.getItem("mcpguard-lang") || "en"; } catch (e) {}
  function apply(l) {
    lang = l;
    document.documentElement.lang = l;
    var dict = window.MCPGUARD_I18N[l] || window.MCPGUARD_I18N.en;
    document.querySelectorAll("[data-i18n]").forEach(function (el) {
      var key = el.getAttribute("data-i18n");
      if (dict[key]) el.textContent = dict[key];
    });
    var btn = document.getElementById("lang-toggle");
    if (btn) btn.textContent = l === "en" ? "ES" : "EN";
    try { localStorage.setItem("mcpguard-lang", l); } catch (e) {}
  }
  apply(lang);
  document.getElementById("lang-toggle").addEventListener("click", function () {
    apply(lang === "en" ? "es" : "en");
  });
})();