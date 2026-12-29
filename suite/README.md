# mcpguard-suite

One CLI for MCP config sync, OAuth/token hygiene, quota/context guards and agent
profiles across **Claude Code, Cursor, Codex and OpenCode**.

## SpendGuard (separate product in this repo)

SpendGuard is a deterministic agent spend/loop guard with a free browser dashboard, an offline CLI/source pack ($49), and a done-for-you 48h audit ($150). It is **not** an MCP server; the suite's `mcpguard serve` is the MCP server.

- Dashboard: https://web-seven-kappa-68.vercel.app/
- Code: `spendguard/` (engine, CLI, 3 fixtures, 15 tests)
- Loop guide: https://web-seven-kappa-68.vercel.app/docs/prevent-ai-agent-infinite-loop-spend.html
- USDT cap guide: https://web-seven-kappa-68.vercel.app/docs/usdt-spend-cap-for-web3-ai-agents.html
- Payment/manual flow: dashboard → Remediate → checkout (USDT Solana SPL, tx hash confirmation, refund policy)

```
mcpguard sync       compile one AGENTS.md + MCP source into every editor config   (HarnessSync)
mcpguard oauth      scan/fix MCP OAuth + token config, redacted output             (MCP OAuth Doctor)
mcpguard quota      compress/log tool output, token ledger, context guards        (QuotaGuard)
mcpguard profiles   create/switch/pin agent profiles, duplicate checks            (AgentProfiles)
mcpguard doctor     run every tool's doctor and summarize
mcpguard report     aggregated JSON/Markdown report (Pro)
mcpguard team       init/check team policy (Pro, CI gate)
mcpguard license    inspect/verify/mint licenses (mint is vendor-only)
```

Free core: stdlib-only Python 3.10+, Windows PowerShell + Linux/WSL, no account,
no telemetry. Pro/Team ($19, one-time): JSON/MD reports + team policy CI gate
(`mcpguard team init|check`, non-zero exit) — unlocked offline with an Ed25519
license (`MCPG1.…`), no phone-home. Roadmap, not sold: multi-env sync, encrypted
profile export/import, advanced quota rules.

## Quick start

```bash
pip install mcpguard-suite      # when published to PyPI
mcpguard doctor

# or from this checkout (no install needed)
python -m mcpguard doctor
```

First run:

```bash
mcpguard sync init
mcpguard sync --dry-run
mcpguard oauth scan
mcpguard quota snippet
```

## Layout

```
suite/
  mcpguard/             unified CLI, entitlements, license (Ed25519), report
  mcpguard/vendor/      vendored pure25519 (MIT) — see NOTICE.txt
  packages/             the four upstream tools, unmodified (see UPSTREAM.md)
  tests/                suite integration + license KAT
landing/                static landing (EN/ES) for Vercel Free
billing/                PayGate client, license issuance, keys (private gitignored)
workspace/              audits, status, growth checklist (not part of the package)
```

## Guides (search-intent, English)

Short, practical fix-guides linked from the CLI docs:

- [Fix MCP OAuth errors without leaking secrets](suite/docs/fix-mcp-oauth-errors.md) — diagnose/token repair with redacted output.
- [Keep one MCP config in sync across Cursor, Claude Code, Codex and OpenCode](suite/docs/sync-mcp-config-cursor-claude-code.md) — single-source compile + CI drift gate.
- [Prevent MCP context/quota overflow in agent sessions](suite/docs/prevent-mcp-context-quota-overflow.md) — compression, ledger and budgets.

Search intents these target: `mcp config sync`, `claude code cursor codex mcp`,
`mcp oauth token error`, `mcp oauth diagnostics`, `ai agent context quota guard`,
`model context protocol cli`.

## MCP server (stdio, JSON-RPC 2.0, stdlib-only)

The suite is also a real MCP server: `mcpguard serve` (or the
`mcpguard-mcp` console script). It speaks JSON-RPC 2.0 over stdio
(protocol 2024-11-05), keeps stdout pure JSON (logs go to stderr), and exposes
five tools built on the same code as the CLI:

| Tool | Returns |
| --- | --- |
| `mcpguard_doctor` | Full aggregate diagnostic as structured JSON |
| `oauth_scan` | OAuth/token findings, secrets redacted |
| `sync_check` | Drift detection across Cursor/Claude Code/Codex/OpenCode |
| `quota_report` | Ledger aggregation: tokens, savings, daily status |
| `pro_status` | Offline Ed25519 license state + purchase/docs URLs |

Client config (Claude Code / Cursor / MCP clients):

```json
{
  "mcpServers": {
    "mcpguard": { "command": "mcpguard-mcp", "args": [] }
  }
}
```

Useful methods: `initialize`, `tools/list`, `tools/call`, `ping`. Unknown tool
or method → `-32602`/`-32601`; malformed JSON → `-32700`. Protocol tests live
in `tests/test_mcp_server.py` (real stdio subprocess, 11 tests).

## Tests

```bash
python -m pytest tests -q                       # suite
python -m pytest packages/*/tests -q            # upstream tool suites
```

All four upstream suites are stdlib-only and green (44 + 23 + 70 + 45 tests),
plus the suite's license/CLI tests (42), including an Ed25519 known-answer vector
generated with OpenSSL. Suite + upstream: **224/224**.

## Security

* No secrets in the repo: private signing key lives in `billing/keys/` and is
  gitignored.
* `mcpguard oauth` scans config files but never prints secret values; it redacts.
* License verification is offline and uses a compiled-in public key.
* Ed25519 is implemented by vendored, audited pure-Python code
  (`pure25519`, MIT), not by hand-rolled arithmetic.

## License

MIT for the code. The vendor signing key is not distributed.

## Publishing

See `UPSTREAM.md` for per-package PyPI metadata and `workspace/AUDIT_FINAL.md`
for the pre-release checklist. GitHub Actions runs the full matrix (Ubuntu +
Windows, Python 3.10/3.12) on every push.