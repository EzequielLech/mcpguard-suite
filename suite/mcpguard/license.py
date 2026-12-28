"""Offline, cryptographic license verification (Ed25519 / RFC 8032).

Design
------
A license is a single ASCII string::

    MCPG1.<base64url(payload)>.<base64url(signature)>

``payload`` is a JSON object with the entitlement. It is signed by the vendor's
Ed25519 private key; the matching public key is embedded below. Verification is
fully offline: no network call, no account, no phone-home.

Security properties
-------------------
* The public key is compiled in, so a tampered binary cannot accept arbitrary
  licenses without also shipping a new public key (which requires a release).
* Signatures are verified with constant-time-ish primitives from the vendored
  pure25519 implementation; failures are generic (no oracle that distinguishes
  "bad signature" from "unknown key").
* The payload is treated as untrusted input: sizes are capped and unknown
  features are ignored rather than granted.

Keys
----
``VENDOR_PRIVATE_KEY_HEX`` in the environment (or
``MCPG_VENDOR_KEY_FILE`` pointing at a 32-byte hex seed) is used by the issuer
(``mcpguard license create``) to mint licenses. That key never ships in the
wheel; it stays on the vendor machine / in a password manager.
"""

from __future__ import annotations

import base64
import json
import os
from dataclasses import dataclass

from .ed25519 import Ed25519Error, public_key, sign, verify

__all__ = [
    "LicenseError",
    "License",
    "make_license",
    "parse_license",
    "vendor_public_key",
    "PRO_FEATURES",
    "LICENSE_FORMAT",
]

LICENSE_FORMAT = "MCPG1"
PUBLIC_KEY_BYTES = 32
MAX_PAYLOAD_BYTES = 4096

# Public key corresponding to billing/keys/private_seed.hex (KEEP THAT FILE OFFLINE).
# Regenerate both together with `mcpguard keygen` and bump LICENSE_VERSION.
VENDOR_PUBLIC_KEY_HEX = "0d7d7e648c23f5b5ba74394446c90599c3a497dc5ddefeb3888717491602cb09"

LICENSE_VERSION = 1

# Features that require a paid license. Anything not listed here is free.
PRO_FEATURES = frozenset(
    {
        "sync_multi_env",       # sync to >1 environment / machine from one source
        "team_policy",          # CI gate + team policy files
        "encrypted_profiles",   # encrypted profile export/import
        "reports",              # JSON/Markdown reports + advanced quota rules
    }
)


class LicenseError(ValueError):
    """Raised when a license string is malformed or fails verification."""


@dataclass(frozen=True)
class License:
    raw: str
    payload: dict
    features: frozenset[str]

    def has(self, feature: str) -> bool:
        return feature in self.features or "all" in self.features

    def __str__(self) -> str:  # pragma: no cover - debugging aid
        return f"License(tier={self.payload.get('tier')}, features={sorted(self.features)})"


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def vendor_public_key() -> bytes:
    return bytes.fromhex(VENDOR_PUBLIC_KEY_HEX)


def make_license(
    features: set[str] | frozenset[str],
    *,
    holder: str = "",
    issued: str | None = None,
    expires: str | None = None,
    seed: bytes | None = None,
) -> str:
    """Create a license string. Requires the vendor private key (seed)."""
    seed = seed or load_vendor_seed()
    if not seed:
        raise LicenseError(
            "no vendor signing key found; set MCPG_VENDOR_KEY_FILE or MCPG_VENDOR_KEY_HEX"
        )
    payload = {
        "v": LICENSE_VERSION,
        "tier": "pro",
        "features": sorted(features),
        "holder": holder,
        "issued": issued or _today(),
        "expires": expires,
    }
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    if len(body) > MAX_PAYLOAD_BYTES:
        raise LicenseError("license payload too large")
    sig = sign(seed, body)
    return f"{LICENSE_FORMAT}.{_b64url(body)}.{_b64url(sig)}"


def load_vendor_seed() -> bytes | None:
    """Load the vendor signing seed from MCPG_VENDOR_KEY_HEX or MCPG_VENDOR_KEY_FILE."""
    hex_seed = os.environ.get("MCPG_VENDOR_KEY_HEX", "").strip()
    if hex_seed:
        try:
            seed = bytes.fromhex(hex_seed)
        except ValueError as exc:
            raise LicenseError("MCPG_VENDOR_KEY_HEX is not valid hex") from exc
        return seed if len(seed) == 32 else None
    path = os.environ.get("MCPG_VENDOR_KEY_FILE", "").strip()
    if path:
        try:
            seed = bytes.fromhex(open(path, "r", encoding="utf-8").read().strip())
        except (OSError, ValueError) as exc:
            raise LicenseError(f"cannot read vendor key file: {path}") from exc
        return seed if len(seed) == 32 else None
    return None


def _today() -> str:
    from datetime import date

    return date.today().isoformat()


def parse_license(raw: str) -> License:
    """Verify and decode a license string. Raises LicenseError with a safe message."""
    if not isinstance(raw, str):
        raise LicenseError("license must be a string")
    text = raw.strip()
    parts = text.split(".")
    if len(parts) != 3 or parts[0] != LICENSE_FORMAT:
        raise LicenseError(
            "malformed license: expected MCPG1.<payload>.<signature> "
            "(copy the whole key, including the MCPG1 prefix)"
        )
    _, payload_b64, sig_b64 = parts
    try:
        body = _b64url_decode(payload_b64)
        sig = _b64url_decode(sig_b64)
    except Exception as exc:  # noqa: BLE001 - opaque on purpose
        raise LicenseError("malformed license: encoding is not valid base64url") from exc
    if len(body) > MAX_PAYLOAD_BYTES:
        raise LicenseError("malformed license: payload is too large")
    if not verify(vendor_public_key(), body, sig):
        raise LicenseError(
            "invalid license signature: the key is not from this vendor or has been altered"
        )
    try:
        payload = json.loads(body.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise LicenseError("malformed license: payload is not valid JSON") from exc
    if not isinstance(payload, dict):
        raise LicenseError("malformed license: payload is not an object")
    features = payload.get("features")
    if not isinstance(features, list) or not all(isinstance(f, str) for f in features):
        raise LicenseError("malformed license: feature list missing or invalid")
    unknown = set(features) - PRO_FEATURES - {"all"}
    if unknown:
        # Unknown features are ignored; they do not grant anything.
        features = [f for f in features if f in PRO_FEATURES or f == "all"]
    expires = payload.get("expires")
    if expires:
        from datetime import date

        try:
            expires_date = date.fromisoformat(str(expires))
        except ValueError as exc:
            raise LicenseError("malformed license: expires date is not ISO YYYY-MM-DD") from exc
        if expires_date < date.today():
            raise LicenseError(f"license expired on {expires} (renew to continue)")
    lic = License(raw=text, payload=payload, features=frozenset(features))
    return lic


def load_license_from_env() -> License | None:
    """Read MCPG_LICENSE from the environment (useful for CI/team policies)."""
    raw = os.environ.get("MCPG_LICENSE", "").strip()
    if not raw:
        return None
    return parse_license(raw)


def load_license_from_file(path: str) -> License | None:
    if not path or not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as fh:
        return parse_license(fh.read())
