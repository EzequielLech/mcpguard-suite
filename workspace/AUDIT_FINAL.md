# Auditoría final — pre-publicación

Fecha: 2026-12-28
Alcance: `suite/` (código + tests), `landing/` (copy/despliegue), `billing/` (cobro/licencias).

## 1. Tests (ejecutados, no declarados)

| Suite | Resultado |
| --- | --- |
| `suite/tests` (CLI, licencias, Ed25519 KAT, upsell) | 24 passed |
| `packages/harnesssync/tests` | 44 passed |
| `packages/mcp_oauth_doctor/tests` | 23 passed |
| `packages/quotaguard/tests` | 70 passed |
| `packages/agentprofiles/tests` | 45 passed |
| **Total** | **206 passed** |

Verificado también:
* `scripts/stdlib_guard.py` → "core imports are stdlib-only (vendor excluded)".
* Ed25519: firma/verificación idénticas a OpenSSL (`test_known_answer_vector_matches_openssl`).
* Flujo completo de licencia: `license create` (con clave vendor) → `license verify`
  → `report` en modo Pro (salida real, no simulada).

## 2. Seguridad

Revisión estática + comprobaciones ejecutables:

* **Secretos**: no se encontraron claves privadas/tokens en el árbol publicable.
  `billing/keys/private_seed.hex` está fuera del commit (`.gitignore`) y se
  verifica con `git check-ignore`.
* **Inyección de comandos**: la CLI no construye comandos de shell a partir de
  entradas del usuario; las llamadas a la API usan `urllib` con JSON.
* **Archivos de config MCP**: el lector procesa rutas declaradas por el usuario,
  con límites de tamaño en la licencia (`MAX_PAYLOAD_BYTES`) y sin ejecutar
  contenido de config.
* **Licencias**: firma Ed25519 verificada contra clave pública compilada;
  payload cacheado con tope; features desconocidas ignoradas (no otorgadas);
  caducidad comprobada; claves inválidas → mensaje genérico (sin oráculo).
* **Dependencias**: core sin dependencias de terceros; vendor con licencia MIT
  y NOTICE.
* **Historial**: los `.git` anidados se reemplazaron por mirrors bare en
  `archive/git-history/` (ver `ORGANIZE_MANIFEST.md`).

Limitaciones conocidas (declaradas, no ocultas):
* La implementación vendorizada es pure Python: más lenta que OpenSSL, pero
  suficiente para licencias (una firma por compra).
* `paygate.py` asume la forma de endpoint documentada por la app del comercio;
  no se probó contra un cobro real (falta wallet/base URL configuradas).
* La landing tiene enlaces de checkout vacíos a propósito (`config.js`): se
  activan cuando el vendedor pone las URLs de Polar.sh/PayGate.

## 3. Copy comercial / README

* Problema en la primera línea (inglés) + español en landing.
* Instalación en 2 bloques (PyPI / checkout), comandos reales.
* Pricing con dos ofertas claras ($19 Pro, $150 auditoría) y nota de $29 equipo.
* Sin claims no verificados: no se citan PRs ni estrellas; se listan tests y
  salidas reproducibles.
* FAQ responde a los 3 objetos (privacidad, Ed25519, licencia portable).

## 4. Checklist de publicación

- [x] Estructura de carpetas según el encargo
- [x] 206 tests verdes (suite + upstream)
- [x] Guard de stdlib-only
- [x] Licencias Ed25519 generar/validar (real, con clave vendor local)
- [x] Landing EN/ES + demo de terminal real + pricing
- [x] Cliente PayGate + generador/validador de licencias
- [x] CI Ubuntu+Windows, py3.10/3.12
- [x] Repo publicado: `https://github.com/EzequielLech/mcpguard-suite` (PUBLIC, branch `main`),
      sin la clave privada en el remoto (`git ls-tree` → 0 coincidencias).
- [ ] Publish a PyPI (requiere token API — manual)
- [ ] Activar enlaces de checkout en `landing/config.js` (manual)
- [ ] Configurar `PAYGATE_BASE_URL`/wallet y webhook (manual)

## 4b. Despliegue de la landing en Vercel (1 minuto)

1. https://vercel.com/new → importar `EzequielLech/mcpguard-suite`.
2. **Root Directory**: `landing` (Edit → set).
3. Framework: **Other**; Build Command: vacío; Output Directory: `.` (ya lo fija
   `landing/vercel.json`).
4. Deploy. Resultado: sitio estático EN/ES con toggle de idioma y demo real.

Alternativa CLI: `npx vercel --prod` desde la carpeta `landing`.

## 5. Lo que NO se hizo (y por qué)

* No se subió a PyPI: no hay token y `twine upload` es irreversible; se dejó
  el paquete listo (`python -m build`, `twine check`).
* No se crearon repositorios ni se publicó nada en LinkedIn/X/Reddit/Discord/
  Telegram/Bluesky ni correos en frío (prohibido por restricción).
* No se inventó evidencia de PRs ni métricas de estrellas.