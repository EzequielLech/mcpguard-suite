"""Fail if the core CLI imports third-party modules.

Vendored code under mcpguard/vendor is excluded (it is MIT and self-contained
by design, but it is still reviewed as a pinned dependency).
"""

from __future__ import annotations

import pathlib
import sys

FORBIDDEN = {"pytest", "requests", "click", "rich", "cryptography", "nacl", "httpx"}
CORE = pathlib.Path(__file__).resolve().parent.parent / "mcpguard"


def main() -> int:
    bad: list[str] = []
    for path in CORE.rglob("*.py"):
        if "vendor" in path.parts:
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith(("import ", "from ")):
                name = stripped.split()[1].split(".")[0].strip("\"'")
                if name in FORBIDDEN:
                    bad.append(f"{path.relative_to(CORE.parent)}:{lineno}: {stripped}")
    if bad:
        print("Third-party imports in core:\n" + "\n".join(bad))
        return 1
    print("core imports are stdlib-only (vendor excluded)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())