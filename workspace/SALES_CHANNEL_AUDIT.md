# Auditoría de canales de venta — SpendGuard / mcpguard-suite

**Fecha:** 2026-12-29 (hora Argentina, UTC-03:00)
**Alcance:** auditoría sin filtro de producto, conversión y canales de compradores reales para SpendGuard (`https://web-seven-kappa-68.vercel.app`) y `mcpguard-suite` (`https://github.com/EzequielLech/mcpguard-suite`).
**Reglas estrictas:** $0 inversión, cero LinkedIn, cero X/Reddit/Discord/Telegram/Bluesky, cero cold email, cero spam.
**Método:** revisión del sitio en navegador real (desktop y móvil), lectura del código del dashboard/engine, ejecución de tests, revisión de los READMEs/topics, y verificación de las páginas oficiales de los directorios el 2026-12-29. Todo dato no verificado se marca `[NO VERIFICADO]`.

---

## 0. Veredicto brutal

**Hoy casi nadie compra los $49.** El dashboard gratis ya hace el trabajo central: analiza loops, caps y destinos, y devuelve exposición, riesgo, diff de política y política segura. El plan Pro dice "Local dashboard + engine, unlimited scans" — eso es lo mismo que el free. No hay archivo/descarga/entrega, no hay un gate de SpendGuard, y el E2E de cobro ($49) desbloquea `reports` y `team_policy` de **mcpguard**, no una feature de SpendGuard. Es un mal emparejamiento precio/producto: cobras por una licencia de otro producto y llamas al paquete "SpendGuard Pro Self-Host".

**Sí hay un comprador posible para los $150:** una persona o equipo que ya tiene un agente con efectivo real, sabe que un loop/cap/destino incorrecto duele, y quiere que lo revisen ellos. Pero hoy el alcance del audit es vago ("direct review... written report within 48h of scope confirmation"), no hay SLA/refund explícito, no hay quién cobra ni qué pasa si no entrega, y el flujo es USDT manual a una wallet personal con un issue de GitHub. Es un camino de compra real, pero de alta fricción y confianza; con refund, alcance escrito y pasos claros puede cerrar.

**El cuello de botella no es el precio ni el copy: es distribución y prueba.** Cero tráfico = cero conversiones, sin importar la oferta. Y los directorios MCP están mal asignados: **SpendGuard no es un servidor MCP**. Glama/Smithery/mcp.so "MCP Server" son para el `mcpguard-suite` (servidor stdio real, 5 tools). SpendGuard encaja en catálogos de AI tools/CLIs (`awesome-ai-agent-tools` es el mejor hueco) y, con barra alta, en la sección de seguridad de `awesome-ai-agents`.

**Lo que hay que hacer, en orden:**
1. Definir y entregar el Pro de verdad (archivo + licencia) o repositionar los $49 como bundle con la Pro de mcpguard; no cobrar lo que el free ya hace.
2. Escribir el alcance del audit y el refund, y usarlos en el checkout.
3. Llevar SpendGuard a `awesome-ai-agent-tools` (mejor fit) y a la sección de security de `awesome-ai-agents` (segunda intento).
4. Llevar el **suite** a Glama y luego a `awesome-mcp-sensors` (ese sí es un servidor MCP).
5. Medir: visitas, clicks al checkout, issues de pago, auditorías vendidas. Sin datos, se sigue adivinando.

---

## 1. Auditoría de producto y conversión (antes de los cambios)

### 1.1 La primera pantalla, como comprador escéptico

Antes de cambiar, abrir `https://web-seven-kappa-68.vercel.app/` con la expectativa de un comprador técnico que nunca había oído de mí:

- La página **arrancaba analizando el primer fixture** (`loop_infinite.json`) y saltaba a la vista "Spend vs caps", mostrando **$10.40**, riesgo **high**, **1 loop** y "changes recommended". El comprador ve un dashboard, no una propuesta.
- El H1 ("See the risk before your agent spends.") y el subhead explicaban qué hace la herramienta, pero **no el precio ni qué recibe por $49 vs gratis**.
- Los 3 fixtures eran etiquetas técnicas (`loop_infinite.json`, `risky_cap.json`, `invalid_destination.json`) con descripciones cortas. Mostraban casos, no el resultado comercial.
- La tabla de precios ($49/$150) estaba en la vista **Remediate**, después de analizar. No estaba arriba ni en el primer scroll en móvil.
- El título de la pestaña tenía un emoji 🐴 (hallazgo de diseño/QA; el HTML final no lo tiene, pero el tab cacheado lo mostraba).
- No había Open Graph, favicon ni canonical en el HTML servido; no había `robots.txt`/`sitemap.xml`.
- El checkout de $49 mostraba monto, producto, red, dirección, aviso de red y el texto "después de enviar...". **No** tenía link de Solscan, política de refund, entrega esperada, qué incluye exactamente, ni qué pasa si no llega.
- El flujo de pago era manual: enviar USDT SPL → abrir issue de GitHub con tx hash → verificación on-chain manual → licencia/slot. Es transparente, pero es una seam manual sin webhook, sin recibo y sin estado de pago.

