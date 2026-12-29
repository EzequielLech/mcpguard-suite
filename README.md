# mcpguard-suite + SpendGuard

AI agent tooling in one workspace: **mcpguard-suite** (CLI + MCP server) and **SpendGuard** (agent spend/loop guard).

## Start here

- **SpendGuard dashboard (free):** https://web-seven-kappa-68.vercel.app/
- **SpendGuard code:** `spendguard/` in this repository
- **MCP Audit & Fix 48h — $150 USDT:** dashboard → Remediate → Book Audit
- **mcpguard-suite:** https://github.com/EzequielLech/mcpguard-suite
- **Landing (EN/ES):** https://landing-three-coral-17.vercel.app

## SpendGuard

Deterministic, local-first analyzer for AI agent spend, loops and wallet destinations. Paste an agent config or JSON event log; it applies loop, per-call/per-tool/daily cap and destination/chain allowlist rules and returns exposure, risk, a policy diff and a safe policy.

- **Free:** browser dashboard, unlimited local scans, 3 samples, no account/card/server.
- **Pro — $49 one-time:** offline CLI + engine + source archive, unlimited scans, offline Ed25519 license. The browser dashboard stays free.
- **Audit — $150 one-time:** MCP Audit & Fix 48h. Send your repo/URL or config bundle; get a written report with findings, severity, deterministic fixes and one follow-up within 48h of scope confirmation.
- **Payment:** USDT (Solana SPL) to a public address shown in the dashboard; manual on-chain verification; open the confirmation issue with your tx hash and sender wallet. Refund policy is in the checkout panel. No hosted checkout URL is configured yet — this is the manual invoice/confirmation flow.

### Quick start

```bash
cd spendguard
python cli.py analyze fixtures/loop_infinite.json --format markdown
```

Try the 8-transfer loop, the near-cap API burst, or the non-allowlisted destination in the dashboard. The engine is stdlib-only (Python 3.10+); the browser runs the same rules locally.

### What it catches / does not do

Catches: repeated tool calls (3+ in 60s), per-call/per-tool/daily cap overruns, non-allowlisted destinations/chains, near-cap and blocked exposure.

Does not: sign transactions, move funds, replace wallet approvals, guarantee profitability, or see payments executed outside the logged path.

## mcpguard-suite

One CLI and MCP server for MCP config sync, OAuth/token hygiene, quota/context guards and agent profiles across **Claude Code, Cursor, Codex and OpenCode**.

- Free core: stdlib-only Python 3.10+, no account/telemetry; `mcpguard sync|oauth|quota|profiles|doctor`.
- Pro/Team ($19, one-time): JSON/MD reports, team policy CI gate, offline Ed25519 license.
- MCP server: `mcpguard serve` / `mcpguard-mcp`, JSON-RPC 2.0 over stdio, 5 tools: `mcpguard_doctor`, `oauth_scan`, `sync_check`, `quota_report`, `pro_status`.
- Quick start: `cd suite && python -m mcpguard doctor` (or `pip install mcpguard-suite` when published, then `mcpguard-mcp`).

## Tests

```bash
cd spendguard && python -m pytest tests -q     # 15 passed
cd suite && python -m pytest tests -q          # 42 passed
cd suite/packages/harnesssync && python -m pytest tests -q   # 44
cd suite/packages/mcp_oauth_doctor && python -m pytest tests -q  # 23
cd suite/packages/quotaguard && python -m pytest tests -q       # 70
cd suite/packages/agentprofiles && python -m pytest tests -q    # 45
```

Suite + upstream: **224/224**. SpendGuard: **15/15**. Core is stdlib-only; the MCP server is stdlib-only.

## Docs / directories

- SEO guides (EN): `spendguard/web/docs/prevent-ai-agent-infinite-loop-spend.md` and `.html`; `spendguard/web/docs/usdt-spend-cap-for-web3-ai-agents.md` and `.html`.
- Suite guides: `suite/docs/fix-mcp-oauth-errors.md`, `suite/docs/sync-mcp-config-cursor-claude-code.md`, `suite/docs/prevent-mcp-context-quota-overflow.md`.
- Directory blocks/eligibility: `workspace/DIRECTORY_SUBMISSIONS.md`.
- Channel audit: `workspace/SALES_CHANNEL_AUDIT.md`.

## Status

Public repo, clean tree, no secrets in tracked files; private signing keys stay in `billing/keys/` (gitignored). The PyPI publish and any hosted checkout URL are manual steps (tokens/accounts); nothing here claims they are live. See `workspace/STATUS.md` for the latest run/verification log.