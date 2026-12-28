"""Resolve bundled tool modules in both layouts.

Installed (wheel/sdist): each tool is a top-level package (``harnesssync``,
``mcp_oauth_doctor``, ``quotaguard``, ``agentprofiles``).
Checkout: the sources live under ``packages/<repo>/<package>`` because each
upstream repo is its own project. This helper tries both, so `mcpguard doctor`
works from a git checkout without an install step.
"""

from __future__ import annotations

import importlib

__all__ = ["resolve_tool", "TOOL_MODULES"]

TOOL_MODULES = {
    "sync": "harnesssync",
    "oauth": "mcp_oauth_doctor",
    "quota": "quotaguard",
    "profiles": "agentprofiles",
}


def resolve_tool(tool: str):
    """Return the importable module for a tool key or module name."""
    name = TOOL_MODULES.get(tool, tool)
    # The dotted inner path first: from a checkout the repo folder is a namespace
    # package, so the top-level name can resolve to the wrong thing.
    candidates = [f"packages.{name}.{name}", name, f"packages.{name}"]
    last: Exception | None = None
    for candidate in candidates:
        try:
            return importlib.import_module(candidate)
        except ImportError as exc:  # try the next layout
            last = exc
    raise ImportError(f"could not import tool '{name}' ({last})") from last