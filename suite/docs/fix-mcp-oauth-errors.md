# Fix MCP OAuth errors without leaking secrets

Symptom: your client (Claude Code, Cursor, Codex, OpenCode) says something like
`mcp oauth token error`, `invalid_grant`, `token expired`, or the MCP server
fails to authenticate while the config looks correct.

This guide shows how to **diagnose safely** and **apply the small, safe fixes**
with `mcpguard oauth` (MCP OAuth Doctor). The tool redacts secrets by design: it
reports what is wrong, never the token value.

> Rule zero: never paste a real access/refresh token into a GitHub issue, a
> screenshot or a chat log. If you must share a config, redact first
> (`"token": "REDACTED"`), and prefer `mcpguard oauth scan` output over a raw file.

---

## 1. Find the config the client is actually using

MCP config locations differ by client and OS. Common ones:

- Claude Code: `~/.claude.json` and project `.mcp.json` / `.claude/settings.json`
- Cursor: `~/.cursor/config.json` (and project-level MCP settings)
- Codex: `~/.codex/config.toml` (MCP servers in the TOML)
- OpenCode: project/opencode config file for MCP servers

You do not need to know all of them. Let the tool discover them:

```bash
mcpguard oauth doctor
```

That runs an environment check plus a scan of auto-discovered configs and prints
findings. Exit code is non-zero when there are failures, which makes it usable
in CI or in a pre-commit hook.

## 2. Scan before you change anything

```bash
mcpguard oauth scan
```

The scan reports categories such as:

- expired / stale tokens or missing expiry metadata
- OAuth `resource` with a trailing slash (a classic cause of
  `invalid_grant` / `invalid_target` against some servers)
- duplicate or inconsistent server URLs pointing at the same endpoint
- insecure transport or missing auth for a server that expects OAuth

All secret values are redacted in the output. If you see a token in your own
terminal scrollback, that is the tool printing the config, not the token — but
still avoid copying raw configs into public tickets.

## 3. Apply safe fixes (with backup)

```bash
mcpguard oauth fix
```

`fix` applies only safe, conservative corrections (for example the
trailing-slash normalization above) and writes a `.bak` backup before changing
a file. Review the diff, then restart the client. If something looks wrong,
restore from the `.bak` file.

If your case is not covered by a safe automatic fix, do not hand-edit tokens.
Instead:

1. Re-authenticate with the client (most clients have a "reconnect/renew MCP
   auth" action).
2. Confirm the server's OAuth endpoint expects the same `resource`/audience.
3. Only then edit the non-secret parts of the config (URL, headers names,
   transport).

## 4. Common causes and what to do

| Symptom | Likely cause | Action |
| --- | --- | --- |
| `invalid_grant` / `invalid_client` | OAuth client params changed, or server restarted with a new client id | Re-authenticate; compare client id/secret **names** (not values) with the server's dash config |
| `invalid_target` / `resource not found` | `resource` URL mismatch, often a trailing slash | Let `mcpguard oauth fix` normalize, or align it with the server docs |
| Token expired every few minutes | Refresh token missing/revoked, or clock skew | Re-authenticate; check system clock; check the server's token lifetime |
| `401` only in one client | That client uses a different config file or env | Scan all discovered configs; compare server entries |
| Duplicate servers | Same endpoint defined twice with different names | Remove the duplicate; keep one entry and re-auth |

## 5. Verify

```bash
mcpguard oauth doctor
```

Expect a clean run (exit 0) for the configs you care about. Then test the
actual MCP tool call in the client — a clean config scan still does not prove
the upstream server is healthy.

## 6. Keep it clean in CI

Add the doctor as a gate for config changes in a team repo:

```bash
mcpguard oauth doctor || exit 1
```

Never put real tokens in the repo. Use the client's secret store or an
environment-injected secret manager, and keep `.mcp.json`-like files free of
literal credentials where possible.

---

## Related

- Suite: https://github.com/EzequielLech/mcpguard-suite
- Live landing: https://landing-three-coral-17.vercel.app
- `mcpguard oauth --help` for subcommands (`scan`, `fix`, `doctor`).