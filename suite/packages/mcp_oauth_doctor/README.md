# MCP OAuth Doctor

CLI local-first, zero-infra y **solo stdlib de Python 3.10+** que diagnostica
errores comunes de OAuth/tokens en configuraciones MCP de **Claude Code,
Codex, Cursor y VS Code** — y repara de forma segura el más frecuente: el
trailing slash en `resource` que rompe Entra ID.

- Cero red, cero telemetría. Nunca verifica firmas ni renueva tokens contra un IdP.
- **Nunca imprime valores de tokens/secretos/`Authorization`:** solo código,
  severidad, campo, tipo de credencial, longitud y `exp` cuando es JWT.
  Las URLs duplicadas/mismatch se reportan por origen (`scheme://host[:puerto]`).

## Instalación rápida

```bash
python -m pip install -e ".[test]"   # o solo `pip install -e .` en producción
mcp-oauth-doctor scan                 # auto-descubre configs conocidas
mcp-oauth-doctor scan --config .mcp.json --json
mcp-oauth-doctor fix --dry-run        # vista previa de correcciones
mcp-oauth-doctor fix                  # aplica + backup .bak por archivo
mcp-oauth-doctor doctor               # entorno + scan de lo descubierto
```

Sin instalar, desde la raíz del repo: `python -m mcp_oauth_doctor ...`.

## Qué detecta

| Código | Severidad | Significado |
|---|---|---|
| `JWT_EXPIRED` / `JWT_EXPIRING_SOON` / `JWT_NO_EXPIRY` / `JWT_MALFORMED` | error/warn | Payload JWT decodificado localmente (base64), sin verificar firma |
| `RESOURCE_TRAILING_SLASH` | warn, **fixable** | `resource` termina en `/` (rompe Entra ID, `AADSTS9010010`) |
| `OAUTH_NO_REFRESH_TOKEN` | warn | Hay OAuth/resource pero ningún refresh token en el config |
| `TOKEN_AUDIENCE_MISMATCH` | warn | `aud` del JWT no coincide con ningún `resource` |
| `DUPLICATE_URL` / `DUPLICATE_SERVER_NAME` | warn | Misma URL/nombre en varios configs (origen redactado) |
| `MALFORMED_URL`, `URL_CONTAINS_USERINFO`, `MISSING_COMMAND_OR_URL` | error/warn | URLs inválidas, credenciales en URL, server sin comando ni URL |
| `REFRESH_TOKEN_IN_CONFIG`, `TOKEN_EXPIRY_UNKNOWN`, `AUTH_HEADER_PRESENT` | warn/info | Credenciales en texto plano u opacas, siempre redactadas (tipo + longitud) |

Formatos soportados: JSON de Claude/Cursor (`.mcp.json`, `.cursor/mcp.json`),
VS Code (`.vscode/mcp.json`, raíz `servers`), OpenCode (`mcp`) y TOML de Codex
(`.codex/config.toml`). `--config` acepta archivos repetidos o un directorio
(busca los nombres conocidos dentro). Sin `--config`, descubre en el cwd y en
`~/.codex/config.toml` / `~/.cursor/mcp.json`.

Exit codes: `scan`/`doctor` → `1` si hay findings `error`, `0` si solo
warn/info. `fix` → `1` si quedan errores tras corregir (los tokens expirados
requieren re-login en el cliente; el doctor no los renueva).

## Fixer

La única corrección automática v0.1 es quitar el trailing slash de
`resource`/`resourceUrl`, preservando campos vecinos, orden de claves JSON,
comentarios y demás líneas TOML. Antes de escribir crea `<archivo>.bak` con
el contenido original y reemplaza atómicamente. `--dry-run` no toca nada.

## Ejemplo real (token expirado, siempre redactado)

```
$ mcp-oauth-doctor scan --config .mcp.json
MCP OAuth Doctor - scan
Configs scanned: 1
  .mcp.json
Servers scanned: 1
Findings: 1 error(s), 2 warn(s), 1 info
[ERROR] JWT_EXPIRED .mcp.json server=api field=headers.Authorization: Bearer JWT is expired (type=JWT, len=104, exp=2026-12-25T14:38:48Z, expired 1.0d ago)
[WARN] OAUTH_NO_REFRESH_TOKEN .mcp.json server=api: OAuth/resource is configured but no refresh token was found in this config; if the client does not store/rotate refresh tokens separately, connections will expire until manual re-auth
[WARN] RESOURCE_TRAILING_SLASH .mcp.json server=api field=oauth.resource: resource URL ends with '/'; some authorization servers (e.g. Entra ID) reject the trailing slash in the resource parameter
[INFO] AUTH_HEADER_PRESENT .mcp.json server=api field=headers.Authorization: Authorization header present (scheme=Bearer, len=111); value redacted
Result: FAIL
```

## Tests

```bash
python -m pytest -v
```

## Estructura

```
mcp_oauth_doctor/
  scanner.py   JSON/TOML (tomllib en 3.11+, parser subset en 3.10), JWT payload, duplicados
  fixer.py     fix de resource con backup .bak y escritura atómica (JSON + TOML por líneas)
  cli.py       scan [--config] [--json] | fix [--dry-run] [--config] | doctor
  __main__.py  python -m mcp_oauth_doctor
tests/         pytest: scanner, fixer, CLI + subprocess (redacción verificada)
```

## Limitaciones v0.1.0

- Sin verificación de firma JWT, sin introspect/revoke, sin red: RENOVAR un
  token expirado requiere el flujo de login del cliente.
- El parser TOML propio (Python 3.10) cubre el subconjunto típico de configs
  Codex; en 3.11+ se usa `tomllib` completo.
- `fix` solo normaliza `resource`: el resto de findings son diagnóstico para
  que los corrijas vos o tu cliente (mover refresh tokens fuera del config, re-login, etc.).
