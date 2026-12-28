"""mcp-oauth-doctor: diagnose and safely fix MCP OAuth/token config mistakes."""

from .scanner import Finding, ScanReport, scan_configs

__version__ = "0.1.0"

__all__ = ["__version__", "Finding", "ScanReport", "scan_configs"]
