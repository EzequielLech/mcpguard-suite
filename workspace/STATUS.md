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

## Siguiente paso manual prioritario
1. Crear checkout en Polar.sh (tarjeta) y/o una factura PayGate USDT; pegar la URL en
   `landing/app.js` → `MCPGUARD_LINKS.pro`.
2. `cd suite && python -m build && twine check dist/*` y subir con token PyPI.
3. Con un pago real: `billing/issue_license.py --features ... --holder ...` y entregar la clave.