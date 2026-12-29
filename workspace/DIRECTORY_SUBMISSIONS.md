# Directory submissions — exact blocks + eligibility (no spam)

Status: **prepared, nothing submitted.** Every block is copy-paste ready.
Rules: one submission at a time, respect each repo's guidelines, no issues in
other repos to promote, no cold email, no social posts.

---

## A. What we have now (eligibility check)

| Asset | Type | Fits "MCP server" lists? |
| --- | --- | --- |
| `mcpguard serve` / `mcpguard-mcp` | **Real MCP server** (JSON-RPC 2.0 over stdio, protocol 2024-11-05) with 5 tools | **Yes** — this is the listing entry point |
| `mcpguard` CLI | stdlib CLI (sync/oauth/quota/profiles) | Yes for CLI/tooling lists; also the install path |
| Glama / Smithery / mcp.so listings | MCP server directories | Now applicable: server + stdio + PyPI package |
| awesome-mcp-sensors | List of MCP servers (repo + install) | Applicable, **but requires a Glama backlink** |

Transport/command for every directory: `mcpguard-mcp` (console script) or
`python -m mcpguard.mcp_server`; package `mcpguard-suite` (PyPI); transport
`stdio`; license MIT; Python 3.10+.

---

## B. `punkpeye/awesome-mcp-servers` — rules (verbatim key points)

From its `CONTRIBUTING.md`:

- Scope: "This list is for servers with a public GitHub repository — something
  you install and run yourself. If your server is remote-only ... it belongs in
  awesome-remote-mcp-servers."
- **Hard requirement:** "PRs must include a backlink to your
  https://glama.ai/mcp/servers MCP server listing. It can be a backlink from
  your website or badge included in the README.md. ... Backlinks are checked
  before merging the PR."
- Format: one line per server, name linked to repo, short description, correct
  category, alphabetical order.

**Verdict: in scope now (it is a real MCP server), but still do not open the PR
until the Glama listing exists** — the backlink is mandatory and checked.

Draft (single bullet, alphabetical placement, one PR):

```
- [mcpguard-suite](https://github.com/EzequielLech/mcpguard-suite) — Stdlib-only MCP server (JSON-RPC 2.0 over stdio) exposing doctor, OAuth scan, sync drift check, quota report and license status tools across Claude Code, Cursor, Codex and OpenCode.
```

PR title:
```
Add mcpguard-suite: stdlib-only MCP server for MCP sync/OAuth/quota/profiles
```

PR body:
```
Adds one entry to the list.

- Repo: https://github.com/EzequielLech/mcpguard-suite
- Glama listing (required backlink): https://glama.ai/mcp/servers/<OWNER>/<REPO>
- Start command: mcpguard-mcp (installed by: pip install mcpguard-suite)
- Tools: mcpguard_doctor, oauth_scan, sync_check, quota_report, pro_status
- Tests: 35 passing (11 real stdio JSON-RPC protocol tests + 24 suite tests)
- License: MIT

Note: this server is stdlib-only and runs locally over stdio; no hosted
endpoint. If this list expects remote servers, please close or redirect me.
```

Do **not** open it in every awesome list, and do not open it before the Glama
listing exists.

### How to check another `awesome-mcp-*` list in 30 seconds

```bash
curl -sL https://raw.githubusercontent.com/<OWNER>/<REPO>/main/CONTRIBUTING.md | head -60
curl -sL https://raw.githubusercontent.com/<OWNER>/<REPO>/main/README.md | grep -n -iE "cli|tool|server" | head -20
```

If the list is servers-only and has no tools/CLIs category, skip it. One
submission at a time; if rejected, fix the stated reason and re-submit once.

---

## C. Web registries — exact fields to paste

### Glama

- **Title:** mcpguard-suite
- **Description:** Stdlib-only MCP server (JSON-RPC 2.0 over stdio) with 5 tools: doctor, OAuth scan (redacted), sync drift check, quota report, Pro/license status. Config sync for Cursor, Claude Code, Codex and OpenCode.
- **Tags:** mcp, mcp-server, python, developer-tools, security, oauth, mcp-config
- **Repository:** https://github.com/EzequielLech/mcpguard-suite
- **Start command:** `mcpguard-mcp`
- **Install command:** `pip install mcpguard-suite`
- **Transport:** stdio
- **Health check:** send `initialize`, then `tools/list` (expect 5 tools)
- **Maintainer:** EzequielLech
- **Notes:** no dependencies, no telemetry, no network; license MIT. License for Pro features is offline Ed25519.

### Smithery

