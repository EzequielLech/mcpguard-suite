"""Make the bundled tools importable from a checkout (no install required)."""

import os
import sys

_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGES = os.path.join(_ROOT, "packages")

for _path in (_ROOT, _PACKAGES):
    if _path not in sys.path:
        sys.path.insert(0, _path)

# Each tool repo folder also contains its inner package; exposing it means
# `import harnesssync` resolves to the real package rather than the repo folder
# (which is a namespace package).
for _name in ("harnesssync", "mcp_oauth_doctor", "quotaguard", "agentprofiles"):
    _inner = os.path.join(_PACKAGES, _name, _name)
    if os.path.isdir(_inner) and _inner not in sys.path:
        sys.path.insert(0, _inner)