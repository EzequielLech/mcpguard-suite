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

- No PR opened in `punkpeye/awesome-mcp-servers` (Glama backlink not yet available).
- No account/login work on Glama, Smithery or mcp.so (requires your browser/account;
  fields are ready above).
- No claims about listings, stars, or traffic that were not verified.