- **Name:** mcpguard-suite
- **Description:** Stdlib-only MCP server: MCP sync, OAuth scan, sync drift check, quota report, license status.
- **Tags:** mcp, mcp-server, python, developer-tools, security
- **Repository:** https://github.com/EzequielLech/mcpguard-suite
- **Start command:** `mcpguard-mcp`
- **Package:** `mcpguard-suite` (PyPI)
- **Transport:** stdio
- **Config schema:** none required (reads local configs; no credentials needed)
- **Install:** `pip install mcpguard-suite`

### mcp.so / similar directories

- **Title:** mcpguard-suite — stdlib-only MCP server for MCP sync, OAuth, quota and profiles
- **Description:** `mcpguard-mcp` exposes five tools over JSON-RPC 2.0/stdio: `mcpguard_doctor` (aggregate diagnostic), `oauth_scan` (redacted OAuth/token findings), `sync_check` (drift across Cursor/Claude Code/Codex/OpenCode), `quota_report` (ledger/context budget), `pro_status` (offline Ed25519 license state + purchase URL). Built on the same code as the `mcpguard` CLI; zero dependencies.
- **Start command:** `mcpguard-mcp`
- **Install:** `pip install mcpguard-suite`
- **Repository:** https://github.com/EzequielLech/mcpguard-suite
- **Live docs/landing:** https://landing-three-coral-17.vercel.app
- **License:** MIT

---

## D. 5-minute completion checklist

- [ ] Create the Glama listing and copy its URL (required for the awesome PR).
- [ ] Submit **one** item, wait for feedback, then repeat.
- [ ] Keep the exact bullet format (one line, repo link, concise description).
- [ ] Update `workspace/STATUS.md` with the submission URL and outcome.
- [ ] Never: promotional issues in other repos, cold email, social posts, mass PRs.

---

## E. What I did not do

- No PR opened in `punkpeye/awesome-mcp-sensors` (Glama backlink not yet available).
- No account/login work on Glama, Smithery or mcp.so (requires your browser/account;
  fields are ready above).
- No claims about listings, stars, or traffic that were not verified.

---

## F. SpendGuard — exact listing ficha (web/CLI, NOT an MCP server)

**Eligibility first:** SpendGuard is a browser dashboard + CLI. It is not an MCP server. Glama, Smithery and mcp.so "MCP Server" listings require a server (stdio/HTTP). Do not submit SpendGuard as an MCP server. Use the AI-product/CLI catalogs below for SpendGuard; use the `mcpguard-suite` MCP server for Glama/Smithery/mcp.so server listings. The PyPI name `spendguard` is already taken by another project (HTTP 200); `mcpguard-suite` is 404 on PyPI (not published). Do not publish under `spendguard` without a distinct name.

### SpendGuard ficha (copy/paste)

- **Title:** SpendGuard — agent spend & loop guard
- **1-line pitch:** Deterministic, local-first analyzer for AI agent spend, loops and wallet destinations; free browser dashboard, $49 offline CLI/source pack, $150 48h audit.
- **Tags:** ai-agent-security, spend-limit, loop-guard, solana, usdt, cli, developer-tools
- **Live Demo URL:** https://web-seven-kappa-68.vercel.app/
- **Repo URL:** https://github.com/EzequielLech/mcpguard-suite (code in `spendguard/`)
- **Install command:** `cd spendguard && python cli.py analyze fixtures/loop_infinite.json --format markdown` (Python 3.10+, stdlib-only; no PyPI package published yet)
- **Pricing/payment:** $0 browser / $49 Pro / $150 audit; USDT (Solana SPL), manual on-chain verification, confirmation issue with tx hash, refund policy in checkout.
- **What it does:** 3+ repeats/60s loop detection, per-call/per-tool/daily caps, destination/chain allowlists, exposure/risk, policy diff, safe policy, CLI command, kill-switch recommendation.
- **What it does not do:** sign/broadcast transactions, move funds, replace wallet approvals, guarantee profitability, or see off-log execution. It is not an MCP server.
- **Eligibility:** AI-tool/CLI catalogs: yes. MCP server directories: no.

### Where each directory actually stands (checked 2026-12-29)

