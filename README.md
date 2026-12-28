# mcpguard-suite — workspace

Producto: una CLI para sincronizar configs MCP, diagnosticar OAuth/tokens, cuidar
el presupuesto de contexto y gestionar perfiles de agente (Claude Code, Cursor,
Codex, OpenCode).

```
landing/    sitio estático EN/ES listo para Vercel Free (+ perfil de GitHub)
suite/      paquete Python: CLI unificado, licencias Ed25519, 4 herramientas vendorizadas
billing/    cliente PayGate USDT, emisión de licencias, claves (privada gitignored)
workspace/  auditorías, estado, checklist de crecimiento
archive/    espejos .git bare + duplicados/temporales (nada eliminado)
```

Estado rápido: 206 tests verdes (24 suite + 182 upstream), core stdlib-only,
licencias Ed25519 verificadas contra OpenSSL. Ver `workspace/AUDIT_FINAL.md` y
`workspace/STATUS.md`.