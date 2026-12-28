# Directory submissions — exact blocks + eligibility (no spam)

Status: **prepared, nothing submitted.** Every block below is copy-paste ready.
Rules: one submission at a time, respect each repo's guidelines, no issues in
other repos to promote, no cold email, no social posts.

---

## A. What we actually have (eligibility check)

| Asset | Type | Fits "MCP server" lists? |
| --- | --- | --- |
| `mcpguard-suite` CLI (`mcpguard`) | stdlib CLI / tooling (stdio commands) | **Not an MCP server** — most server lists exclude it |
| `harnesssync`, `mcp-oauth-doctor`, `quotaguard`, `agentprofiles` | CLIs | Same |
| Glama / Smithery / mcp.so listings | MCP server directories | Need a **server** entry (tools exposed over MCP), not a CLI |

This matters: submitting a CLI as if it were an MCP server gets rejected or
misleads users. The correct play is (a) directories that accept developer
tools/CLIs, or (b) build a small MCP server wrapper around the suite before
listing on server directories.

---

## B. `punkpeye/awesome-mcp-servers` — read the rules first

From its `CONTRIBUTING.md` (verbatim key points):

- Scope: "This list is for servers with a public GitHub repository — something
  you install and run yourself. If your server is remote-only ... it belongs in
  awesome-remote-mcp-servers."
- **Hard requirement:** "PRs must include a backlink to your
  https://glama.ai/mcp/servers MCP server listing. It can be a backlink from
  your website or badge included in the README.md. ... Backlinks are checked
  before merging the PR."
- Format: one server per line, name linked to repo, brief description, correct
  category, alphabetical order.

**Verdict: do not open a PR today.** Two blockers: (1) it is a list of MCP
servers and we ship a CLI, not a server; (2) it requires a Glama listing
backlink, which does not exist yet. Opening it now would be a rule violation
or a near-certain close.

### If/when both conditions are true (create a Glama listing + expose an MCP server entry)

Use this exact shape (single bullet, alphabetical placement, one PR):

```
- [mcpguard-suite](https://github.com/EzequielLech/mcpguard-suite) — One CLI for MCP config sync, OAuth/token hygiene, quota guards and agent profiles across Claude Code, Cursor, Codex and OpenCode. Stdlib-only, offline Ed25519 licenses.
```

PR title:
```
Add mcpguard-suite: unified MCP sync/OAuth/quota/profiles CLI
```

PR body (fill the Glama URL before submitting — it is mandatory):
```
Adds one entry to the list.

- Repo: https://github.com/EzequielLech/mcpguard-suite
- Glama listing (required backlink): https://glama.ai/mcp/servers/<OWNER>/<REPO>
- Install: pip install mcpguard-suite && mcpguard doctor
- Tests: 206 passing (24 suite + 182 upstream); CI on Ubuntu + Windows
- License: MIT

Note: this is a developer CLI/tooling surface, not a hosted server. If this
list is servers-only, please close or redirect me to the right list.
```

Do **not** open this in every awesome list, and do not open it before the Glama
listing exists.

### How to check another `awesome-mcp-*` list in 30 seconds

```bash
# read its contributing guide + look for the category you'd fit
curl -sL https://raw.githubusercontent.com/<OWNER>/<REPO>/main/CONTRIBUTING.md | head -60
curl -sL https://raw.githubusercontent.com/<OWNER>/<REPO>/main/README.md | grep -n -iE "cli|tool|server" | head -20
```

If the list is "servers" and has no tools/CLIs category, skip it. One submission
at a time; if rejected, fix the stated reason and re-submit once.

---

## C. Web registries — exact fields to paste

> These are MCP **server** directories. Use them only if you expose the suite as
> an MCP server (or list a specific server tool). Otherwise use them as the
> "tooling" listing only if the directory explicitly accepts CLIs.

### Glama

- **Title:** mcpguard-suite
- **Short description:** One CLI for MCP config sync, OAuth/token hygiene, quota guards and agent profiles across Claude Code, Cursor, Codex and OpenCode.
- **Tags:** mcp, developer-tools, cli, python, security, mcp-config, oauth
- **URL / repository:** https://github.com/EzequielLech/mcpguard-suite
- **Install command:** `pip install mcpguard-suite` then `mcpguard doctor`
- **Health check:** `mcpguard doctor` (exit 0 = all four tools healthy)
- **Maintainers:** EzequielLech
- **Notes for the form:** stdlib-only, Python 3.10+, no runtime deps; license MIT.

### Smithery

- **Name:** mcpguard-suite
- **Description:** One CLI: MCP sync, OAuth/token hygiene, quota guards, agent profiles.
- **Tags:** mcp, developer-tools, cli, security
- **Repository:** https://github.com/EzequielLech/mcpguard-suite
- **Start command (if exposed as a server):** `python -m mcpguard doctor` (stdio)
- **Config schema:** none required for the CLI doctor
- **Install:** `pip install mcpguard-suite`

### mcp.so / similar directories

- **Title:** mcpguard-suite — one CLI for MCP sync, OAuth hygiene, quota guards and profiles
- **Description:** `mcpguard` unifies four stdlib-only Python tools for Claude Code, Cursor, Codex and OpenCode: compile MCP/instruction configs to every editor (sync), scan and safely fix OAuth/token config with redacted output (oauth), compress and ledger tool output against context budgets (quota), and manage agent profiles (profiles). `mcpguard doctor` aggregates health; Pro adds multi-env sync, team CI policies, encrypted profiles and JSON/Markdown reports, unlocked offline with an Ed25519 license.
- **Install:** `pip install mcpguard-suite` / `mcpguard doctor`
- **Repository:** https://github.com/EzequielLech/mcpguard-suite
- **Live docs/landing:** https://landing-three-coral-17.vercel.app
- **License:** MIT

---

## D. 5-minute completion checklist

- [ ] Decide: CLI-only listing (tooling lists) vs. build an MCP server wrapper (server lists). Do not misrepresent one as the other.
- [ ] If using server lists: create the Glama listing, copy the URL into the PR body (required).
- [ ] Submit **one** item, wait for the review/feedback, then repeat.
- [ ] Keep the exact bullet format (one line, link to repo, concise description).
- [ ] Update `workspace/STATUS.md` with the submission URL and outcome.
- [ ] Never: promotional issues in other repos, cold email, social posts, mass PRs.

---

## E. What I did not do

- No PR opened in `punkpeye/awesome-mcp-servers` (scope + mandatory Glama
  backlink not met).
- No account/login work on Glama, Smithery or mcp.so (requires your browser/account;
  fields are ready above).
- No claims about listings, stars, or traffic that were not verified.