# Auditoría inicial — estado real antes de la suite

Fecha: 2026-12-28
Alcance: escaneo de `D:\agent web3` y de los repositorios/activos existentes.

## 1. Inventario encontrado

No existía `D:\agent web3`. Se creó con la estructura pedida:
`workspace\`, `suite\`, `landing\`, `billing\`, `archive\`.

Activos localizados (todos en `D:\Proyectos` antes de la organización):

| Activo | Ubicación original | Commit | Tests declarados | Tests reales |
| --- | --- | --- | --- | --- |
| harnesssync | `D:\Proyectos\harnesssync` | `c883553` | 44 | 44 passed |
| mcp-oauth-doctor | `D:\Proyectos\mcp-oauth-doctor` | `c58767c` | 23 | 23 passed |
| quotaguard | `D:\Proyectos\quotaguard` | `3f097a0` | 70 | 70 passed |
| agentprofiles | `D:\Proyectos\agentprofiles` | `bc89705` | 45 | 45 passed |
| profile-readme | `D:\Proyectos\profile-readme` | `12bb6d8` | — | n/a (solo README/checklist) |

**182/182 tests pasan** en los cuatro paquetes. Los conteos declarados en los
commits son honestos (no fueron inflados).

`paygate-usdt` **no existe como repo local**. Sí existe como repo público:
`https://github.com/EzequielLech/paygate-usdt` (PUBLIC, branch `main`), y hay
documentación técnica en `web3/github/PayGate_USDT.md` con el endpoint real de
facturas (`POST /api/v1/paygate/invoices`). Por eso el cobro se integra contra
esa API documentada y no se inventó un proveedor.

## 2. Estado de git y remotes

Los cuatro repositorios tenían remote `origin` apuntando a
`https://github.com/EzequielLech/<repo>.git`, working tree limpio y `gh` autenticado
como `EzequielLech` (scopes: repo, workflow, gist, read:org).

No había repo `EzequielLech/mcpguard-suite`.

## 3. Hallazgos que condicionaron la construcción

1. Los cuatro paquetes son proyectos PyPI independientes (cada uno con su
   `pyproject.toml`), no un monorepo. La suite se construye como superficie
   única con el código vendorizado sin modificar (`UPSTREAM.md`).
2. El requisito de licencia offline Ed25519 choca con "stdlib-only": Python
   stdlib no tiene Ed25519. Se implementó verificando contra OpenSSL
   (clave y firma idénticas byte a byte) y se usó código vendorizado
   (`pure25519`, MIT) en vez de una implementación hecha a mano, que falló las
   pruebas de grupo y se descartó.
3. `modelcontextprotocol/inspector#3332` y `#3345` **no existen** (404 en la API
   de GitHub). No se usaron como evidencia en landing, tests ni docs.
4. No hay token de PyPI ni credenciales de cobro en el entorno; esos pasos
   quedan como manuales con comandos exactos.

## 4. Organización aplicada

Ver `ORGANIZE_MANIFEST.md`. Resumen: los 4 paquetes se movieron a
`suite\packages\`, `profile-readme` a `landing\`, los `.git` se respaldaron como
mirrors bare en `archive\git-history\` antes de eliminar los `.git` anidados para
permitir un solo repo publicable. No se borró código fuente.