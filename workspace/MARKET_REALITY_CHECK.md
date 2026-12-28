# Market reality check — mcpguard-suite

Fecha: 2026-12-28. Fuentes: repos públicos (GitHub), docs de Polar.sh y el repo de
PayGate USDT. Nada de datos inventados. Cuando algo no pude verificar, va como
[NO VERIFICADO].

## Veredicto corto

- **No es vendible hoy como "Pro $19"**: del paquete Pro solo está implementado y
  gateado `reports`. Los otros tres features anunciados (`sync_multi_env`,
  `encrypted_profiles`, y en la landing "advanced quota rules") no están
  implementados ni gateados en el CLI. Eso es una promesa que no se puede cobrar.
- Tras arreglarlo (feature `team_policy` implementada + gate + tests), el tier Pro
  vendible es: **reports + team policy CI gate**. El resto va explícito a Roadmap.
- La categoría (sync/OAuth/quota) es **abundante y gratis**. No hay space para
  "otra herramienta de sync": hay que vender un problema concreto (auditoría/área
  de equipo) o volverse infraestructura de un equipo, no un utilidad individual.
- Primer $100–200: más probable con **1–2 auditorías de $150** que con ~11
  licencias de $19, si puedes llegar a compradores. Pero sin tráfico/contacto,
  ninguno de los dos vende; la distribución es el cuello de botella real.

## 1. Competencia (verificado en GitHub, 2026-12-28)

### (a) Sincronizar configs MCP entre Cursor / Claude Code / Codex / OpenCode

| Herramienta | Qué hace | Instalación | Precio |
| --- | --- | --- | --- |
| agents-anywhere | Inicializa/synca 10+ agentes, MCP normalization, pushes a repo privado | `npx agents-anywhere init` | [NO VERIFICADO] pricing (repo no lo declara) |
| agentsync | SSOT → Claude/Cursor/Codex/Antigravity, YAML, dry-run, backups, dedupe | `pip install agentsync-cli` | [NO VERIFICADO] |
| agent-hub-sync | SSOT para 9 agentes, **solo stdlib** (Python 3.11+), diffs | repo | Open source |
| mcp-sync | Sincroniza `mcpServers` entre clientes con tipos stdio/http/sse | repo | Open source |
| shaic | skills/rules/MCP entre 9 agentes, secrets fuera de git | repo | Open source |
| mcp-confsync | master → 9 formatos, import, dry-run, backups, no sobrescribe ilegibles | repo | Open source |

Lectura: **sync es commodity**. Cinco+ implementaciones libres, varias stdlib,
con dry-run y backups. No hay justificación para cobrar $19 por esto.

### (b) Diagnosticar OAuth en MCP

