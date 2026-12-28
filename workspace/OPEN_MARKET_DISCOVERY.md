# OPEN_MARKET_DISCOVERY — qué vender en AI agents / Web3 con USDT

Fecha: 2026-12-28. Presupuesto: $0. Sin LinkedIn/X/Reddit/Discord/Telegram/Bluesky,
sin cold email, sin issues promocionales. Sin tocar `billing/keys/`.

## Metodología y reglas

- Todo dato viene de una página/repo consultado hoy (2026-12-28) o de un comando
  ejecutado. Si no pude verificar: `[NO VERIFICADO]`.
- No asumir que "los devs pagan": separar quién paga, cuánto y por qué.
- paygate-usdt: 0% de comisión de plataforma, non-custodial, 7 cadenas, factura
  hosteada + webhooks firmados HMAC-SHA256, MCP server, x402 v2, suscripciones
  (ver repo/README del proyecto). Fees de red y off-ramp son del merchant.
- Competencia = lo que existe gratis o de pago hoy. "Poca competencia gratuita" se
  evalúa con eso, no con intuición.

---

## A. Skills / workflows para agentes

Hallazgos:
- Hay mercados de pago reales, pero de precio bajo y comisión alta:
  KissMySkills ($9 por skill, $39 por bundle, $6,99/mes catálogo; 35% skills /
  40% agentes), Agensi (70% al vendedor, mínimo $1), SkillHQ (€2–50, 80–85%),
  youraitools (bundles $79–119). Fuente: guías comparativas de esos
  mercados (2026-12).
- Gratis y masivo: skills.sh (Vercel, `npx skills add`), claudeskills.info
  (42k+ skills), SkillsMP (buscador de SKILL.md), marketplaces oficiales de
  Anthropic (plugins gratuitos/verificados).
- Lectura: **pagar por skills existe, pero es un mercado de $9–119 y commoditizado**;
  el valor está en packs específicos y probados, no en "otra skill". El copy es
  fácil; la instalación y la confianza (seguridad, licencia, anti-piratería) son el
  costo real. Nadie parece pagar $100+ por una skill suelta salvo bundles con
  contenido amplio.

Bajo esta categoría no se gana siendo "otra skill"; se gana siendo un **pack
integrado** (config + auditoría + instalación para 4 editores) con licencia y
actualizaciones, y se vende como complemento de un producto, no como negocio solo.

## B. Observabilidad / seguridad visual de agentes

Hallazgos:
- Observabilidad LLM está saturada y bien precificada: Langfuse Core $29/mes
  (100k unidades), LangSmith $39/seat/mes, Braintrust Pro $249/mes, con tiers
  gratis decentes (50k unidades, 5k trazas, 1GB/10k scores). Fuentes: pricing
  público (LangChain, Braintrust, resúmenes de 2026-12).
- Eso es **producción/telemetría** (traces, scores, retención). No es lo mismo que
  "auditoría de configuración y exposición de dinero".
- Para auditoría de configs hay scanners (mcp-security-audit, context-guard,
  mcp-token-budget-guard, mcp-context-budget), mayormente CLIs/CI, con poca
  interfaz visual "Stripe Docs".
- Lectura: un dashboard de observabilidad compite contra marcas con funding y
  precios de entrada $29+. Un **auditor visual de configs/policies** es un nicho
  distinto (menor competencia visual), pero el ticket es menor y la compra es
  más "curiosity" que urgencia, salvo que muestre exposición de dinero real.

## C. Monetización de agentes / MCP servers (paywall, checkout)

Hallazgos (categoría activa y con competencia directa):
- x402 (protocolo/facilitator): Coinbase CDP docs (cobrar por tool call sobre
  MCP), Cloudflare Agents (`paidTool`), x402 foundation (TS/Python).
- HEVN: paywall x402 para MCP, precio por tool, proxy URL, USDC en Base vía
  facilitador de Coinbase, sin cuenta del comprador, cobro solo si la llamada
  tiene éxito.
