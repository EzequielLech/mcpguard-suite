# SpendGuard Pro bundle — $49 USDT (one-time)

## What is included

1. **mcpguard-suite Pro license** (offline Ed25519) with features `reports` and `team_policy`:
   - `mcpguard report --format json|markdown`
   - `mcpguard team init` / `mcpguard team check` (CI gate; non-zero exit on violation)
2. **SpendGuard Self-Host Bundle:**
   - `../engine.py`
   - `../web/` dashboard (`index.html`, `app.js`, `styles.css`, `analyzer.js`, `config.js`, `fixtures/`)
   - `../fixtures/` with the 3 sample inputs (`loop_infinite.json`, `risky_cap.json`, `invalid_destination.json`)
   - `templates/` with 3 engine-generated safe-policy JSON files
3. No subscription, no account, no telemetry. The free browser dashboard stays free.

## Templates

The files in `templates/` are recommended safe policies produced by the tested engine for the three fixtures. They are starting points for the executor, not automatic enforcement: attach them to your agent/harness and keep runtime caps, allowlists and kill switches in the execution path.

## Delivery

After on-chain verification, the maintainer sends the license and the bundle contents/links in the confirmation issue. This file is the contents list.

## Verify

```bash
mcpguard license verify <LICENSE>
mcpguard report --format json          # with MCPG_LICENSE_FILE set
mcpguard team check --config .        # with MCPG_LICENSE_FILE set
```

Without a valid Pro license, `report` and `team check` are blocked (free tier).

## Not included

Signing/broadcasting transactions, account, hosted checkout, telemetry. SpendGuard is not an MCP server; the `mcpguard-suite` MCP server is separate.
