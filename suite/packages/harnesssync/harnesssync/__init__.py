"""HarnessSync: compile one instruction + MCP source to every agent harness."""

from .compiler import ResolvedInstructions, resolve_includes
from .config import HarnessSyncConfig, load_config

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "HarnessSyncConfig",
    "load_config",
    "ResolvedInstructions",
    "resolve_includes",
]
