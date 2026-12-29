## Senior Python Systems & AI Agent Infrastructure Engineer (Remote)

I build local-first Python tooling for AI agents and MCP: deterministic, zero-dependency CLIs and dashboards that run offline, respect the user's machine, and keep secrets out of git.

**Stack focus:** Python (stdlib-first), MCP servers & clients, AI agent infrastructure, deterministic testing, cross-platform developer tools (Windows / Linux / macOS).

---

## SpendGuard — agent spend & loop guard (start here)

**Free dashboard:** https://web-seven-kappa-68.vercel.app/

Paste an agent config or event log. SpendGuard detects loops (3+ repeats/60s), per-call/per-tool/daily cap breaches, and non-allowlisted destinations/chains. It returns exposure, risk, a policy diff and a safe policy. No account, no telemetry, no server.

| Plan | What you get | Price |
| --- | --- | --- |
| Free | Browser dashboard, unlimited local scans, 3 samples | $0 |
| Pro | Offline CLI + engine + source archive, offline Ed25519 license; the dashboard stays free | $49 one-time USDT |
| Audit | MCP Audit & Fix 48h: done-for-you review, written report + one follow-up within 48h of scope confirmation | $150 one-time USDT |

- Pay USDT (Solana SPL) to a public address; manual on-chain verification; open the confirmation issue with tx hash/sender wallet; refund policy in the checkout.
- Docs: [prevent infinite-loop spend](https://github.com/EzequielLech/mcpguard-suite/blob/main/spendguard/web/docs/prevent-ai-agent-infinite-loop-spend.md) · [USDT spend cap](https://github.com/EzequielLech/mcpguard-suite/blob/main/spendguard/web/docs/usdt-spend-cap-for-web3-ai-agents.md)
- Code: `spendguard/` in `mcpguard-suite`; 15 tests.

**MCP Audit & Fix 48h — $150 USDT:** [Book it](https://web-seven-kappa-68.vercel.app/#view-remediate). Send your repo/URL or config bundle; get findings, severity, deterministic fixes, and one follow-up within 48h of scope confirmation.

---

### Try the suite

- **mcpguard-suite (monorepo + PyPI package):** https://github.com/EzequielLech/mcpguard-suite
- **Live landing (EN/ES):** https://landing-three-coral-17.vercel.app
- **One CLI, four tools:** `mcpguard sync` · `mcpguard oauth` · `mcpguard quota` · `mcpguard profiles`
- **Docs / fix guides:** https://github.com/EzequielLech/mcpguard-suite/tree/main/suite/docs

```bash
pip install mcpguard-suite   # when published
mcpguard doctor
```

Free core is stdlib-only (Python 3.10+), no account, no telemetry. Pro/Team (multi-env sync, team CI policies, encrypted profiles, JSON/MD reports) is an offline Ed25519 license — no phone-home.

Need a specific setup fixed? **MCP Audit & Fix 48h** — see the pricing section on the landing page.

---

## AI Agent Reliability Suite

Pure Python stdlib · 0 runtime dependencies · CI green on Ubuntu + Windows

| Project | What it does | Verified |
| --- | --- | --- |
| [`SpendGuard`](https://github.com/EzequielLech/mcpguard-suite/tree/main/spendguard) (v0.1.0) | Deterministic agent spend/loop guard: free browser dashboard, offline CLI/source pack, 48h audit; caps, loops, allowlists, policy diff | **15/15 tests** · Python/Node parity on 3 fixtures |
| [`mcpguard-suite`](https://github.com/EzequielLech/mcpguard-suite) (v0.1.0) | One CLI over the four tools below: unified commands, offline Ed25519 licenses, aggregated `doctor`/`report`, 5-tool MCP server | **224/224 tests** (42 suite + 182 upstream) |
| [`quotaguard`](https://github.com/EzequielLech/quotaguard) (v0.3.0) | Deterministic tool-output compression and quota guarding for Claude Code, Codex and OpenCode, with an append-only ledger and atomic cross-platform locking | **84.6% token reduction** (4,125 → 634 tokens in demo) · **9–28 ms** hook latency · **70/70 tests** |
| [`harnesssync`](https://github.com/EzequielLech/harnesssync) (v0.1.0) | Single-source compiler: one `AGENTS.md` (+ `@include`) and one MCP source compiled to Claude Code, Codex, Cursor and OpenCode configs, with a CI drift gate (`--check`) | **44/44 tests** |
| [`agentprofiles`](https://github.com/EzequielLech/agentprofiles) (v0.1.0) | Multi-account identity switching for coding agents (work / personal / client) without VMs, with per-repo pinning (`.agentprofile`) and zero secrets in git | **45/45 tests** |
| [`mcp-oauth-doctor`](https://github.com/EzequielLech/mcp-oauth-doctor) (v0.1.0) | OAuth/token configuration diagnostics for MCP clients — expired/stale JWT detection, Entra ID `resource` trailing-slash fixes with backup, duplicate URL detection — with all secrets redacted | Diagnostics & safe auto-fix, zero network · **23/23 tests** |

Test counts above are the suites as they run in the repo (`pytest`), not estimates.

---

## Production Security

- **`chainguard-mcp`** — stateless MCP security boundary guard. **43/43 tests.**
- **`burncap`** — 2-phase atomic reservation ledger. **24/24 tests.**
- Licensing: offline Ed25519 (RFC 8032) verification with vendored, audited pure-Python primitives; known-answer vectors verified against OpenSSL.
- No secrets in repos; private signing keys are gitignored and kept offline.
- Free core is local-only: no telemetry, no account, no phone-home.

> Note: earlier drafts of this profile cited specific MCP Inspector PR numbers. Those links were checked and do not resolve, so they were removed. Only claims that are verifiable in a repository or a live API are published.