| Directory | Accepts SpendGuard? | Why / exact action |
| --- | --- | --- |
| Glama | **No** as MCP server | MCP servers/connectors only; auto-indexes from GitHub. The suite is the MCP server. |
| Smithery | **No** | Publish/CLI/accounts shut down 2026-10-31; directory is curated by Arcade, no self-publish. |
| mcp.so | Paid form accepts AI product/CLI; free issue route is MCP-only | Form $69 Standard / $99 Launch (one-time). $0 rule: skip or use a free AI-tool catalog. The `chatmcp/mcpso` issue #1 is an open MCP-server intake. |
| awesome-ai-agents | **Yes, high bar** | `Agent Security & Guardrails`; PR only, README + `data/agents.json`, self-submission disclosure, "notable" bar. 0-star/new single-maintainer is a low-priority submission. |
| awesome-ai-agent-tools | **Yes, good fit** | `tools/catalog.json` CLI utilities; add entry, update category count, run validator. Free. |
| awesome-mcp-sensors | **No** (servers only) | Suite only; requires a Glama backlink/score. |
| Official MCP Registry | **No** (not a server) | Suite after a PyPI/npm package + `mcp-publisher`; free but requires package ownership. |
| PyPI | Name conflict | `spendguard` exists (other project); `mcpguard-suite` is 404. Use a distinct name or publish the suite. |

### G. 3–4 links to paste today (5 min each)

1. **best fit — `Anil-matcha/awesome-ai-agent-tools` → Tools catalog**
   https://github.com/Anil-matcha/awesome-ai-agent-tools
   Add to `tools/catalog.json` (copy the field names from an existing tool; current entries use `install`, not `installCommand`) and bump the `AI Coding CLIs` count from 14 to 15. Entry:
   ```json
   {
     "id": "spendguard",
     "name": "SpendGuard",
     "category": "AI Coding CLIs",
     "description": "Deterministic local-first analyzer for AI agent spend, loops and wallet destinations; free dashboard, $49 CLI/source pack, $150 48h audit.",
     "url": "https://github.com/EzequielLech/mcpguard-suite",
     "stars": 0,
     "crossPlatform": true,
     "install": "cd spendguard && python cli.py analyze fixtures/loop_infinite.json --format markdown"
   }
   ```
   Validate with `node scripts/validate-catalogs.js`; open one PR with only this entry. Self-submission: disclose that you maintain it.

2. **high bar — `Awesome-llms-labs/awesome-ai-agents` → Agent Security & Guardrails**
   https://github.com/Awesome-llms-labs/awesome-ai-agents
   Add one README line and the matching `data/agents.json` object, then PR. README line:
   ```md
   - [SpendGuard](https://github.com/EzequielLech/mcpguard-suite) - `OSS` Deterministic, local-first analyzer for AI agent spend, loops and wallet destinations; free dashboard, $49 CLI/source pack, $150 48h audit.
   ```
   JSON:
   ```json
   {
     "id": "spendguard",
     "name": "SpendGuard",
     "url": "https://github.com/EzequielLech/mcpguard-suite",
     "github": "EzequielLech/mcpguard-suite",
     "license": "MIT",
     "status": "active",
     "categories": ["security"],
     "description": "Deterministic, local-first analyzer for AI agent spend, loops and wallet destinations; free dashboard, $49 CLI/source pack, $150 48h audit."
   }
   ```
   Run `npx awesome-lint`; disclose self-submission in the PR. Expect the "notable" bar to be the risk (0 stars/new); this is a second attempt, not the first.

3. **suite, not SpendGuard — Glama**
   https://glama.ai/mcp/servers → **Add Server** → `https://github.com/EzequielLech/mcpguard-suite`
   The suite is a real stdlib MCP server (5 tools, stdio). Claim it with the GitHub account that owns the repo. Free. This listing is the required backlink for the awesome-mcp-sensors PR.

4. **suite, not SpendGuard — `punkpeye/awesome-mcp-sensors` (after Glama exists)**
   https://github.com/punkpeye/awesome-mcp-sensors
   One-line bullet (replace the Glama URL with the real listing):
   ```md
   - [mcpguard-suite](https://github.com/EzequielLech/mcpguard-suite) — Stdlib-only MCP server (JSON-RPC 2.0 over stdio) exposing doctor, OAuth scan, sync drift check, quota report and license status tools across Claude Code, Cursor, Codex and OpenCode.
   ```
   The list requires a Glama backlink/score; do not open the PR until the Glama listing exists. One PR, one entry.

**Do not spend money if $0 is strict:** mcp.so is $69/$99; Smithery and PulseMCP have no self-publish (Smithery shut down, PulseMCP paused). Glama and the awesome lists are free.

### H. Update log for this section

- Added SpendGuard ficha and the eligibility matrix; corrected the prior assumption that SpendGuard belongs in MCP server directories.
- Verified: Glama FAQ (servers/connectors), Smithery shutdown/pivot, mcp.so submit page ($69/$99, AI product/CLI), awesome-ai-agents CONTRIBUTING (PR + data + notable bar), awesome-ai-agent-tools contributing/catalog (CLI tools, `install` field), PyPI (`spendguard` 200 / `mcpguard-suite` 404).
- No submissions made; these are copy-paste blocks for the user.