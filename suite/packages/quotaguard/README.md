# QuotaGuard

CLI local-first, zero-infra y **solo stdlib de Python 3.10+** que protege a
desarrolladores de agotar sin avisar sus cuotas de Claude Code, Codex y
OpenCode al volcar salidas enormes de herramientas en el contexto del agente.

- Cero red, cero telemetría, cero API keys, cero MITM.
- Sin dependencias en runtime. `pytest` solo para tests.
- Multiplataforma (Windows/PowerShell, Linux, macOS) con `pathlib`.

## Qué hace (v0.3.0)

1. **Comprime** salidas de herramientas sobre el límite configurado:
   guarda el contenido completo en un artefacto local y emite
   40 primeras líneas + aviso con conteos exactos y ruta + 30 últimas líneas.
2. **Registra** cada pasada por un ledger append-only JSONL
   (`.quotaguard/ledger.jsonl`).
3. **Avisa** en `stderr` al llegar a `WARN` (>= `warn_ratio` del presupuesto)
   o `EXCEEDED` (>= 100%), sin romper el flujo (exit `0`), salvo `--strict`
   (exit `2` en `EXCEEDED`).
4. **Reporta** consumo/ahorro estimados y top de herramientas.

> Estimación explícita en todas partes: `tokens_est = ceil(chars / 4)`.
> El ledger mide las salidas que pasan por `hook`/`hook-json`; **no** mide
> el uso total del modelo (system prompt, reasoning, etc.).

## Instalación (desde fuente)

```bash
cd quotaguard
python -m pip install -e ".[test]"   # opcional; sin instalar también funciona
python -m quotaguard --help           # si corres desde esta raíz
```

## Instalación rápida (30 segundos)

```bash
python -m pip install -e .     # deja el comando `quotaguard` disponible
cd /tu/repo
quotaguard init                # crea .quotaguard.json local (opcional)
quotaguard snippet             # imprime los bloques listos para pegar
```

1. **Claude Code**: pega el bloque `PostToolUse` de `snippet` en
   `.claude/settings.json` (si ya tienes `hooks`, fusiona la clave
   `PostToolUse`; no dupliques el objeto).
2. **Codex / OpenCode**: agrega la función `quotaguard-hook` de tu shell
   (PowerShell `$PROFILE` o `~/.bashrc`, también en `snippet`) y envuelve
   el comando de tu herramienta: `mi-tool | quotaguard-hook`.

Listo: desde el próximo tool call, las salidas sobre el límite se comprimen,
quedan en `.quotaguard/artifacts/` y se registran en el ledger. Sin daemon
ni configuración extra.

## Uso

```bash
python -m quotaguard init
# crea .quotaguard.json de ejemplo (no sobrescribe uno existente)

some-tool --flags | python -m quotaguard hook --tool some-tool --task feature-x
# lee la salida por stdin, emite la versión (posiblemente) comprimida por
# stdout, registra en el ledger y avisa por stderr si toca WARN/EXCEEDED

python -m quotaguard hook --tool some-tool --task feature-x --strict  # exit 2 si EXCEEDED

python -m quotaguard hook-json --tool-format claude --task feature-x  # payload PostToolUse JSON (stdin->stdout)
python -m quotaguard hook-json --tool-format codex  --strict         # idem formato Codex, exit 2 si EXCEEDED
python -m quotaguard snippet                                         # bloques listos para pegar (Claude/Codex/OpenCode)
python -m quotaguard doctor                                          # valida config/ledger/artefactos en esta máquina (exit 1 si algo falla)

python -m quotaguard report            # resumen de hoy
python -m quotaguard report --days 7   # últimos 7 días (hoy incluido, UTC)

python -m quotaguard clean --older-than-days 7   # borra artefactos viejos
```

### Configuración (`.quotaguard.json`)

Se busca desde el directorio actual hacia arriba. Las rutas relativas se
resuelven contra el directorio del archivo de config.

| Campo | Default | Nota |
|---|---|---|
| `daily_budget_tokens` | `500000` | `0` = ilimitado |
| `task_budget_tokens` | `100000` | `0` = ilimitado |
| `warn_ratio` | `0.80` | en `(0, 1]` |
| `max_output_lines` | `150` | mínimo `70` (= 40 + 30 mostradas) |
| `max_output_chars` | `12000` | |
| `artifacts_dir` | `.quotaguard/artifacts` | artefactos truncados |
| `ledger_path` | `.quotaguard/ledger.jsonl` | append-only |

Claves desconocidas o valores inválidos abortan con error claro (evita typos
silenciosos). Los presupuestos se evalúan contra los tokens **comprimidos**
emitidos, que es lo que efectivamente consume el modelo desde esa salida.

### Integración con agentes

**Hooks nativos (v0.2, recomendado):** `quotaguard hook-json` habla el JSON
de `PostToolUse` de Claude Code/Codex por stdin/stdout: extrae `tool_name` y
el texto de `tool_response`/`tool_output` (string, objeto con
`output|content|text|result`, o lista de bloques de texto), lo comprime con
el mismo motor, lo registra en el ledger con el nombre real de la
herramienta y devuelve el payload modificado. `quotaguard snippet` imprime
el bloque exacto para `.claude/settings.json` y las funciones
`quotaguard-hook` de PowerShell/bash — ver «Instalación rápida».