- xpay.sh: registro de servidor MCP + precios por tool, proxy, API keys, límites
  de gasto, recibos con tx hash.
- Tu propio paygate-usdt: 0% comisión, 7 cadenas, factura hosteada, webhooks
  firmados, MCP server, x402 v2, suscripciones, dashboard de merchant.
- Lectura: **el "paywall para MCP" ya existe gratis/standard vía x402**, y hay
  provedores hosteds (HEVN, xpay) con UX hecha. La diferencia posible para ti no
  es "cobrar por tool" (es estándar) sino: **USDT en cualquier cadena + 0% +
  self-host + setup por agente en un prompt + no depender de un facilitator
  tercero**. Eso es un ángulo real, pero el comprador (vendedor de MCP server)
  puede preferir x402/ECP por estatus; y hay que demostrar que USDT multi-chain
  le conviene frente a USDC/Base.

## D. Seguridad / spend caps / loops para agents con dinero real

Hallazgos (competencia alta y variada):
- 1Claw: límites server-side (cadena, allowlist de destinatarios, cap por
  tx/día, allowlist de tokens), simulación antes de firmar, HSM, log auditado
  encadenado.
- SpendVeto: policy engine, aprobaciones humanas, jerarquía de presupuestos,
  scope por tool/cadena, kill switch, MCP nativo, recibos firmados, webhooks.
- Fireblocks: policy rules de enterprise para flete de agents, aprobaciones,
  reconciliación.
- Circle: agent wallets con límites por defecto (~100 USDC/mes) y allowlists.
- Openfort: session keys (ERC-7715) + signing policies, fail-closed.
- leashd: gate determinista **local** (OSS, gratis), caps, allowlists, kill switch,
  audit firmado, MCP-native, multi-rail (Lightning, Cashu, x402/USDC).
- Lectura: la categoría está **bien cubierta**, con un OSS gratis fuerte (leashd)
  y enterprise caro (Fireblocks/1Claw). El hueco no es "tener caps", es:
  **visual, self-host, indio, USDT, y con detección de loops + kill switch en una
  pantalla**. Y conectar eso con la monetización del agente/mCPS del usuario.

## E. Nicho sorpresa / rápida monetización

Candidate oculto: **operadores individuales de agents que manejan dinero**
(trading bots, agents DeFi, agents de soporte con pagos, agents de investigación
que compran APIs). No son "devs que hacen demos": tienen cartera, pierden dinero
real y ya operan en crypto/USDT. Su dolor es concreto (loop, cap mal puesto,
destino equivocado) y su tolerancia a pagar un $29–49 una vez o $150 por auditoría
es más alta que la de un dev que solo configura un MCP. Su canal es escaso y
calificado: comunidades/foros de agents automatizados, GitHub (repos de bots),
directorios MCP, y SEO de error ("agent loop spent wallet", "x402 limit reached").

---

## Matriz — 5 candidatos (probabilidad de primer dólar en <30 días)