| Herramienta | Qué hace | Notas |
| --- | --- | --- |
| authprobe | Probar discovery (RFC 9728/8414), init, PRM, token endpoint con grant inválido, DCR opcional; códigos de fallo específicos | `authprobe scan <url>` |
| mcp-oauth-checklist | Checklist de host behavior + opciones `--register`, `--refresh`, `--check-replay` | early v0.1.0 |
| MCP TS SDK (#1972) y Inspector (#927) | Bug de `resource` con trailing slash (AADSTS9010010) | valida el caso que detecta `mcp-oauth-doctor` |

Lectura: hay herramientas de diagnóstico OAuth específicas y públicas. Nuestra
ventaja real es **integrada** (scan + fix con `.bak` + redaction) dentro de un CLI
que ya sincera configs, no el diagnóstico en sí.

### (c) Cuota / contexto / gasto en agentes MCP

| Herramienta | Qué hace | Notas |
| --- | --- | --- |
| mcp-token-budget-guard | 8 checks de bloat de `tools/list`, score 0–100, PASS/WARN/FAIL, savings | Node, zero-dep, GitHub Action |
| mcp-context-budget | scan/probe de tokens, selección de tools, lockfile para CI, compresión | SQLite/FTS5 opcional |
| tbguard | caps 4k/8k/16k, filtrado de ruido, ledger JSONL, **Python 3.10 stdlib**, también MCP server | muy parecido a quotaguard |
| context-guard | proxy/fencing de respuestas grandes con handles + `context_report` | requiere proxy inyectado |
| contextpulse-mcp | tracking en vivo, loop detection, historial Postgres | más producto que tool |

Lectura: cuota/contexto también es commodity y hay implementaciones Python stdlib.
`quotaguard` compite por integración y ledger, no por "una herramienta de cuota".

## 2. Auditoría de la propuesta actual (código + landing)

- `suite/mcpguard/pro.py`: solo `reports` está gateado en `_cmd_report`.
  `sync_multi_env`, `team_policy`, `encrypted_profiles` existen como enum pero
  **no se enforcement en ningún comando** → se venden como Pro sin estar.
- `landing/index.html`: la tarjeta Pro prometía "Multi-environment sync",
  "Encrypted profile export/import", "Advanced quota rules" → no implementados.
- Consecuencia: un usuario que compra $19 y espera X y no encuentra X = reembolso/
  disputa y mala reputación. **No vendible tal cual.**

## 3. Ajuste concreto Gratis vs Pro (implementado y verificado)

**Gratis (MIT, open source):** sync de un entorno, `oauth scan` + `fix` (con .bak),
quota hook/ledger/report básico, profiles básico, `doctor`, servidor MCP con 5 tools.

**Pro/Team — $19 pago único (ahora implementado y gateado):**
1. `reports` — agregación JSON/Markdown de las cuatro herramientas (`mcpguard report`).
2. `team_policy` — `mcpguard team init` + `mcpguard team check` con exit
   no-cero para CI; políticas de transporte, https y secretos literales.

**Roadmap explícito (no vendido en $19):** multi-environment sync,
encrypted profile export/import, advanced quota rules. Se anunció como Roadmap
para no vender lo que no existe.

Por qué este corte: el gratis da confianza y uso diario (y genera tráfico/SEO);
el Pro resuelve un problema de **equipo/CI** (gate de políticas que falla el build),
que es lo que una organización paga por evitar. El $19 es un comprueba de intención,
no un negocio de margen.

## 4. Cobro desde Argentina ($0 fijo) — condiciones verificadas

### Polar.sh (tarjeta, Merchant of Record) — docs oficiales
- Plan Starter: **$0/mes + 5% + $0,50 por transacción**. Pro $20/mes → 3.8% + $0,40.
- +1,5% si la tarjeta no es de EE. UU. (incluye Link guardado).
- Reembolsos posibles, **pero Polar no devuelve las comisiones**.
- Disputa: $15 por disputa, se descuenta igual.
- Settlement: 7 días por defecto (orgs nuevas desde 2026-05-12).
- Payout: Stripe Connect Express, manual, mínimo USD 10; fee 0,25% + $0,25 por
  payout; cross-border 0–1,25%; fee $2 si no hay payout en 30 días.
- **Argentina está en la lista de países de payout** (South America). Para persona,
  hay que verificar que Stripe Connect Express soporte individuos en el país.
- Polar es MoR: maneja impuestos/ventas internacionales; tú recibes neto.

Cálculo ilustrativo (sin IVA/impuestos, tarjeta internacional, $19):
- 5% + $0,50 = $1,45; +1,5% intl = $0,285 → ≈ $1,74 de comisión.
- Neto ≈ $17,26 antes del fee de payout (y el payout lo pagas cuando retirás).
Para $150: 5% + $0,50 = $8,00; +1,5% = $2,25 → ≈ $10,25; neto ≈ $139,75.

### PayGate USDT (crypto no custodial) — repo del propio proyecto (v2.9.0)
- **0% de comisión de plataforma** en settlement; fondos directo a tu wallet.
- Facturas hosteadas + webhooks firmados HMAC-SHA256; 7 cadenas (Polygon, BSC,
  Base, Arbitrum, Ethereum, Solana, BTC Taproot); también MCP server.
- Tú cargas fees de red y el off-ramp (stablecoin → dinero local); cumplimiento/
  tributación es tu responsabilidad. [NO VERIFICADO: condiciones de KYC/Onboarding
  del servicio para merchants en Argentina — revisar en su dashboard/docs.]

### Comparación para este caso
- $19: Polar ~$1,74 de comisión (≈9%); PayGate $0 de plataforma pero fricción de
  wallet y off-ramp. Para $19, la fricción de crypto suele ser mayor que el ahorro.
- $150: Polar ≈ $10,25 (6,8%); PayGate $0 de plataforma + fees de red/off-ramp.
  Auditorías pagan la comisión de Polar sin drama.
- Recomendación: **Polar para tarjeta** (MoR, impuestos, Argentina soportado),
  **PayGate para USDT** (0%), y un solo checkout que redirija según método.
  No usar ambas para el mismo pago sin reconciliar.

## 5. Flujo real: del clic a la licencia

**Tarjeta (Polar.sh)**
1. Clic "Buy Pro" → URL de checkout de Polar (producto/price creado por ti).
2. El comprador paga; Polar es MoR, cobra impuesto según país, emite recibo.
3. Polar webhook a tu endpoint (verificación de firma) **o** consulta manual en el dashboard.
4. Tú emites la licencia (`mcpguard license create` o `billing/issue_license.py`) con
   features/holder y la envías (email/enlace). Hoy esto es **manual** salvo webhook+automation.
5. Comprador: `mcpguard license verify` / `MCPG_LICENSE_FILE=...` → Pro activado offline.

**USDT (PayGate)**
1. Clic → (si hay URL) checkout hosteado de PayGate, o flujo de factura manual.
2. Comprador envía USDT a tu wallet; la factura/quórum se confirma on-chain
   (`/verify` o webhook firmado).
3. Tú verificas y emites la licencia; la enviás.
4. Activación igual que arriba.

Limitaciones reales hoy: no hay endpoint público de facturación en la landing
(`config.js` vacío), no hay automatización de webhook→emisión, y PyPI no está
publicado. Los 3 pasos manuales del usuario final son: crear producto/link en
Polar (o factura PayGate), conectar webhook/emisión, y subir a PyPI.

## 6. Veredicto comercial: $19 vs $150

Matemática simple (sin tráfico, suponiendo tasas de conversión realistas de
landing técnica: 0,5–2% a visitas cualificadas):
- $19 × 11 ventas = $209 brutos (≈ $197 netos con Polar).
- $150 × 2 ventas = $300 brutos (≈ $280 netos).
Para las mismas 100 visitas cualificadas:
- Si 1% compra licencia → 1 venta = $19 (no alcanza).
- Si 2% pide auditoría (nicho) → 2 ventas = $300.
El problema no es el ticket: es que **una auditoría requiere confianza y alcance**,
mientras que la licencia se compra en segundos. Estrategia honesta:
1. Usar las auditorías para los primeros $200 (alto ticket, relación directa,
   y sirven de caso de estudio).
2. Usar la licencia $19 como producto de escala solo cuando haya distribución
   (directories, perfil, docs) y un flujo automatizado de entrega.
3. No competir por "sync gratis" (commodity); competir por "auditoría + gate de
   equipo para repos que ya usan MCP".

## 7. Qué cambié en este paso (verificado)

- `suite/mcpguard/team.py` nuevo: política JSON (transports, https, secretos
  literales, allowed_servers) + `check_policy`.
- `mcpguard team init|check`: `check` gateado por Pro (`team_policy`); exit 1 si
  hay violaciones, 2 si falta política/licencia.
- 7 tests nuevos (suite: 42). `billing/e2e_local_test.py`: 8/8 PASS con servidor
  stub de PayGate, licencia real emitida y verificada, Pro permitido y free bloqueado.
- Bugs encontrados y corregidos: `argparse.ArgumentParser(help=...)` en
  `billing/paygate.py` e `issue_license.py` (rompían cualquier ejecución).
- Landing: instalación que funciona hoy (git+https), claims de Pro alineados a lo
  implementado, Roadmap explícito, bloque "qué pasa después de pagar" (métodos,
  comprobante, reembolso) y flujo "solicitar factura" vía issue template.
- Counts: 42 suite + 182 upstream = 224.

## 8. Pendientes que necesitan tu cuenta/claves (no ejecutables por mí)

1. Polar.sh: crear producto/price de $19 y $150, conectar webhook y definir
   destinatario de pago (Argentina via Stripe Connect Express). Verificar que tu
   onboarding individual/empresa esté aprobado.
2. PayGate: definir wallet y red (p. ej. TRC20/Base), y decidir si la factura se
   crea desde la app o por API con `PAYGATE_BASE_URL`.
3. PyPI: token + subir 0.2.0 (o bump) cuando el flujo esté cerrado.
4. Glama/Smithery/mcp.so: listing del servidor MCP (ya existe `mcpguard-mcp`).
5. Confirmar la política de reembolso con tu asesor/contable antes de publicarla
   como compromiso.
