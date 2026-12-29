# STATUS — actualizado por fase

Fecha: 2026-12-28 (hora Argentina)

## Fase 1 — Auditoría y organización
- [x] Escaneo de `D:\agent web3` (no existía; creada la estructura).
- [x] Localizados los 4 paquetes en `D:\Proyectos` + `profile-readme`.
- [x] Tests ejecutados: 44 + 23 + 70 + 45 = 182 passed.
- [x] Organización: `suite\packages\`, `landing\profile-readme`, mirrors bare en `archive\git-history\`.
- [x] `workspace\ORGANIZE_MANIFEST.md`, `workspace\AUDIT_INITIAL.md`.
- Nota: `paygate-usdt` no existía como repo local (sí como repo público); no se inventó integración.

## Fase 2 — Arquitectura open-core
- [x] Suite unificada `mcpguard` sobre las 4 herramientas (delegación, sin duplicar lógica).
- [x] Core stdlib-only (Python 3.10+), Windows/Linux.
- [x] Pro/Team con licencia offline Ed25519 (`MCPG1.…`), verificación offline.
- [x] Upsell in-CLI: una línea, solo al tocar un límite Pro.
- [x] `mcpguard doctor` + `mcpguard report` (Pro).
- [x] Tests de suite: 24 passed (incluye KAT Ed25519 vs OpenSSL).

## Fase 3 — Landing y cobro $0
- [x] `landing/index.html` + `styles.css` + `app.js` (EN/ES, toggle, pricing, install, FAQ).
- [x] `landing/vercel.json` (sin build, estático, headers de seguridad).
- [x] `billing/paygate.py` (cliente real contra la API documentada) + `billing/issue_license.py`.
- [x] Flujo documentado con Polar.sh (MoR, $0 fijo) como alternativa de tarjeta.
- [x] Generador/validador de licencias (CLI + script de facturación).
- [ ] **Pendiente manual:** enlaces de checkout (`landing/app.js` → `MCPGUARD_LINKS`) y
      `PAYGATE_BASE_URL`/wallet. Sin eso no hay cobro real ni enlace activo.

## Fase 4 — Auditoría
- [x] `workspace/AUDIT_FINAL.md`: 206 tests, guard stdlib-only, revisión de secretos,
      límites conocidos, checklist de publicación.
- [x] Escaneo de secretos: limpio; clave privada no rastreada ni publicada.

## Fase 5 — Publicación
- [x] Repo `EzequielLech/mcpguard-suite` creado (PUBLIC) y pusheado.
- [x] Historias `.git` preservadas en mirrors bare; `.git` anidados reemplazados.
- [x] Temas/descripción del repo ajustados.
- [ ] **Pendiente manual:** publish a PyPI (requiere token API) y activar enlaces de cobro.

## Despliegue Vercel (2026-12-28)

- Producción: **https://landing-three-coral-17.vercel.app** (Vercel Free, CLI 69.10.0, usuario `ezequiellich44-6335`).
- Proyecto Vercel: `landing` (team `ezequeil-lech-proyect-s`), despliegue `landing-65ewrt3wn`.
- Verificado con curl: `/` 200, `/index.html` 200, `/config.js` 200, `/app.js` 200, `/styles.css` 200.
  (`/vercel.json` 404 es esperado: es config, no se sirve.)
- Correcciones aplicadas para desplegar: `vercel.json` con patrones de header válidos
  (se eliminaron `/*.js`/`/*.css` inválidos y se usó `/:path*`) y `cleanUrls: false`
  para que `/index.html` devuelva 200 en vez de 308.
- Repo: homepage y README actualizados con la URL; commit/push sin tocar `billing/keys/`.
- Nota: el despliegue es por CLI (no Git-connected). Para auto-deploy en cada push:
  `vercel git connect` o instalar la integración GitHub de Vercel.

## Verificación rápida
```bash
cd "/d/agent web3/suite"
python -m pytest tests -q                      # 24 passed
cd ../packages/harnesssync && python -m pytest tests -q   # 44 passed
python scripts/stdlib_guard.py                 # core stdlib-only
mcpguard doctor                               # 4/4 ok (en un proyecto con AGENTS.md)
```

## Tráfico orgánico / SEO / PyPI — 2026-12-28 (parte 2)

- **Perfil GitHub** (`EzequielLech/EzequielLech`): README actualizado y pusheado
  (commit `3eacf57`). Incluye enlaces a la suite y a la landing, 206/206 tests,
  oferta de Audit & Fix 48h, y **se eliminaron las menciones a PR #3332/#3345**
  (404, no verificables). También se quitó el % de compresión no verificado en
  esta sesión (queda como demo documentada en el README de quotaguard).
- **Guías SEO** (inglés, `suite/docs/`): 3 guías de intención de búsqueda con
  comandos verificados:
  - `fix-mcp-oauth-errors.md` (`mcpguard oauth scan/fix/doctor`, redaction, .bak)
  - `sync-mcp-config-cursor-claude-code.md` (`sync init/--dry-run/--check/doctor`)
  - `prevent-mcp-context-quota-overflow.md` (`quota init/hook/report/clean`, fail-open, --strict exit 2)
  Enlazadas desde `suite/README.md`.
- **PyPI (build local, sin subir):**
  - `pyproject.toml`: keywords reales, classifiers (3.10–3.13, Windows/Linux, terminals/security),
    licencia PEP 639 (`license = "MIT"` + `license-files`), `setuptools>=77`.
  - `MANIFEST.in`: incluye `docs/` y `directory/` en el sdist.
  - `python -m build` → sdist + wheel OK; `twine check` → **PASSED** ambos.
  - Wheel verificado: 40 archivos, incluye `vendor/pure25519` y `packages/*`;
    instalado en un target y `mcpguard --version` / `doctor` funcionan.
  - **No se subió a PyPI** (sin token). Comando exacto manual:
    ```bash
    cd "/d/agent web3/suite"
    python3 -m pip install --upgrade twine
    python3 -m twine upload dist/*            # username: __token__, password: <tu token PyPI>
    # opcional primero: --repository testpypi
    ```
    Nota: PyPI no permite re-subir la misma versión; si 0.1.0 ya existe, sube
    el número de versión. Nunca commitees el token.
- **Directorios MCP**: verificado `punkpeye/awesome-mcp-sensors` — su
  CONTRIBUTING exige *backlink obligatorio a un listing de Glama* y su alcance es
  **servidores MCP** (no CLIs). Por eso **no se abrió PR**: no hay listing Glama
  y el producto es una CLI, no un servidor. Bloques exactos y reglas por lista en
  `workspace/DIRECTORY_SUBMISSIONS.md` (incluye campos para Glama/Smithery/mcp.so
  y la advertencia de que esos directorios son de servidores).

## MCP server (stdio) — 2026-12-28 (parte 3)

- `suite/mcpguard/mcp_server.py` (nuevo): servidor MCP real, JSON-RPC 2.0 sobre
  stdio, protocol 2024-11-05, **stdlib-only**. 5 tools:
  `mcpguard_doctor` (report.collect), `oauth_scan` (mcp-oauth-doctor scan --json,
  redactado), `sync_check` (harnesssync sync --check, drift/exit code),
  `quota_report` (quotaguard config+ledger+summarize_entries, días 1–30),
  `pro_status` (licencia offline Ed25519 + URL de compra).
- stdout solo JSON-RPC; logs/warnings a stderr. Errores: -32602 tool/args,
  -32601 método, -32700 parse. Notificaciones sin respuesta.
- `mcpguard serve` en cli.py + entry point `mcpguard-mcp = mcpguard.mcp_server:main`
  (pyproject). `__main__` guard para `python -m mcpguard.mcp_server`.
- Tests: `suite/tests/test_mcp_server.py` (11 tests, subprocess real, stdin/stdout
  JSON-RPC): initialize/tools/list, 5 tools, doctor estructurado, quota_report,
  oauth_scan, sync_check, pro_status sin licencia (incluye landing), errores
  -32602/-32601/-32700, notificaciones, stdout puro. **Total suite: 35/35.**
- stdlib_guard: verde. Build: `python -m build` + `twine check` PASSED;
  wheel incluye mcp_server.py y los dos entry points (verificado instalado).
- `suite/directory/{server.json,glama.json,smithery.yaml}` actualizados:
  start command `mcpguard-mcp`, keywords "mcp-server", homePage real.
- `workspace/DIRECTORY_SUBMISSIONS.md`: ahora el producto **sí es un servidor
  MCP**; el PR a awesome-mcp-sensors está en alcance, pero sigue bloqueado por
  el backlink obligatorio a Glama. Comandos exactos incluidos
  (`mcpguard-mcp`, `pip install mcpguard-suite`).
- Commit/push: `3ebad2e`. `billing/keys/` intacto (0 coincidencias en remoto).

## Landing rediseño (producción) — 2026-12-28

- Rediseño completo de `landing/` en dirección técnica minimalista:
  - `#0A0A0B`, bordes `rgba(255,255,255,.08)`, un solo acento `#22C55E` (CTA y PASS).
  - Sin gradientes, sin glassmorphism/backdrop-filter, sin neón, sin emojis; Inter/system-ui
    con tracking -0.03em y JetBrains Mono para comandos/salida.
- Hero: headline al dolor, subheadline, línea de instalación con botón Copy, 2 CTA
  (Pro $19 / Auditoría 48h $150) y terminal real con `[PASS]`, `[DRIFT]`, `[WARN]`.
- Barra de métricas: 217 tests (35 suite + 182 upstream), 0 deps, Ed25519 offline, stdio MCP.
- Tabla Before/After (4 filas), pricing con 2 tarjetas (Pro $19, Audit $150), sección
  de instalación con 4 bloques copy, FAQ 4 preguntas, toggle EN/ES persistente.
- Links de compra desde `config.js`: si están vacíos, el botón abre el canal de GitHub
  y aparece un aviso discreto (`#checkout-state`), sin botones muertos.
- `config.js` y `billing/keys/` no se tocaron (config vacía).
- Deploy: misma producción `https://landing-three-coral-17.vercel.app`.
  Verificado con curl: `/`, `/index.html`, `/styles.css`, `/app.js`, `/config.js` → 200.
  Contenido nuevo confirmado en prod (headline, `#0A0A0B`, mcpguard-mcp).
- Commit/push: `031bccd`.

## Mercado y correcciones de producto — 2026-12-28 (parte 4)

- `workspace/MARKET_REALITY_CHECK.md`: investigación real (competencia sync/OAuth/quota,
  fees Polar, PayGate 0%, flujo click→licencia, veredicto $19 vs $150).
  Hallazgo clave: solo `reports` estaba gateado; los demás features Pro eran claims.
- Implementado: `suite/mcpguard/team.py` (política: transports, https, secretos
  literales, allowed_servers) + `mcpguard team init|check` gateado por Pro
  (`team_policy`, exit 1 si hay violaciones, 2 si falta política/licencia).
  7 tests nuevos → suite 42/42 (224 con 182 upstream).
- Bugs reales encontrados por el E2E: `argparse.ArgumentParser(help=...)` en
  `billing/paygate.py` e `issue_license.py` (rompían toda ejecución) → corregidos.
- `billing/e2e_local_test.py`: 8/8 PASS (stub PayGate → invoice → verify → licencia
  Ed25519 → `license verify` → Pro permite reports/team_policy → free bloqueado).
  No mueve dinero, no toca `billing/keys/` (lee la seed, escribe la licencia en /tmp).
- Landing: instalación que funciona hoy (`pip install "git+https://..."`), claims de
  Pro alineados a lo implementado, Roadmap explícito, bloque "qué pasa después de
  pagar" (métodos, comprobante, reembolso), flujo "solicitar factura" vía
  `.github/ISSUE_TEMPLATE/buyer-invoice.md`, métricas 224.
- Dist reconstruido: `python -m build` + `twine check` PASSED, `team.py` en el wheel.
- Commit/push: `fcf18c3`. Árbol limpio; `billing/keys/` intacto.

## SpendGuard MVP — 2026-12-28 (parte 5)

- `spendguard/`: motor determinístico (`engine.py`) con reutilización real de
  `burncap.detector.LoopDetector` (fallback: regla 3 repeticiones/60s, la más
  estricta gana), fixtures 3 (`loop_infinite`, `risky_cap`,
  `invalid_destination`), CLI (`cli.py`) y dashboard estático (`web/`, 3 vistas:
  Connect/Paste, Spend vs Caps + timeline, Remediate + kill switch + compra USDT $49/$150).
- Puerto navegador (`web/analyzer.js`) validado paridad con el motor Python en los
  3 fixtures (riesgo, exposición, estados y loops idénticos).
- Tests: **14 passed** (engine, paridad node/Python, assets estáticos).
- E2E cobro simulado `e2e_payment_test.py`: **8/8 PASS** (factura $49 → verify → licencia
  Ed25519 → `license verify` → Pro permite reports → free bloqueado; sin dinero real,
  sin tocar `billing/keys/`).
- Deploy Vercel Free (proyecto nuevo): **https://web-seven-kappa-68.vercel.app**
  (200 en /, /index.html, /styles.css, /app.js, /analyzer.js, /config.js y los 3 fixtures).
- Verificación en navegador real: click en `loop_infinite.json` → exposure $10.40, risk high, 1 loop.
- Commit/push: `86a5a73` (STATUS update follow-up). Árbol limpio; `billing/keys/` intacto.

## Cobro USDT (flujo) — 2026-12-28 (parte 6)

- `spendguard/web/config.js`: `window.SPENDGUARD_PAYMENT` con `network`, `wallet`,
  `pro.usd=49`, `audit.usd=150` y `issueUrl`. Red/wallet vacías a propósito: los
  valores llegaron como placeholders (`<TU_RED...>`, `<TU_WALLET...>`), no se inventó
  dirección. Pantalla 3 ahora muestra monto exacto, producto, red, dirección con
  botón Copy, aviso de verificar red/dirección, y "Open confirmation issue" con
  título/cuerpo prefillado (incluye `Tx hash:` y sender wallet) + copy invoice.
- `billing/paygate.py`: defaults por env `SPENDGUARD_NETWORK`/`SPENDGUARD_WALLET`
  (mismos valores que config.js), error claro si faltan; sin claves privadas.
- Deploy Vercel (misma URL): 200 en /, /config.js, /app.js. Navegador: estado vacío
  ("No wallet is configured yet", Copy address oculto) y con dirección de test
  (red Base + dirección ficticia) muestra monto/red/dirección/Copy y aviso.
- Pendiente para cobro real: red exacta + dirección pública USDT. Entonces se
  completa config.js y se hace deploy; para facturas con `paygate.py`, exportar
  las mismas vars `SPENDGUARD_NETWORK`/`SPENDGUARD_WALLET`.

## Cobro USDT activado — Solana SPL — 2026-12-28 (parte 7)

- `spendguard/web/config.js`: `SPENDGUARD_PAYMENT.network = "Solana (SPL)"`,
  `wallet = JBvGmYoophhPosKRcN4V7DyXgwtdoNJE1oEbbWvxBTCu` (dirección pública, 44 chars base58),
  pro $49 / audit $150, issueUrl al issue de confirmación.
- `billing/paygate.py`: defaults `SPENDGUARD_NETWORK=solana` y la misma wallet; verificado
  con stub: sin `--network/--wallet` envía `network=solana` y `merchant_wallet=<dirección>`.
  Sin claves privadas.
- Deploy Vercel (misma URL): 200 en /, /config.js, /app.js. Navegador: Pro $49 y
  Auditoría $150 muestran red "Solana (SPL)", la dirección, botón Copy y aviso de
  verificar red/dirección.
- Flujo: comprador envía USDT SPL → abre issue de confirmación con tx hash → verificación
  on-chain → licencia Ed25519 o slot de auditoría. E2E de cobro sigue simulado (8/8);
  no se realizó pago on-chain real.
- Commit/push: ver git log.

## Siguiente paso manual prioritario
1. Crear checkout en Polar.sh (tarjeta) y/o una factura PayGate USDT; pegar la URL en
   `landing/app.js` → `MCPGUARD_LINKS.pro`.
2. `cd suite && python -m build && twine check dist/*` y subir con token PyPI.
3. Con un pago real: `billing/issue_license.py --features ... --holder ...` y entregar la clave.

## 2026-12-29 — SpendGuard: auditoría de conversión/canales y fixes (parte 8)
- Auditoría escrita: `workspace/SALES_CHANNEL_AUDIT.md` (diagnóstico brutal, 5 segundos,
  fixtures, pago manual, arimética, canales, límites, 4 links para pegar hoy).
- Dashboard: hero + pricing arriba (Free/Pro/Audit), sin auto-análisis al cargar,
  CTA demo, "How it works", what it catches / does not do, refund/delivery en checkout,
  link Solscan, aviso Solana-only, SEO (OG/Twitter/JSON-LD/favicon/robots/sitemap),
  guías `.md` + `.html` en `spendguard/web/docs/`, y 15 tests pasando.
- Checkout Pro/Audit: monto/producto/red/dirección, Solscan, 4 pasos, refund, issue
  prefilled con scope/notes. Pro $49 y Audit $150 verificados en producción.
- Tests: spendguard 15 passed; suite 42 passed; upstream 44+23+70+45=182; total
  224/224 + 15/15. Se corrigieron dos tests de path (`parents[2]`→`parents[1]` en
  `test_mcp_server.py` y `test_team_policy.py`) que rompían los subprocess.
- Deploy Vercel Free: producción `https://web-seven-kappa-68.vercel.app`; 200 en
  `/`, assets, `/docs/*.html`, `/robots.txt`, `/sitemap.xml`, `/favicon.svg`;
  móvil 390 sin overflow; demo live $10.40/high/1; checkout live con Solscan/refund/steps.
- Perfil GitHub `EzequielLech/EzequielLech`: README actualizado (SpendGuard primero,
  Audit $150, 224/224 + 15/15) vía API, commit `bff4692`.
- Topics de `mcpguard-suite`: `ai-agent-security`, `spend-limit`, `loop-guard`,
  `solana`, `usdt`, `mcp-server` (verificado).
- `workspace/DIRECTORY_SUBMISSIONS.md`: ficha exacta de SpendGuard, matriz de
  elegibilidad y 4 links para pegar hoy. Corrección clave: SpendGuard NO es servidor
  MCP; Glama/Smithery/mcp.so server listings son para el suite. mcp.so $69/$99;
  Smithery sin self-publish (shutdown 2026-10-31); awesome-ai-agent-tools mejor fit;
  awesome-ai-agents alta barra.
- En la corrida anterior no se abrieron list/PR; hoy se abrió PR #1 en
  Anil-matcha/awesome-ai-agent-tools (ver abajo).

## 2026-12-29 — corrida: Dockerfile Glama, bundle $49 y PR #1
- Dockerfile/.dockerignore en raíz del repo. Docker/podman/buildah/nerdctl NO
  disponibles, por eso build/run no se pudo ejecutar. Verificado en su lugar:
  `pip install --target` de `suite/` en entorno limpio (consolas
  `mcpguard` y `mcpguard-mcp`), `compileall` OK y MCP initialize/tools/list
  devolviendo 5 tools. Dockerfile: python:3.11-slim, usuario no-root, solo
  `suite/`, ENTRYPOINT `mcpguard-mcp`; CMD omitido a propósito (`mcp_server.main`
  no usa args y habla stdio). `.dockerignore` excluye billing/keys/, .git,
  archive/, workspace/ y __pycache__.
- Bundle $49: tarjeta Pro renombrada a "SpendGuard + mcpguard Pro bundle";
  incluye licencia offline Ed25519 para mcpguard-suite Pro (`reports` +
  `team_policy` CI gate) y SpendGuard Self-Host Bundle (`engine.py` + dashboard
  + 3 fixtures + 3 templates de safe policy generados por el engine). Se crearon
  `spendguard/pro/README.md` y `spendguard/pro/templates/*.json`.
- Commit `eac8fb0` (amended de 707946b) y push a main. Tests: 15/15.
- Deploy Vercel Free: `https://web-seven-kappa-68.vercel.app` 200 en `/`, docs,
  robots/sitemap; live verificado con la nueva tarjeta; wallet/network/issue
  prefill intactos (JBvGmYoophhPosKRcN4V7DyXgwtdoNJE1oEbbWvxBTCu, Solana SPL,
  "Scope / notes").
- PR #1 abierto en Anil-matcha/awesome-ai-agent-tools:
  https://github.com/Anil-matcha/awesome-ai-agent-tools/pull/1
  (fork EzequielLech/awesome-ai-agent-tools, branch add-spendguard, 1 archivo,
  +12/-2, validator 0 errors/0 warnings, disclosure de self-submission presente).
  Estado: OPEN, pendiente de revisión/merge por el maintainer del repo.
- No hecho: build/run de Docker (no hay runtime), pago on-chain real, merge del PR.