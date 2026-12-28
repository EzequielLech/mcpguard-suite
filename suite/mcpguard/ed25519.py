"""Ed25519 sign/verify (RFC 8032) over the vendored pure25519 primitives.

This module is the only place the suite talks to Ed25519. It deliberately has a
tiny surface so the rest of the code (license files, CLI) stays crypto-agnostic.

The implementation is vendored pure-Python code (``mcpguard/vendor/pure25519``,
MIT) rather than a hand-rolled variant: point arithmetic is easy to get wrong
and a wrong implementation silently produces bad licenses. Upstream ships
known-answer tests that are run in CI (see tests/test_license_kat.py).
"""

from __future__ import annotations

import hashlib

from .vendor.pure25519 import eddsa

__all__ = [
    "Ed25519Error",
    "generate_keypair",
    "public_key",
    "sign",
    "verify",
    "PUBLIC_KEY_BYTES",
    "SIGNATURE_BYTES",
]

PUBLIC_KEY_BYTES = 32
SIGNATURE_BYTES = 64


class Ed25519Error(ValueError):
    """Raised when a key or signature is malformed."""


def _seed_bytes(seed: bytes) -> bytes:
    if not isinstance(seed, (bytes, bytearray)) or len(seed) != 32:
        raise Ed25519Error("private seed must be 32 bytes")
    return bytes(seed)


def generate_keypair(seed: bytes | None = None) -> tuple[bytes, bytes]:
    """Return (seed, public_key). ``seed=None`` -> 32 cryptographically random bytes."""
    if seed is None:
        import os

        seed = os.urandom(32)
    seed = _seed_bytes(seed)
    return seed, public_key(seed)


def public_key(seed: bytes) -> bytes:
    """Derive the 32-byte public key from a 32-byte seed."""
    seed = _seed_bytes(seed)
    return eddsa.publickey(seed)


def sign(seed: bytes, message: bytes) -> bytes:
    """Sign ``message`` with the 32-byte seed; returns a 64-byte signature."""
    seed = _seed_bytes(seed)
    message = bytes(message)
    pk = public_key(seed)
    return eddsa.signature(message, seed, pk)


def verify(public: bytes, message: bytes, signature: bytes) -> bool:
    """True iff ``signature`` is valid for ``message`` under ``public``."""
    try:
        if len(public) != PUBLIC_KEY_BYTES or len(signature) != SIGNATURE_BYTES:
            return False
        return bool(eddsa.checkvalid(bytes(signature), bytes(message), bytes(public)))
    except Exception:
        return False


def sha512(data: bytes) -> bytes:
    """Helper kept for callers that need the hash used by the construction."""
    return hashlib.sha512(data).digest()