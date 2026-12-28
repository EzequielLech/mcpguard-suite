# Growth checklist — exact copy/paste package (no spam)

Rules followed: **no LinkedIn, no X/Twitter, no Reddit, no Discord, no Telegram,
no Bluesky, no cold email**. Only places where developers actively search for
tools, plus legitimate directory submissions and the maintainer's own profile.
Everything here is copy-paste ready; placeholders in `<...>` need your values.

---

## 1. PyPI (when you publish)

Package name: `mcpguard-suite` (CLI: `mcpguard`).

**Summary (one line, ≤ ~120 chars):**
```
One CLI for MCP config sync, OAuth/token hygiene, quota guards and agent profiles.
```

**Description intro (top of README, for search indexing):**
```
mcpguard-suite fixes the real MCP ops pain: broken configs across Cursor, Claude
Code, Codex and OpenCode; OAuth tokens leaking into configs; context windows
blown by tool output; and agent profile sprawl.

Install: pip install mcpguard-suite
```

**Keywords/tags:** `mcp`, `model-context-protocol`, `claude-code`, `cursor`,
`codex`, `opencode`, `oauth`, `developer-tools`, `cli`, `python`, `stdlib`,
`security`, `llm-agents`

**Classifiers:** Python :: 3.10, 3.11, 3.12, 3.13; OS Independent; Operating System
:: Microsoft :: Windows; OS :: POSIX; License :: OSI Approved :: MIT;
Environment :: Console; Topic :: Developer Tools; Topic :: Terminals

**Upload (manual, needs a PyPI API token — never commit it):**
```bash
cd suite
python -m pip install --upgrade build twine
python -m build
twine check dist/*
twine upload dist/*          # prompts for __token__ and your PyPI token
```

**Verify after upload:**
```bash
pip install mcpguard-suite==0.1.0
mcpguard --version
mcpguard doctor
```

**Search-intent keywords to mention in the README (real user queries):**
`mcp oauth token error`, `sync mcp config cursor claude code`, `fix mcp config
json`, `codex mcp config`, `opencode mcp`, `claude code mcp debug`, `token
expired oauth mcp`, `reduce context tokens cli`.

---

## 2. Awesome MCP Servers (legit PR, following their CONTRIBUTING)

Only if the entry passes their rules (one line, correct format, no duplicate).
Create a **single** PR adding one bullet, not a burst.

**Branch/commit message:** `Add mcpguard-suite: MCP sync/OAuth/quota/profiles CLI`

**Bullet to insert** (in the appropriate category, e.g. "Servers" or "Tools"):
```
- [mcpguard-suite](https://github.com/EzequielLech/mcpguard-suite) — One CLI for MCP config sync, OAuth/token hygiene, quota guards and agent profiles across Claude Code, Cursor, Codex and OpenCode. Stdlib-only, offline Ed25519 licenses.
```

**PR title:**
```
Add mcpguard-suite: unified MCP sync/OAuth/quota/profiles CLI
```

**PR body:**
```
Adds one tool to the list.

- Repo: https://github.com/EzequielLech/mcpguard-suite
- Install: pip install mcpguard-suite
- Verify: mcpguard doctor (aggregates four tools)
- Tests: 206 passing (24 suite + 182 upstream), CI on Ubuntu + Windows
- License: MIT

It is a client/tooling CLI (stdio), not a server that hosts a service. If this
category is server-only, please point me to the right list or close as not
applicable.
```

Note: do **not** open similar PRs in every awesome list at once. One at a time,
with maintainer feedback incorporated.

---

## 3. Directory listings

### Smithery
- Submit the repo; use `suite/directory/smithery.yaml`.
- Listing name: `mcpguard-suite`
- Description: "One CLI: MCP sync, OAuth/token hygiene, quota guards, agent profiles."
- Tags: mcp, developer-tools, cli, security, automation

### Glama
- Import from GitHub: `EzequielLech/mcpguard-suite`
- Use `suite/directory/glama.json` (maintainers + repository).
- Server description: see `suite/directory/README.md`.

### mcp.so / mcp directories
Use the listing text in `suite/directory/README.md` (title, description, install,
repository, license). Fill `homePage` with the Vercel URL.

### GitHub topics (repo settings, comma-separated)
```
mcp, model-context-protocol, claude-code, cursor, codex, opencode, oauth, developer-tools, cli, python, stdlib, security, llm-agents, mcp-server
```

---

## 4. GitHub profile README (already updated)

File: `landing/profile-readme/README.md`

It now includes:
- a row for `mcpguard-suite` with the real test count (206),
- a "Production Security" section (Ed25519 KAT vs OpenSSL, no secrets in repos),
- a corrected note that unverified PR links were removed.

**Optional manual edit:** set the profile README links to your final GitHub URL
and Vercel URL, then commit to the `profile-readme` repo / your profile repo.

---

## 5. Launch order (one at a time, measure, then repeat)

1. Publish to PyPI (manual) → verify clean install in a fresh venv.
2. Push/pin the GitHub repo with topics + description:
   "One CLI for MCP sync, OAuth hygiene, quota guards and agent profiles."
3. Submit to Smithery + Glama + mcp.so (one per directory, not a burst).
4. Open the single Awesome MCP Servers PR.
5. Update the profile README only after the repo is live.

Do not: post the same blurb in multiple communities same day, message individuals,
or open issues in other repos to promote. If a directory rejects the entry, fix
the stated reason and re-submit once.

---

## 6. Pre-publish checklist

- [ ] `python -m build` + `twine check dist/*` clean
- [ ] Fresh venv: `pip install dist/*.whl` → `mcpguard --version`, `mcpguard doctor`
- [ ] No `billing/keys/private_seed.hex` in `git ls-files`
- [ ] No `BEGIN *PRIVATE KEY` / tokens in tracked files
- [ ] Landing checkout links set (`landing/config.js` or `app.js` links)
- [ ] `workspace/AUDIT_FINAL.md` updated with the upload result