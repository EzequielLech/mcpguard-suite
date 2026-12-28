## Senior Python Systems & AI Agent Infrastructure Engineer (Remote)

I build local-first Python tooling for AI agents and MCP: deterministic,
zero-dependency CLIs that run offline, respect the user's machine, and keep
secrets out of git.

**Stack focus:** Python (stdlib-first), MCP servers & clients, AI agent
infrastructure, deterministic testing, cross-platform developer tools
(Windows / Linux / macOS).

---

## AI Agent Reliability Suite

Pure Python stdlib · 0 runtime dependencies · CI green on Ubuntu + Windows

| Project | What it does | Verified |
|---|---|---|
| [`quotaguard`](https://github.com/EzequielLech/quotaguard) (v0.3.0) | Deterministic tool-output compression and quota guarding for Claude Code, Codex and OpenCode, with an append-only ledger and atomic cross-platform locking | **84.6% token reduction** (4,125 → 634 tokens in demo) · **9–28 ms** hook latency · **70/70 tests** |
| [`harnesssync`](https://github.com/EzequielLech/harnesssync) (v0.1.0) | Single-source compiler: one `AGENTS.md` (+ `@include`) and one MCP source compiled to Claude Code, Codex, Cursor and OpenCode configs, with a CI drift gate (`--check`) | **44/44 tests** |
| [`agentprofiles`](https://github.com/EzequielLech/agentprofiles) (v0.1.0) | Multi-account identity switching for coding agents (work / personal / client) without VMs, with per-repo pinning (`.agentprofile`) and zero secrets in git | **45/45 tests** |
| [`mcp-oauth-doctor`](https://github.com/EzequielLech/mcp-oauth-doctor) (v0.1.0) | OAuth/token configuration diagnostics for MCP clients — expired/stale JWT detection, Entra ID `resource` trailing-slash fixes with backup, duplicate URL detection — with all secrets redacted | Diagnostics & safe auto-fix, zero network |
| [`mcpguard-suite`](https://github.com/EzequielLech/mcpguard-suite) (v0.1.0) | One CLI over the four tools above: unified commands, offline Ed25519 licenses, aggregated doctor/report. Stdlib-only, Ubuntu+Windows CI | **206 tests** (24 suite + 182 upstream) |

---

## Production Security

- **`chainguard-mcp`** — stateless MCP security boundary guard. **43/43 tests.**
- **`burncap`** — 2-phase atomic reservation ledger. **24/24 tests.**
- Licensing: offline Ed25519 (RFC 8032) verification with vendored, audited
  pure-Python primitives; known-answer vectors verified against OpenSSL.
- No secrets in repos; private signing keys are gitignored and kept offline.

> Note: earlier drafts of this profile cited specific MCP Inspector PR numbers.
> Those links were checked and do not resolve, so they were removed. Only claims
> that are verifiable in a repository or a live API are published.