**Prueba de 5 segundos:** el comprador ve "ve el riesgo antes de que tu agente gaste" y un dashboard con números. No ve: cuánto cuesta qué, qué incluye el free, qué incluye el Pro, qué pasa después de pagar, ni qué hace si algo sale mal. La respuesta no está en los primeros 5 segundos.

### 1.2 ¿Se entiende en 5 segundos qué recibe por $49 vs gratis?

**No.** El free es un dashboard navegador con escaneos ilimitados. El Pro dice "Local dashboard + engine, unlimited scans, no subscription. License verified offline". Si el dashboard ya es ilimitado y gratis, el Pro no añade una capacidad obvia. El E2E de cobro muestra que la licencia habilita `mcpguard report` y `mcpguard team policy` (features Pro del suite), no una capability nueva de SpendGuard. El comprador tendría que leer el código o hacer preguntas para saber qué compra. Eso es una fricción de conversión, no un detalle.

**Artefacto entregable vs claim:** no hay un archive/descarga de "Pro" ni una página de entrega. La licencia Ed25519 se emite, pero el paquete que la acompaña no está definido en el checkout. El `$150` tampoco define entregables exactos (formato del reporte, número de workflows, qué se envía, cuántas rondas de follow-up, qué es "scope confirmation").

### 1.3 Los 3 fixtures: buena demostración, mala venta

- `loop_infinite.json`: 8 transferencias de $0.40 a la misma dirección. El engine marca los repeats después del tercero como `BLOCKED` (`loop`), suma la exposición bloqueada y una proyección de 20× el promedio → **$10.40** de exposición (no es un saldo bancario; es una estimación de riesgo). 6 eventos bloqueados, 1 loop. Demuestra el detector, pero el comprador no se lleva una acción clara sin ir a Remediate.
- `risky_cap.json`: 6 llamadas API de $180 = $1.080; el cruce del cap diario de $1.000 bloquea el sexto; los primeros cinco quedan en `WARN` (`daily_cap_near` al 90%). Demuestra caps y near-cap, pero el label "6 API calls, daily cap near" engaña un poco: el sexto está bloqueado, no "near".
- `invalid_destination.json`: 2× $20 a una dirección allowlisted (PASS) + 1× $200 a `0xbbbb...` (BLOCKED, crítico). Demuestra allowlist, pero el label es técnico.

Mejora aplicada: cada fixture ahora tiene un botón "Try the 8-transfer loop" arriba, una sección "How it works", "What it catches / what it does not do", y el flujo de pago con pasos y refund. Los fixtures siguen siendo técnicos porque el producto es técnico; el copy ahora traduce el resultado.

### 1.4 Fricción y confianza de pago

Flujo actual (etiquetas automáticas/manuales):

1. **Comprador** hace clic en Buy → panel de checkout (automático, UI).
2. **Comprador** copia la dirección y envía USDT SPL on-chain (acción on-chain; sin intermediario).
3. **Comprador** abre un issue de GitHub con tx hash y sender wallet (acción manual).
4. **Tú** verificas la tx on-chain (manual; no hay webhook/automatización).
5. **Tú** respondes con la licencia Ed25519 (Pro) o confirmas el slot de auditoría (manual).

Lo que falta para reducir el miedo a mandar $49/$150 a un desconocido:
- Link de Solscan para ver la dirección y, después, la tx.
- Política de refund por escrito y ventana (7 días Pro / 48h audit).
- Entrega esperada y qué incluye (archivo/licencia vs reporte/follow-up).
- Aviso explícito de que es Solana SPL y no Ethereum/TRC20; enviar por la red equivocada pierde fondos.
- Recibo/factura opcional y un lugar para el scope del audit.
- Una promesa de respuesta/verificación (por ejemplo, 24h) y un canal de soporte.
- Claridad de quién cobra (nombre/handle) y que el pago es manual, no una pasarela automática.

Aplicado: el checkout ahora muestra link de Solscan, aviso Solana-only, "What happens next" (4 pasos), refund policy, soporte/manual verification, y el issue prefilled incluye scope/notes para el audit. Se mantuvo el flujo manual porque no hay servidor de payments; no se inventó un webhook.

