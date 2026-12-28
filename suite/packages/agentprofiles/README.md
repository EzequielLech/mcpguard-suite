# AgentProfiles

CLI local-first, zero-infra y **solo stdlib de Python 3.10+** para cambiar
entre identidades de agentes de IA (work / personal / cliente) con un solo
comando, y fijar el perfil por repositorio con `.agentprofile`.

- Sin VMs, sin red, sin telemetría.
- `.agentprofile` en el repo contiene **únicamente el nombre del perfil** —
  jamás tokens ni claves. Los secretos que cree el propio agente viven en el
  config dir del perfil (fuera de git, en tu home), nunca en el manifest.
- Solo gestiona tus propias cuentas/configuraciones en tu máquina: nada de
  compartir credenciales ni evadir límites.

## Cómo funciona

Cada perfil es una carpeta en `~/.agentprofiles/profiles/<name>/` con un
`manifest.json` (metadatos + env **no sensible** + qué config dirs aplicar).
Al activar, `use` emite comandos para tu shell que fijan:

- `AGENTPROFILES_PROFILE=<name>`
- `CLAUDE_CONFIG_DIR=<perfil>/config/claude` (si el perfil lo declara)
- `CODEX_HOME=<perfil>/config/codex` (si el perfil lo declara)
- las variables no sensibles del manifest

…y hace *unset* de las rutas no declaradas, para que cambiar de perfil en la
misma terminal sea determinista. La salida de `use` por stdout es **solo** el
script (los avisos van por stderr), así que es seguro evaluarla.

## Instalación rápida

```bash
python -m pip install -e ".[test]"   # o solo `pip install -e .` en producción
agentprofiles create work --template work
agentprofiles create personal
agentprofiles pin work                # escribe .agentprofile (solo "work") en este repo
```

Activa en la terminal actual (`--shell` por defecto: auto-detecta):

```powershell
agentprofiles use work | Invoke-Expression        # PowerShell
```

```bash
eval "$(agentprofiles use work)"                  # bash / zsh
```

Sin instalar, desde la raíz del repo: `python -m agentprofiles ...`.

## Comandos

| Comando | Qué hace |
|---|---|
| `agentprofiles create <name> [--template empty\|work\|personal] [--description TEXT]` | Crea perfil + `manifest.json` + config dirs declarados |
| `agentprofiles list` | Lista perfiles; marca `[active]` (env de la sesión) y `[pinned]` (repo actual) |
| `agentprofiles use <name> [--shell powershell\|bash\|zsh]` | Imprime el script de activación listo para `eval`/`Invoke-Expression` |
| `agentprofiles pin <name>` | Escribe `.agentprofile` en el cwd (solo el nombre, atómico) |
| `agentprofiles doctor` | Valida store, manifests, pin, env activa y URLs MCP duplicadas |

## Manifest y seguridad

```json
{
  "name": "work",
  "description": "Work identity",
  "env": {"WORKSPACE_MODE": "work"},
  "config_dirs": {"claude": "config/claude", "codex": "config/codex"},
  "mcp_snippets": [{"name": "mcp", "path": "mcp/servers.json"}]
}
```

- Nombres de perfil: 1–64 chars `[A-Za-z0-9_-]` empezando alfanumérico,
  canonicalizados a minúsculas; `..`, separadores y nombres reservados de
  Windows (`CON`, `NUL`, …) se rechazan.
- `env` rechaza claves con pinta de secreto (`*TOKEN*`, `*SECRET*`,
  `*PASSWORD*`, `*API_KEY*`, …) y las reservadas que maneja la activación
  (`CLAUDE_CONFIG_DIR`, `CODEX_HOME`, `AGENTPROFILES_PROFILE`). Los mensajes
  de error nunca incluyen valores.
- `config_dirs`/`mcp_snippets[].path` deben ser relativos y quedar dentro
  del perfil (sin `..` ni rutas absolutas).

### URLs MCP duplicadas

Algunos clientes identifican conectores por URL y no pueden tener dos
cuentas para la misma URL en una configuración. `doctor` (y `list`/`use`
como avisos por stderr) detectan URLs MCP repetidas entre perfiles y las
reportan **solo por origen** (`scheme://host[:puerto]`, sin path/query —
pueden llevar tokens):

```
[WARN] duplicate MCP connector URL https://mcp.example.com used by: work (mcp/servers.json), personal (mcp/servers.json) — keep each account in its own profile
```

## Ejemplo real (`create → pin → use → doctor`)

```
$ agentprofiles create work --template work
[agentprofiles] created profile 'work' at <home>/.agentprofiles/profiles/work
[agentprofiles] activate with: agentprofiles use work
$ agentprofiles pin work
[agentprofiles] pinned 'work' in <repo>/.agentprofile (profile name only; no secrets)
$ cat .agentprofile
work
$ agentprofiles use work --shell powershell
# agentprofiles: activate profile 'work' (powershell)
$env:AGENTPROFILES_PROFILE = 'work'
$env:CLAUDE_CONFIG_DIR = '<home>/.agentprofiles/profiles/work/config/claude'
$env:CODEX_HOME = '<home>/.agentprofiles/profiles/work/config/codex'
$env:WORKSPACE_MODE = 'work'
$ agentprofiles doctor
AgentProfiles doctor
[OK] python: 3.10.6
[OK] store: <home>/.agentprofiles exists and is writable
[OK] profiles: 2 valid profile(s) under <home>/.agentprofiles/profiles
[OK] pin: <repo>/.agentprofile pins profile 'work'
[OK] mcp: no duplicate MCP connector URLs across profiles
doctor: OK (0 failure(s), 0 warning(s))
```

## Tests

```bash
python -m pytest -v
```

Los tests usan un store aislado (`AGENTPROFILES_HOME` temporal); en
producción el default es `~/.agentprofiles` (también podés fijar
`AGENTPROFILES_HOME` para moverlo).

## Estructura

```
agentprofiles/
  store.py       perfiles en ~/.agentprofiles, manifest validado, URLs MCP duplicadas (redactadas)
  switcher.py    scripts de activación por shell + pin (.agentprofile solo con el nombre)
  cli.py         create | list | use | pin | doctor
  __main__.py    python -m agentprofiles
tests/           pytest: store, switcher, CLI + subprocess (HOME aislado)
```

## Limitaciones v0.1.0

- La activación es por sesión de shell: abrí cada terminal con `use`
  (o evalúa el script desde tu rc). `pin` no activa nada por sí solo;
  sirve para que personas/CI sepan qué perfil corresponde al repo.
- Mapeos integrados: `CLAUDE_CONFIG_DIR` y `CODEX_HOME`. Otros agentes se
  cubren con variables no sensibles del manifest si aceptan env vars.
- La detección de URLs duplicadas analiza snippets JSON declarados en el
  manifest; no sincroniza perfiles entre máquinas.
