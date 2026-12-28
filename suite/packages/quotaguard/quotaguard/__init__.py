"""QuotaGuard: local-first quota guard for coding agents (stdlib only)."""

from .config import QuotaGuardConfig, load_config
from .compressor import CompressionResult, compress_output, estimate_tokens

__version__ = "0.3.0"

__all__ = [
    "__version__",
    "QuotaGuardConfig",
    "load_config",
    "CompressionResult",
    "compress_output",
    "estimate_tokens",
]
