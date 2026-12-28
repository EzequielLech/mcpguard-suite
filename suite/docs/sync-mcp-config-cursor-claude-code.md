# Keep one MCP config in sync across Cursor, Claude Code, Codex and OpenCode

The problem: every editor has its own MCP config format and its own file, so a
server added in one place is missing in another, and a change to a tool's
command/env drifts silently.

`mcpguard sync` (HarnessSync) solves this with a **single source**: one
instructions file and one MCP source, compiled to every configured destination.
`--check` turns drift into a CI failure instead of a "works on my machine" bug.

---

## 1. Create the source of truth

```bash
mcpguard sync init
```

That creates the example config and instructions files if they are missing. The
config declares:

- the instructions source (e.g. `AGENTS.md`), including `@include` directives
  to inline other Markdown files (relative to the file containing the directive;
  cycles and paths escaping the repo are errors)
- the MCP source (e.g. `.mcp.source.json`) with your servers
- the destinations to compile to (Claude Code, Codex, Cursor, OpenCode)

Keep the MCP source free of literal credentials where possible; use the
client/secret store or environment injection.

## 2. Preview before writing

```bash
mcpguard sync --dry-run
```

Prints what would be written and changes nothing. Always dry-run when you are
new to a repo or touching a shared config.

## 3. Apply

```bash
mcpguard sync
```

Generated files are deterministic: the same input produces the same output, so
a second run with no changes should report no drift.

## 4. CI gate (drift = failure)

```bash
mcpguard sync --check
```

Exit code 1 and a list of stale files when generated outputs differ from the
sources. Wire it into CI (or a pre-commit hook) so a PR that changes the source
but forgets to regenerate cannot merge.

Example pipeline step:

```bash
mcpguard sync --check || exit 1
```

## 5. Validate

```bash
mcpguard sync doctor   # or: mcpguard doctor
```

`doctor` validates the config, the `@include` graph and the generated JSON/TOML,
and the aggregate `mcpguard doctor` runs every tool in the suite and prints a
table.

## 6. Practical rules

- One source, many destinations. Do not hand-edit generated files; they are
  outputs.
- Keep secrets out of the MCP source; reference them by name/env.
- If a client needs a custom command/env, model it in the source rather than
  patching the generated file.
- On Windows use PowerShell or WSL; the tool is stdlib-only and cross-platform.
- Commit the generated files if your team's clients read them directly, and let
  `--check` guarantee they match the source.

---

## Related

- Suite: https://github.com/EzequielLech/mcpguard-suite
- Live landing: https://landing-three-coral-17.vercel.app
- `mcpguard sync --help` and `mcpguard doctor` for the full surface.