| # | Candidato | Problema agudo | Competencia gratis real | Encaje USDT | UI / "wow" | Ticket / modelo | Canal orgánico sin spam | 1er dólar <30d |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **Agent Spend & Loop Guard + dashboard visual** (self-host + MCP) | Un agente en bucle o con cap mal puesto drena fondos/API; hoy solo CLIs/JSON o enterprise | leashd (OSS gratis, local), SpendVeto (developper), 1Claw/Fireblocks (enterprise) | **Alto**: comprador cripto/nativo, paga USDT al instante | 3 pantallas: riesgo/exposición, spend vs caps en vivo, kill switch + aprobación | $49 pago único (pro) o $150 auditoría; opcional $9/mes | Directorios MCP, GitHub search (bots/agents), SEO de errores, skills registries | **Media** (nicho calificado; sin tráfico aún) |
| 2 | **Checkout/Paywall Builder en USDT para MCP/APIs** | Vendedor de MCP server/API no cobra, o cobra con fricción | x402 (estándar), HEVN, xpay (hosted), tu paygate | **Alto si el comprador es cripto**; bajo si es dev tradicional | Builder: paste URL + tools + precio → link/PDF de cobro; estado de cobros | $29–99 pago único (builder) o %/suscripción | Directorios, PyPI, SEO "monetize MCP server", comunidades de MCP | **Media-baja** (categoría con x402 gratis; diferenciación USDT) |
| 3 | **Pack de skills "MCP Kit"** para 4 editores (config + auditoría + instalación) | Configurar/debuggear MCP en 4 herramientas es manual y propenso a errores | Skills gratis en skills.sh/SkillsMP; packs pagados $9–119 en KissMySkills/SkillHQ | **Bajo-medio**: dev general no necesita USDT | "Instalación en un comando" + checklist + diffs visibles | $29–79 pago único (bundle) | Registros de skills, GitHub, SEO de errores | **Baja-media** (mercado real pero precio bajo y copy fácil) |
| 4 | **Auditor visual de configs/policies** (pega JSON/log → riesgo + costo + arreglo) | No sabes si tu config expone secretos o cuánto cuesta en contexto | Scanners CLI (mcp-security-audit, context-guard, token-budget-guard); poca UI visual | **Bajo** (auditor no necesita USDT para comprar; cobra tú) | Tabla/gráfico de hallazgos con severidad, hash y diff de arreglo | $49–150 auditoría; $29 informe | SEO de error exacto, directorios, LinkedIn prohibido → GitHub/foros | **Baja** (servicio, no producto; escala lento) |
| 5 | **Simulator/auditor de wallets para agents** (simula tx, valida policy, estima pérdida) | Un agente/firmó a un destino equivocado o con cap impropio; perdés dinero real | 1Claw/SpendVeto/Openfort (produccion), simuladores de wallet generales | **Alto** (Web3, nativo USDT/USDC) | "Simulación" con before/after de saldo y riesgo | $150 auditoría / $49 licencia | Foros de Web3/agents (prohibido cold outreach), GitHub, directorios | **Baja** (requiere dominio técnico y confianza) |

Notas: "Competencia gratis" incluye OSS y estándares; la columna no mide calidad.
Precios de skills/observabilidad verificados en páginas/guías de 2026; precios de
spend caps/paywall no publicados por los competidores → `[NO VERIFICADO]`.

---

## Recomendación: Top 1 = **Agent Spend & Loop Guard + dashboard visual**

**Qué es:** un servicio local/self-host que recibe la config de tu agent (o se
conecta a tu MCP server), detecta loops y patrones de gasto, aplica caps/allowlists
y kill switch, y lo muestra en una UI visual minimalista (exposición en USD, burn
vs cap, top tools, eventos). Opcional: un tool MCP `guard_action` que evalúa antes
de que el dinero se mueva, y un paywall en USDT para el MCP del usuario (add-on).

**Por qué este y no otro:**
- Usa lo que ya existe (burncap = caps/loops; chainguard = guardrails; mcpguard =
  servidor/CLI; paygate-usdt = cobro), sin inventar base.
- El comprador tiene dinero real y crypto/USDT → paga rápido y sin fricción de
  card/MoR; tu pasarela es 0% y sin bloqueos desde Argentina.
- Hay un hueco de *interfaz y caso de uso indio*, no de "caps" (ya hay OSS/enterprise).
- Es un producto (no un servicio): se licencia y se actualiza; la auditoría es el
  primer embudo, no el negocio.

**Cómo se ve (3 pantallas):**
1. **Connect/Paste:** pegar JSON de config o conectar MCP; estado "scanning" y
   resumen: 3 loops, 1 cap riesgoso, exposición estimada.
2. **Spend vs caps:** barras/linea simple (sin adornos), caps por tool/chain, kill
   switch visible, eventos con hash.
