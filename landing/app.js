// Buy links come from config.js (window.MCPGUARD_LINKS.pro / .audit).
// Empty string = button opens the GitHub channel and a discreet notice appears.
window.MCPGUARD_LINKS = {
  pro: "",
  audit: "",
};

window.MCPGUARD_I18N = {
  en: {
    "nav.before": "Before / After",
    "nav.pricing": "Pricing",
    "nav.install": "Install",
    "nav.cta": "Get Pro — $19",
    "copy": "Copy",
    "hero.kicker": "Open-core MCP toolkit · Python 3.10+ · stdlib only · ships an MCP server",
    "hero.title": "Stop losing hours to broken MCP configs and leaked OAuth tokens.",
    "hero.subhead": "Single stdlib-only CLI & MCP server for Cursor, Claude Code, Codex & OpenCode. Windows & Linux.",
    "hero.install-note": "Runs today from GitHub (PyPI package still pending). Python 3.10+ and git required. No Node, no Docker, no account.",
    "hero.primary": "Get Pro — $19",
    "hero.secondary": "48h Audit — $150",
    "hero.note": "Output shape from this repo's CLI; secrets are never printed.",
    "metrics.tests": "tests passing (42 suite + 182 upstream)",
    "metrics.deps": "external dependencies in the core",
    "metrics.license": "offline licenses, no phone-home",
    "metrics.mcp": "MCP server included (JSON-RPC 2.0)",
    "before.title": "The daily friction, and the one-command fix",
    "before.lead": "Same source of truth, same command, four editors. No manual copying, no secrets in logs, no guessing why the quota ballooned.",
    "before.h1": "Without mcpguard",
    "before.h2": "With mcpguard",
    "before.r1a": "Add an MCP server in Cursor; it is missing in Claude Code and Codex. You hand-edit two more files.",
    "before.r1b": "mcpguard sync compiles one source into all four targets. --check fails CI on drift.",
    "before.r2a": "A token appears in a log, a screenshot or a GitHub issue.",
    "before.r2b": "mcpguard oauth scan redacts by design; safe fixes write a .bak first.",
    "before.r3a": "A tool returns megabytes, context fills, the session slows or the API denies the call.",
    "before.r3b": "mcpguard quota hook compresses before context and keeps a local ledger with a daily budget.",
    "before.r4a": "You cannot tell whether the whole setup is healthy.",
    "before.r4b": "mcpguard doctor aggregates all four tools and exits non-zero on failure.",
    "pricing.title": "Simple pricing, one-time",
    "pricing.lead": "Free core stays open source. Pro is a one-time license verified offline — no account, no subscription, no server.",
    "pricing.tag": "Most common",
    "pricing.per": "USD/USDT, one-time",
    "pricing.pro": "Get Pro — $19",
    "pricing.audit": "Book the audit — $150",
    "pricing.pronote": "One-time payment, no subscription. License file MCPG1.…, verified offline.",
    "pricing.roadmap": "Roadmap (not included in $19): multi-environment sync, encrypted profile export/import, advanced quota rules.",
    "pricing.auditnote": "Best for broken setups, token incidents, or a repo you are about to ship.",
    "pricing.note": "Free core: MIT, no card. Checkout supports USDT (non-custodial) and, via Polar.sh (Merchant of Record), card payments in USD.",
    "pricing.checkout-pending": "Checkout URL not configured yet: the button opens the GitHub channel instead. Set it in landing/config.js.",
    "install.title": "Install and run in one minute",
    "install.py": "From PyPI (when published)",
    "install.src": "From a checkout (stdlib only)",
    "install.first": "First run",
    "install.win": "Windows: PowerShell or WSL. The MCP server runs as mcpguard-mcp over stdio.",
    "buy.title": "Buy and activate without a server",
    "buy.s1": "Buy Pro ($19) or the Audit/Fix Express ($150) using the button above.",
    "buy.s2": "Receive your MCPG1.… license key (email or direct link).",
    "buy.s3": "Activate offline: mcpguard license info, or set MCPG_LICENSE.",
    "buy.s4": "Use Pro features. Renewal only applies if your license expires.",
    "buy.buy": "Get Pro — $19 USDT/USD",
    "buy.audit": "Audit/Fix Express — $150",
    "buy.polar": "Card payments: Polar.sh (Merchant of Record). Crypto: non-custodial USDT invoice.",
    "buy.what": "What happens after you pay",
    "buy.methods": "Methods: card in USD via Polar.sh; USDT (no-custodial) on a low-cost network. Receipt: Polar receipt by email; USDT invoice confirmation by reply. Refund: Pro licenses are non-refundable after delivery; if the delivered audit does not cover the agreed scope, we redo it once within 7 days.",
    "buy.invoice": "Request an invoice / direct USDT checkout — opens a prefilled GitHub issue (no secrets in the issue).",
    "faq.title": "Short answers",
    "faq.q1": "Does it send my tokens or configs to the cloud?",
    "faq.a1": "No. The free core is stdlib-only and local. Pro license verification is offline: the public key is compiled in, and there is no telemetry.",
    "faq.q2": "Does it work on Windows and WSL?",
    "faq.a2": "Yes. Windows PowerShell and Linux/WSL are supported; the CLI and the stdio MCP server need only Python 3.10+.",
    "faq.q3": "Is this a subscription?",
    "faq.a3": "No. Pro is a one-time license, verified offline with Ed25519. Renewal applies only if you intentionally bought an expiring license.",
    "faq.q4": "How do I pay with USDT or a card?",
    "faq.a4": "USDT is a non-custodial invoice you pay to the merchant wallet. Card payments go through Polar.sh as Merchant of Record. Both are one-time links from the checkout config.",
  },
  es: {
    "nav.before": "Antes / Después",
    "nav.pricing": "Precios",
    "nav.install": "Instalación",
    "nav.cta": "Pro — $19",
    "copy": "Copiar",
    "hero.kicker": "Kit MCP open-core · Python 3.10+ · solo stdlib · incluye servidor MCP",
    "hero.title": "Deja de perder horas con configs MCP rotas y tokens OAuth filtrados.",
    "hero.subhead": "CLI y servidor MCP 100% stdlib para Cursor, Claude Code, Codex y OpenCode. Windows y Linux.",
    "hero.install-note": "Funciona hoy desde GitHub (el paquete de PyPI aún no existe). Requiere Python 3.10+ y git. Sin Node, sin Docker, sin cuenta.",
    "hero.primary": "Pro — $19",
    "hero.secondary": "Auditoría 48h — $150",
    "hero.note": "Forma de salida de la CLI de este repo; los secretos nunca se imprimen.",
    "metrics.tests": "tests verdes (42 suite + 182 upstream)",
    "metrics.deps": "dependencias externas en el core",
    "metrics.license": "licencias offline, sin telefonía",
    "metrics.mcp": "servidor MCP incluido (JSON-RPC 2.0)",
    "before.title": "La fricción diaria y la solución en un comando",
    "before.lead": "Una sola fuente de verdad, el mismo comando, cuatro editores. Sin copiar a mano, sin secretos en logs y sin adivinar por qué creció la cuota.",
    "before.h1": "Sin mcpguard",
    "before.h2": "Con mcpguard",
    "before.r1a": "Añades un servidor MCP en Cursor; falta en Claude Code y Codex. Editas a mano otros dos archivos.",
    "before.r1b": "mcpguard sync compila una fuente en los cuatro destinos. --check falla la CI si hay drift.",
    "before.r2a": "Un token aparece en un log, una captura o un issue de GitHub.",
    "before.r2b": "mcpguard oauth scan redacta por diseño; los arreglos seguros escriben un .bak primero.",
    "before.r3a": "Una herramienta devuelve megabytes, el contexto se llena y la sesión se ralentiza o la API deniega la llamada.",
    "before.r3b": "mcpguard quota hook comprime antes del contexto y mantiene un ledger local con presupuesto diario.",
    "before.r4a": "No puedes saber si toda la configuración está sana.",
    "before.r4b": "mcpguard doctor agrega las cuatro herramientas y sale con código distinto de cero si algo falla.",
    "pricing.title": "Precios simples, pago único",
    "pricing.lead": "El core gratis sigue siendo open source. Pro es una licencia de pago único verificada offline — sin cuenta, sin suscripción, sin servidor.",
    "pricing.tag": "Lo más común",
    "pricing.per": "USD/USDT, pago único",
    "pricing.pro": "Pro — $19",
    "pricing.audit": "Reserva la auditoría — $150",
    "pricing.pronote": "Pago único, sin suscripción. Licencia MCPG1.…, verificada offline.",
    "pricing.roadmap": "Hoja de ruta (no incluido en $19): sincronización multi-entorno, exportación/importación cifrada de perfiles, reglas avanzadas de cuota.",
    "pricing.auditnote": "Ideal para configuraciones rotas, incidentes de tokens o un repo que vas a publicar.",
    "pricing.note": "Core gratis: MIT, sin tarjeta. El checkout soporta USDT (no custodial) y, vía Polar.sh (Merchant of Record), tarjeta en USD.",
    "pricing.checkout-pending": "Aún no hay URL de checkout: el botón abre el canal de GitHub. Configúrala en landing/config.js.",
    "install.title": "Instala y ejecuta en un minuto",
    "install.py": "Desde PyPI (cuando se publique)",
    "install.src": "Desde un checkout (solo stdlib)",
    "install.first": "Primer uso",
    "install.win": "Windows: PowerShell o WSL. El servidor MCP se ejecuta como mcpguard-mcp sobre stdio.",
    "buy.title": "Compra y activa sin servidor",
    "buy.s1": "Compra Pro ($19) o Audit/Fix Express ($150) con el botón de arriba.",
    "buy.s2": "Recibe tu licencia MCPG1.… (correo o enlace directo).",
    "buy.s3": "Activa offline: mcpguard license info, o define MCPG_LICENSE.",
    "buy.s4": "Usa funciones Pro. La renovación solo aplica si tu licencia caduca.",
    "buy.buy": "Pro — $19 USDT/USD",
    "buy.audit": "Audit/Fix Express — $150",
    "buy.polar": "Tarjeta: Polar.sh (Merchant of Record). Cripto: factura USDT no custodial.",
    "buy.what": "Qué pasa después de pagar",
    "buy.methods": "Métodos: tarjeta en USD vía Polar.sh; USDT (no custodial) en una red de bajo costo. Comprobante: recibo de Polar por correo; confirmación de factura USDT por respuesta. Reembolso: las licencias Pro no son reembolsables tras la entrega; si la auditoría no cubre el alcance acordado, se repite una vez en 7 días.",
    "buy.invoice": "Solicitar factura / checkout USDT directo — abre un issue de GitHub con datos prellenados (sin secretos).",
    "faq.title": "Respuestas cortas",
    "faq.q1": "¿Envían mis tokens o configs a la nube?",
    "faq.a1": "No. El core gratuito es solo stdlib y local. La verificación de Pro es offline: la clave pública va compilada y no hay telemetría.",
    "faq.q2": "¿Funciona en Windows y WSL?",
    "faq.a2": "Sí. Se soporta PowerShell en Windows y Linux/WSL; la CLI y el servidor MCP sobre stdio solo necesitan Python 3.10+.",
    "faq.q3": "¿Es una suscripción?",
    "faq.a3": "No. Pro es una licencia de pago único verificada offline con Ed25519. La renovación solo aplica si compraste una licencia con caducidad.",
    "faq.q4": "¿Cómo pago con USDT o tarjeta?",
    "faq.a4": "USDT es una factura no custodial que pagas a la wallet del comercio. La tarjeta pasa por Polar.sh como Merchant of Record. Ambos son enlaces de pago único desde la config de checkout.",
  },
};

