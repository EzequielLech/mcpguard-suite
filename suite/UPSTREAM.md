# Upstream inventory (vendored, unmodified source)

The suite ships the four tools from their own repositories so each keeps its
history, tests and release commits. Nothing here was rewritten; `mcpguard` only
adds a unified CLI, entitlements and aggregation.

| Repo | Path in suite | Upstream commit | Tests | Version |
| --- | --- | --- | --- | --- |
| `EzequielLech/harnesssync` | `packages/harnesssync` | `c883553` | 44 | 0.1.0 |
| `EzequielLech/mcp-oauth-doctor` | `packages/mcp_oauth_doctor` | `c58767c` | 23 | 0.1.0 |
| `EzequielLech/quotaguard` | `packages/quotaguard` | `3f097a0` | 70 | 0.3.0 |
| `EzequielLech/agentprofiles` | `packages/agentprofiles` | `bc89705` | 45 | 0.1.0 |

Total: 182 upstream tests.

## Why vendored instead of dependencies

* Each tool is a separate PyPI project today; the suite is a single install
  surface. Vendoring keeps the bundle reproducible and lets the unified CLI
  delegate without version conflicts at install time.
* When you publish per-package wheels, they remain available independently; the
  suite is the "one install" distribution.

## Re-syncing

1. `git -C <repo> fetch --tags` and note the new commit.
2. Replace the folder under `packages/<repo>` (keep `.git` history in the
   upstream repo; the bundle stores source only).
3. Update this table and run the full test suite.
4. Bump `mcpguard/__init__.py` version and the suite version in `pyproject.toml`.