3. **Remediate:** diff de política listo para aplicar + "copy command".

**Por qué pagan en USDT:** el comprador ya opera en crypto; pagar en 30 segundos
con USDT a tu wallet es más natural que crear cuenta tarjeta/MoR. Tu 0% y tus
7 cadenas reducen fricción; el off-ramp/esas comisiones son tu costo, no del comprador.

**Cómo te encuentran sin spam:** directorios MCP (Glama/Smithery/mcp.so) con el
servidor MCP; GitHub search (repos de bots/agents, "spend limit", "loop guard");
SEO de errores exactos ("agent loop API spend", "x402 limit reached"); registries
de skills si empaquetas un skill `spend-guard`. Nada de outreach en frío.

**Aritmética (supuestos explícitos):**
- Camino alto ticket: $150 auditoría × 2 ventas = $300 brutos (≈$280-290 netos
  según rail y fees). Necesita 2 compradores calificados.
- Camino producto: $49 × 10 ventas = $490 brutos (≈$450-480). Necesita ~10 compradores
  con distribución; sin tráfico, el cuello de botella es distribución, no el precio.
- Veredicto: con 0 distribución, **la auditoría es el primer dólar**; el producto
  escala después. La probabilidad de primer dólar <30d es **Media** (no Alta) por
  canal, no por oferta.

---

## Plan de ejecución 48h (MVP visual + funcional)

**Reutilizar (0% código nuevo):**
- `burncap` (caps/loops/detección) como motor; `chainguard-mcp` como guardrails.
- `mcpguard-suite` para CLI/servidor MCP y formato de licencias (Ed25519 offline).
- `paygate-usdt` para facturas/verificación y (opcional) paywall por tool.
- Estilo landing existente (paleta/arcoíris prohibido) para la UI.

**Crear desde cero (mínimo):**
1. Motor de ingesta: normalizar config JSON (MCP servers, tools, caps) → modelo
   interno; detectar loops/patterns reutilizando la lógica de burncap.
2. UI estática (HTML/CSS/JS, sin build) con las 3 pantallas y datos de ejemplo
   reales del motor (no mockups inventados); modo "self-host" con engine local.
3. Checkout: botón → factura paygate-usdt ($49) → verificación → licencia
   Ed25519 offline; pantalla "recibo/activación".
4. Docs: 1 guía de error/loop + 1 guía de "cap antes de operar" (SEO).
5. Test E2E del flujo factura→verificar→licencia→activar (estilo
   `billing/e2e_local_test.py`) y tests del motor (loops/caps).

**Orden exacto hoy (6–8 h):** (a) definir modelo de datos y casos de loop/cap;
(b) cablear motor con 3 fixtures reales; (c) construir pantalla 1+2 estática;
(d) wire factura $49 con paygate en modo simulado; (e) E2E + tests; (f) deploy
Vercel (solo UI) + página de facturación local; (g) publicar en directorios MCP
con el servidor (si existe) y docs.

**Segunda ola (add-on):** paywall por tool con USDT para el MCP del usuario
(C), y pack de skills (A) como canal de distribución, no como producto principal.

---

## Riesgos / límites honestos

- Distribución es el cuello de botella, no la oferta: sin tráfico/contacto, 0
  ventas es el resultado más probable en 30 días.
- "Poca competencia gratuita" es solo parcial: hay leashd (OSS) y x402 (estándar).
  Tu ventaja es UX/integración/USDT/self-host, no exclusividad.
- paygate-usdt: 0% de plataforma, pero fees de red/off-ramp y cumplimiento/tributo
  son tuyos; `[NO VERIFICADO]` condiciones de onboarding/KYC para merchants en Argentina.
- La auditoría de $150 requiere confianza y alcance acordado; define alcance y
  política de reembolso antes de vender.
- No publiques claims de métricas/usuarios que no tengas.