(function () {
  var links = window.MCPGUARD_LINKS || {};
  var FALLBACK = "https://github.com/EzequielLech/mcpguard-suite/issues";
  var anyMissing = false;

  document.querySelectorAll("[data-buy]").forEach(function (a) {
    var url = a.getAttribute("data-buy") === "audit" ? links.audit : links.pro;
    if (url) {
      a.href = url;
    } else {
      anyMissing = true;
      a.href = FALLBACK;
      a.setAttribute("data-fallback", "true");
    }
  });

  var state = document.getElementById("checkout-state");
  if (state && anyMissing) state.hidden = false;

  function fallback(text, done) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); } catch (e) {}
    document.body.removeChild(ta);
    done();
  }

  document.querySelectorAll("[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var text = btn.getAttribute("data-copy") || "";
      var original = btn.textContent;
      var done = function () {
        btn.textContent = lang === "es" ? "Copiado" : "Copied";
        btn.classList.add("copied");
        setTimeout(function () {
          btn.textContent = original;
          btn.classList.remove("copied");
        }, 1600);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done).catch(function () { fallback(text, done); });
      } else {
        fallback(text, done);
      }
    });
  });

  var lang = "en";
  try { lang = localStorage.getItem("mcpguard-lang") || "en"; } catch (e) {}

  function apply(l) {
    lang = l;
    document.documentElement.lang = l;
    var dict = (window.MCPGUARD_I18N && window.MCPGUARD_I18N[l]) || window.MCPGUARD_I18N.en;
    document.querySelectorAll("[data-i18n]").forEach(function (el) {
      var key = el.getAttribute("data-i18n");
      if (dict[key]) el.innerHTML = dict[key];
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
