# Landing (estática, EN/ES)

Listo para Vercel Free. Sin build, sin dependencias, sin analytics.

## Archivos

- `index.html` — una página: hero, herramientas, pricing, instalación, compra, FAQ.
  Idioma EN/ES con toggle (persiste en `localStorage`).
- `styles.css`, `app.js`, `config.js` — estilos, traducciones y enlaces de checkout.
- `vercel.json` — sin build, `outputDirectory: .`, cabeceras de seguridad y caché.
- `profile-readme/` — README de perfil de GitHub (con la fila de la suite).

## Desplegar en 1 minuto

1. https://vercel.com/new → importar `EzequielLech/mcpguard-suite`.
2. Root Directory: `landing` · Framework: **Other** · Build: vacío · Output: `.`.
3. Deploy.

CLI: `cd landing && npx vercel --prod`.

## Antes de publicar el enlace de compra

Edita `config.js`:

```js
window.MCPGUARD_LINKS = {
  pro: "https://checkout... (Polar.sh o PayGate)",
  audit: "https://...",
};
```

Si están vacíos, los botones muestran "(checkout pending)" y no enlazan a nada:
es intencional para no publicar un botón roto.

## Notas de honestidad

- La demo de terminal es salida real de `mcpguard doctor` en este repo.
- No se citan PRs ni métricas no verificadas.
- No hay tracking ni envío de datos; el core es local y stdlib-only.