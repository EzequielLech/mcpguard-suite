# Directory metadata for MCP listings

These files are the minimum metadata that directory bots/readers look for. They
are static and contain no secrets. Fill in `repository` and `homepage` with the
final GitHub URL and the Vercel URL before submitting.

## smithery.yaml

```yaml
startCommand:
  type: stdio
  commandSyntax: python -m mcpguard doctor
  commandFunction: |-
    (config) => "python -m mcpguard doctor"
configSchema:
  type: object
  properties: {}
exampleConfig: {}
```

## server.json (MCP Registry / Glama style)

```json
{
  "name": "EzequielLech/mcpguard-suite",
  "description": "One CLI for MCP config sync, OAuth/token hygiene, quota guards and agent profiles across Claude Code, Cursor, Codex and OpenCode.",
  "version": "0.1.0",
  "packages": [
    {
      "registryType": "pypi",
      "identifier": "mcpguard-suite",
      "version": "0.1.0",
      "runtimeHint": "python",
      "transport": { "type": "stdio" }
    }
  ],
  "repository": "https://github.com/EzequielLech/mcpguard-suite",
  "license": "MIT",
  "keywords": ["mcp", "model-context-protocol", "claude-code", "cursor", "codex", "opencode", "oauth", "developer-tools"],
  "homePage": "https://example.vercel.app"
}
```

## glama.json

```json
{
  "maintainers": ["EzequielLech"],
  "repository": "https://github.com/EzequielLech/mcpguard-suite",
  "description": "One CLI for MCP config sync, OAuth/token hygiene, quota guards and agent profiles."
}
```

## mcp.so / directory listing text (copy-paste)

**Title:** mcpguard-suite — one CLI for MCP sync, OAuth hygiene, quota guards and profiles

**Description:**
`mcpguard` unifies four stdlib-only Python tools for Claude Code, Cursor, Codex
and OpenCode: compile MCP/instruction configs to every editor (sync), scan and
safely fix OAuth/token config with redacted output (oauth), compress and ledger
tool output against context budgets (quota), and manage agent profiles
(profiles). `mcpguard doctor` aggregates health; Pro adds multi-env sync, team
CI policies, encrypted profiles and JSON/Markdown reports, unlocked offline with
an Ed25519 license.

**Install:**
```
pip install mcpguard-suite
mcpguard doctor
```

**Repository:** https://github.com/EzequielLech/mcpguard-suite
**License:** MIT