# Workspace / organization manifest

## What exists and where it lives now

| Original path | Now | Notes |
| --- | --- | --- |
| `D:\Proyectos\harnesssync` | `suite\packages\harnesssync` | moved, source untouched, `.git` history preserved in `archive\git-history\harnesssync.git` |
| `D:\Proyectos\mcp-oauth-doctor` | `suite\packages\mcp_oauth_doctor` | same (folder renamed to the import name `mcp_oauth_doctor`) |
| `D:\Proyectos\quotaguard` | `suite\packages\quotaguard` | same |
| `D:\Proyectos\agentprofiles` | `suite\packages\agentprofiles` | same |
| `D:\Proyectos\profile-readme` | `landing\profile-readme` | GitHub profile README asset for acquisition |

## Why the package folders were renamed

`mcp-oauth-doctor` contains a hyphen in the repo name but the import package is
`mcp_oauth_doctor`. The folder is now the import name so the unified CLI and
the wheel layout are unambiguous.

## Git history

Each repo was cloned to a **bare mirror** before its `.git` was removed from the
working tree, so the full commit history is preserved:

```
archive\git-history\harnesssync.git
archive/git-history/mcp_oauth_doctor.git
archive/git-history/quotaguard.git
archive/git-history/agentprofiles.git
```

Restore a working copy with:

```bash
git clone archive/git-history/harnesssync.git /tmp/harnesssync-restore
```

The single `suite/` repo is the publishable artifact (one CI, one version, one
PyPI sdist/wheel). The upstream repos remain available on GitHub under the same
names; their histories were not rewritten.

## Not moved / not touched

* `/d/web3*`, `/d/Web3JobAgent`, `/d/Proyectos/BRAND_STUDIO`, `PAUTA_STUDIO`,
  `tavlo-videos`, `gastro-cost-os` — unrelated to this product, left in place.
* Nothing was deleted permanently. The only removals are the nested `.git`
  directories from the four package working trees, replaced by the bare mirrors
  above.