### 1.5 Arimética y cuál es el primer camino de ingreso

Supuestos explícitos (no son datos reales de tráfico; el sitio no tiene analytics ni conversiones medidas):

| Escenario | Visitas/mes | Click al checkout | Issues de pago | Ventas | AOV | Ingreso/mes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Conservador | 500 | 2% = 10 | 20% = 2 | 10% = 0.2 | $150 | ~$30 |
| Base | 2.000 | 2% = 40 | 20% = 8 | 25% = 2 | $150 | ~$300 |
| Optimista | 10.000 | 3% = 300 | 25% = 75 | 20% = 15 | $150 | ~$2.250 |

Lectura: con $0 de tráfico pagado, el rendimiento depende de la distribución y la confianza. El $49 tiene un AOV bajo; necesita mucho volumen y una entrega real. El $150 audit es el primer camino de ingreso plausible si el alcance/refund son sólidos. El binding constraint es **distribución + confianza**, no el precio.

Recomendación de pricing:
- **Free:** dashboard, sin candado. Genera prueba y cuenta.
- **Pro $49:** solo si se entrega algo real: archive + licencia + (idealmente) una gate de SpendGuard o un bundle explícito con la Pro de mcpguard. Si no, reprecio/repack o no ofrecer.
- **Audit $150:** mantener, pero con alcance escrito, entregables, 48h, un follow-up, refund y un template de intake. Es el producto principal.

---

## 2. Dónde están los compradores: canales de búsqueda activa / directorios

Solo canales de búsqueda activa/directorios, sin redes sociales prohibidas ni cold outreach. Estatus verificado 2026-12-29.

| Canal | Qué acepta | ¿SpendGuard? | ¿Suite MCP? | Acción / costo |
| --- | --- | --- | --- | --- |
| GitHub Topics | Metadatos del repo | Sí (tags) | Sí (tags) | Hecho: `ai-agent-security`, `spend-limit`, `loop-guard`, `solana`, `usdt`, `mcp-server`. $0. |
| PyPI | Paquetes Python | Solo si se publica con nombre distinto (`spendguard` está tomado) | `mcpguard-suite` está 404 (no publicado) | Requiere token PyPI; no es directorio. $0. |
| Glama | Servidores/connectors MCP | **No** (no es servidor) | **Sí** (stdio, 5 tools) | Add Server desde el repo; gratis; claim con GitHub. |
| Smithery | Directorio curado; sin self-publish | No | No (sin publish) | Publish/CLI/accounts cerrados 2026-10-31; no usar. |
| mcp.so | AI product/CLI (formulario) y servidores (issue) | Sí en el formulario, pero **$69/$99** | Sí | Con $0: no; el issue libre es de servidores MCP. |
| awesome-ai-agent-tools | Catálogo de CLI tools | **Sí, buen fit** | Sí (CLI) | PR a `tools/catalog.json`; gratis. |
| awesome-ai-agents | Lista broad de AI agents | **Sí, alta barra** (security) | Sí (security) | PR README + `data/agents.json`; gratis; riesgo "notable" por 0 stars/new. |
| awesome-mcp-sensors | Servidores MCP | No | **Sí** | Requiere backlink/score de Glama; PR posterior. |
| Official MCP Registry | Servidores (package/remote) | No | **Sí** | `mcp-publisher` + paquete PyPI/npm; gratis; requiere ownership. |
| Perfil/README de GitHub | Perfil/repo | Sí | Sí | Hecho: SpendGuard arriba, Audit $150, 224/224 + 15/15. $0. |