- **Claude Code**: hook `PostToolUse` con command
  `quotaguard hook-json --tool-format claude`. Payloads sin texto utilizable
  pasan intactos y **no** se registran; JSON inválido también pasa tal cual.
- **Codex / OpenCode**: función `quotaguard-hook`
  (`hook-json --tool-format codex`) en tu perfil de shell envolviendo el
  comando de la herramienta, o el pipe genérico de abajo.

**Genérico (v0.1):** salida cruda de herramienta por stdin con `hook`:

```bash
pytest -q | python -m quotaguard hook --tool pytest --task fix-ci
```

Semántica de errores: todo es *fail-open* — si algo inesperado falla, se
emite la salida/payload original intacto por stdout y el error por stderr
(exit `0`; con `--strict`, exit `2` si un presupuesto llega a `EXCEEDED`).
Nada rompe la sesión salvo petición explícita. Nota: en `PostToolUse`
nativo, `--strict` (exit 2) sirve para que veas el error en stderr; la
herramienta ya se ejecutó, no se revierte.

## Salida real (demo con archivo simulado de 500 líneas)

```
$ python -m quotaguard hook --tool bash --task demo < demo-input.txt   (exit 0)
line 0001: some tool output here
line 0002: some tool output here
...
[QuotaGuard truncated: omitted 430 lines (13760 chars) of 500 lines (16499 chars total); full output: <repo>/.quotaguard/artifacts/20261226T131503016544Z_bash_ae2132a9.log]
line 0498: some tool output here
line 0499: some tool output here
line 0500: some tool output here

# stderr (presupuesto diario de la demo: 700):
[QuotaGuard] WARN: daily budget 634 / 700 (90.6%) [WARN]
```

```
$ python -m quotaguard report
QuotaGuard report
Period (est., chars/4): 2026-12-26 (1 day(s), UTC)
Ledger entries: 1
Tokens seen (raw est.): 4,125
Tokens consumed (compressed est.): 634
Tokens saved (est.): 3,491
Daily budget (today): 634 / 700 (90.6%) [WARN]

Top tools by tokens consumed (compressed est.):
  #  tool  raw    consumed  saved  entries
  1  bash  4,125  634       3,491  1
```

Ahorro medido en la demo (estimación `ceil(chars/4)`):

| Escenario | Tokens bruto (est.) | Tokens emitido (est.) | Ahorro | % ahorrado |
|---|---:|---:|---:|---:|
| Demo: 500 líneas (sobre el límite) | 4,125 | 634 | 3,491 | 84.6% |
| Salida bajo el límite (sin truncar, por diseño) | = bruto | = bruto | 0 | 0.0% |

Rendimiento medido de `hook-json` en proceso (mediana, sin contar el startup
del intérprete, Windows/Python 3.10):

| Payload | Mediana |
|---|---:|
| Chico (10 líneas) | 9,3 ms |
| Mediano (500 líneas) | 11,6 ms |
| Grande (50.000 líneas, ~1,7 MB) | 27,9 ms |
| `report` sobre ledger de 20.000 entradas (streaming, sin cargar todo en memoria) | 174 ms |

Entrada correspondiente en el ledger (JSONL, una línea):

```json
{"artifact_path": "<repo>/.quotaguard/artifacts/20261226T131503016544Z_bash_ae2132a9.log", "compressed_tokens_est": 634, "raw_tokens_est": 4125, "repo": "quotaguard-demo", "saved_tokens_est": 3491, "task_id": "demo", "timestamp": "2026-12-26T13:15:03Z", "tool_name": "bash"}
```

## Tests

```bash
python -m pytest -v
```

## Estructura

```
quotaguard/
  config.py      .quotaguard.json + defaults validado (stdlib json)
  compressor.py  truncado determinista + artefactos + tokens_est chars/4
  ledger.py      JSONL append-only, agregación diaria/task, OK/WARN/EXCEEDED
  adapters.py    payloads PostToolUse JSON (claude/codex/generic), pass-through seguro
  cli.py         init | hook | hook-json | snippet | doctor | report | clean
  __main__.py    python -m quotaguard
tests/           pytest: compressor, config, ledger, adapters, CLI + hardening (unicode, concurrencia, doctor, JSON profundo)
```

## Limitaciones v0.3.0

- Solo mide salidas que pasan por `hook`/`hook-json` (no uso total del modelo).
- Estimación `ceil(chars/4)`: estable y determinista, no un tokenizer real.
- Sin daemon ni proxy. `hook-json` asume el contrato PostToolUse: reemplaza
  el texto de `tool_response`/`tool_output` de vuelta en el payload; si una
  versión de cliente ignora ese campo, el ledger/artefacto quedan registrados
  pero el texto original puede seguir llegando al modelo — verifícalo en tu
  versión con `report` tras una salida grande.
