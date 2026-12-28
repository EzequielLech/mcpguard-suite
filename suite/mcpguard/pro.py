"""Entitlements: free tier vs. licensed Pro/Team, and the in-CLI upsell.

The rule is deliberately simple and honest: every Pro capability is gated by a
single ``Pro`` object. When a Pro feature is requested without a license the CLI
prints an actionable message plus exactly one upsell line -- never a wall of
marketing text, and only on the path where the user actually hit the limit.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from .license import License, load_license_from_env, load_license_from_file

__all__ = ["Pro", "ProFeatureError", "PRO_UPSELL", "reset_cache", "current_license"]

PRO_UPSELL = (
    "Pro/Team: JSON/MD reports + team policy CI gate (team_policy). "
    "One-time $19 USDT/USD -- run `mcpguard license info` for details. "
    "Roadmap (not included): multi-env sync, encrypted profiles, advanced quota rules."
)

_UNSET = object()
_CACHE: object = _UNSET


def reset_cache() -> None:
    global _CACHE
    _CACHE = _UNSET


def current_license(
    license_file: str | None = None, *, use_env: bool = True
) -> License | None:
    """Load the active license, or None when the free tier is in use.

    Resolution order: explicit argument, MCPG_LICENSE env var, MCPG_LICENSE_FILE,
    then ~/.mcpguard/license.
    """
    global _CACHE
    if _CACHE is not _UNSET:
        return _CACHE  # type: ignore[return-value]
    lic: License | None = None
    try:
        if license_file:
            lic = load_license_from_file(license_file)
        elif use_env:
            lic = load_license_from_env()
        if lic is None:
            env_path = os.environ.get("MCPG_LICENSE_FILE", "").strip()
            if env_path:
                lic = load_license_from_file(env_path)
            else:
                default = os.path.join(os.path.expanduser("~"), ".mcpguard", "license")
                lic = load_license_from_file(default)
    except Exception:
        # A corrupt license must not crash the CLI: fall back to the free tier.
        lic = None
    _CACHE = lic
    return lic


class ProFeatureError(Exception):
    """Raised when a Pro feature is used without a valid license."""

    def __init__(self, message: str, *, feature: str = ""):
        super().__init__(message)
        self.feature = feature


def _hint(feature: str) -> str:
    hints = {
        "sync_multi_env": " It syncs one source to several environments/machines.",
        "team_policy": " It adds a CI check and team policy files.",
        "encrypted_profiles": " It adds encrypted profile export/import.",
        "reports": " It adds JSON/Markdown reports and advanced quota rules.",
    }
    return hints.get(feature, "")


@dataclass(frozen=True)
class Pro:
    license: License | None = None

    @property
    def active(self) -> bool:
        return self.license is not None

    def allow(self, feature: str) -> bool:
        return self.license is not None and self.license.has(feature)

    def require(self, feature: str, *, command: str = "") -> None:
        """Raise a friendly error when a Pro feature is used unlicensed."""
        if self.allow(feature):
            return
        prefix = f"`{command} " if command else ""
        raise ProFeatureError(
            f"'{feature}' is a Pro/Team feature.{_hint(feature)} "
            f"Free tier covers a single environment; upgrade with `mcpguard license info`.",
            feature=feature,
        )