Notas:
- **Glama** indexa desde GitHub y permite claim; no es un formulario de "AI tool". El suite es el candidato.
- **Smithery** dejó de tener publish/CLI/cuentas el 2026-10-31; el directorio quedó curado por Arcade. No hay flow de self-publish.
- **mcp.so** acepta AI product/CLI en su formulario, pero es de pago ($69 Standard / $99 Launch). La vía libre (issue #1 de `chatmcp/mcpso`) es un intake de servidores MCP. Con $0, no es la primera opción.
- **awesome-ai-agent-tools** es el mejor encaje para SpendGuard: catálogo de CLI utilities, entrada con `id/name/category/description/url/stars/crossPlatform/install`, y contador de categoría que hay que actualizar.
- **awesome-ai-agents** es una lista broad; la sección "Agent Security & Guardrails" encaja, pero exige PR, `data/agents.json`, self-disclosure y una barra de "notable" que un proyecto nuevo de 0 stars puede no pasar.
- **No** se abrieron PRs, issues ni listings: requieren cuenta/acción del usuario y respetar una envío a la vez. Los bloques exactos están en `DIRECTORY_SUBMISSIONS.md`.

Fuentes de verificación (2026-12-29): FAQ de Glama; anuncio/pivot de Smithery (2026-10-31); página de submit de mcp.so ($69/$99, AI product/CLI); CONTRIBUTING de `Awesome-llms-labs/awesome-ai-agents`; contributing/catalog de `Anil-matcha/awesome-ai-agent-tools`; PyPI JSON (`spendguard` 200, `mcpguard-suite` 404). No se usaron resúmenes de terceros como fuente primaria cuando hubo página oficial.

---

## 3. Cambios aplicados (producción y repo)

### 3.1 Dashboard `spendguard/web/`

- Primera pantalla ya no analiza solo: arranca en el hero con H1, subhead, 2 CTAs ("Try the 8-transfer loop" y "Compare $49 vs $150"), línea de confianza y 3 tarjetas de pricing (Free/Pro/Audit) con qué incluye.
- Se eliminó el auto-load del primer fixture; el comprador puede analizar cuando quiere o cargar una muestra.
- Pricing: Free (dashboard ilimitado, 3 samples, sin cuenta/tarjeta), Pro $49 (CLI + engine + source archive, licencia offline; el dashboard sigue free), Audit $150 (alcance, reporte, follow-up, 48h).
- Trust/refund: línea de confianza, fineprint de precios/pago, sección "How it works", "What it catches / what it does not do", y refund policy en el checkout.
- Checkout: monto/producto/red/dirección, link Solscan, aviso explícito Solana SPL (no Ethereum/TRC20), "What happens next" (4 pasos), refund policy, soporte/manual verification. El issue de confirmación prefija scope/notes para el audit.
- SEO: title/description sin emoji, canonical, OG/Twitter, JSON-LD `SoftwareApplication`, favicon, `robots.txt`, `sitemap.xml`, y páginas HTML de las 2 guías (además de los `.md`).
- Correcciones: sin auto-analysis; enlaces de pricing abren el checkout y llevan a Remediate; CTA "Remediate" funciona; mobile sin overflow; enlaces `docs/...` y hash `#view-remediate` funcionan.
- Tests: 15 passed (incluye SEO/assets, checkout/refund/Solscan, 3 fixtures/paridad).

### 3.2 Repo / docs

- `README.md` raíz: vista general, Start here, SpendGuard, suite, tests (224/224 + 15/15), docs/directories, status.
- `suite/README.md`: sección SpendGuard (no es MCP), links a las guías, y conteo 42 + 182 = 224.
- `spendguard/web/docs/prevent-ai-agent-infinite-loop-spend.md` + `.html`: guía de inglés, alta intención, con ejemplo JSON, CLI, checklist, CTA al dashboard y al audit.
- `spendguard/web/docs/usdt-spend-cap-for-web3-ai-agents.md` + `.html`: guía de inglés, caps por capa, Solana/USDT notas, ejemplo, CTA.
- `workspace/DIRECTORY_SUBMISSIONS.md`: ficha exacta de SpendGuard, matriz de elegibilidad, 4 links para pegar hoy, y advertencia de no usar directorios MCP para un no-MCP.
- Perfil GitHub (`EzequielLech/EzequielLech`): README actualizado con SpendGuard primero, tabla de planes, Audit $150, 224/224 + 15/15; commit `bff4692`.
- Topics de `mcpguard-suite`: actualizados a las 6 solicitadas (verificados).
- Fixes de tests: `tests/test_mcp_server.py` y `tests/test_team_policy.py` usaban `parents[2]` (repo root) en lugar de `parents[1]` (`suite/`), lo que rompía los subprocess (`No module named mcpguard`). Corregidos; suite 42/42.

### 3.3 Tests y verificación

```text
spendguard: 15 passed
suite:      42 passed
upstream:   44 + 23 + 70 + 45 = 182 passed
total:      224/224 (suite+upstream) + 15/15 SpendGuard
```

Antes de los fixes de path, los tests de MCP server fallaban con `No module named mcpguard`; ahora pasan. No se afirmó un total verde sin ejecutarlo.

### 3.4 Despliegue (ejecutado y verificado)

- `spendguard/web` se despliega en Vercel Free (proyecto `web`, alias `web-seven-kappa-68.vercel.app`).
- Deploy ejecutado con `npx --yes vercel@latest --prod --yes`; producción: `https://web-seven-kappa-68.vercel.app`.
- Verificado con curl: **200** en `/`, `/styles.css`, `/app.js`, `/config.js`, `/docs/prevent-ai-agent-infinite-loop-spend.html`, `/docs/usdt-spend-cap-for-web3-ai-agents.html`, `/robots.txt`, `/sitemap.xml`, `/favicon.svg`.
- Verificado en navegador real: hero + 3 tarjetas de pricing, demo del loop ($10.40 / high / 1), checkout Pro $49 con dirección/Solscan/refund/steps; móvil 390 px sin overflow; docs con 2 CTAs y enlace al `.md`.
- El deploy es por CLI (no Git-connected); para auto-deploy en cada push: `vercel git connect` o la integración GitHub de Vercel.

---

## 4. Qué NO se hizo / límites

- No se abrieron listings/PRs en Glama, mcp.so, awesome lists ni otros: requieren cuenta del usuario y una envío a la vez. Hay bloques listos.
- No se hizo pago on-chain real ni se emitió una licencia real; el E2E es simulado (stub PayGate). No se claima un cobro real.
- No se subió a PyPI (sin token) y `spendguard` está tomado por otro proyecto; `mcpguard-suite` es 404.
- No hay analytics/visitas/conversions medidas; la arimética usa supuestos explícitos, no datos reales.
- No se hizo outreach en frío, posts sociales, ni mensajes en redes prohibidas.
- El Pro sigue sin un artefacto de entrega definido (archive/licencia/SP). Esto es una conclusión, no un detalle: hasta que exista, los $49 no son una compra sólida.
- `[NO VERIFICADO]` tasas de conversión, tamaños de audiencia y efecto de cada directorio; no hay datos.

---

## 5. Los 3–4 links para pegar hoy (5 min cada uno)

1. **`Anil-matcha/awesome-ai-agent-tools` → Tools catalog** (mejor fit, gratis)
   https://github.com/Anil-matcha/awesome-ai-agent-tools
   Agregar la entrada JSON en `tools/catalog.json`, subir el contador de `AI Coding CLIs` de 14 a 15, validar y abrir un PR con disclosure de self-submission. Bloque exacto en `DIRECTORY_SUBMISSIONS.md` §G.1.

2. **`Awesome-llms-labs/awesome-ai-agents` → Agent Security & Guardrails** (gratis, barra alta)
   https://github.com/Awesome-llms-labs/awesome-ai-agents
   Una línea README + objeto en `data/agents.json` (`categories: ["security"]`), `npx awesome-lint`, PR con self-disclosure. Riesgo: "notable"/0 stars/new; es un segundo intento.

3. **Glama — el suite, no SpendGuard** (gratis, 5 min)
   https://glama.ai/mcp/servers → Add Server → `https://github.com/EzequielLech/mcpguard-suite`
   El suite es el servidor MCP real (5 tools, stdio). Claim con la cuenta de GitHub. Este listing es el backlink requerido para awesome-mcp-sensors.

4. **`punkpeye/awesome-mcp-sensors` — el suite, después de Glama** (gratis)
   https://github.com/punkpeye/awesome-mcp-sensors
   Un bullet, una entrada, un PR; no abrir hasta que exista el listing de Glama. Bloque exacto en `DIRECTORY_SUBMISSIONS.md` §G.4.

No pagar mcp.so ($69/$99) ni usar Smithery/PulseMCP si la regla es $0: no hay self-publish útil.

---

## 6. Siguientes 7 días (medición, no más teoría)

1. **Entregar el Pro de verdad:** crear `spendguard/pro/` con archive + licencia + instrucciones, o cambiar el nombre/oferta a "Pro license + mcpguard Pro bundle". No cobrar por lo que el free ya hace.
2. **Audit intake:** template de scope (repo/URL, framework, chains, wallets/allowlists, workflows, deadline) y una respuesta estándar de entrega/reclamo.
3. **Publicar en las 2 listas AI-tool** y en Glama para el suite; una envío a la vez; anotar URL/estado en `STATUS.md`.
4. **Medir:** visitas únicas, clicks al checkout, issues abiertos, pagos verificados, auditorías vendidas. Sin analytics, añadir un evento simple (sin datos personales) o usar GitHub issues como fuente.
5. **Repetir solo lo que tenga tracción:** si no hay issues/ventas en 7 días, el problema es oferta/proveedor, no copy; probar otra lista o otro segmento (agencias, founders con agents de trading), no spam.

---

## 7. Diagnóstico en una línea

Alguien compra el **$150** si tiene un agente con dinero real y necesita que alguien revise el setup/alcance; hoy compra poco el **$49** porque el free ya hace lo central y el Pro no entrega nada verificable. La prioridad no es más copy: es entregar el Pro, escribir el alcance/refund del audit, y llevar los productos a los directorios correctos (AI-tool/CLI para SpendGuard, MCP server para el suite).