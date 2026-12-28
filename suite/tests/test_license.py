"""License format, signing and verification tests.

The vendor key is swapped for a test key via monkeypatch so no real signing key
is needed in CI, and one known-answer vector (generated with OpenSSL) proves the
Ed25519 wiring itself is correct.
"""

from __future__ import annotations

import pytest

from mcpguard import ed25519, license as lic


TEST_SEED = bytes.fromhex("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f")
TEST_PUB = None


@pytest.fixture(autouse=True)
def _swap_vendor_key(monkeypatch):
    global TEST_PUB
    TEST_PUB = ed25519.public_key(TEST_SEED)
    monkeypatch.setattr(lic, "VENDOR_PUBLIC_KEY_HEX", TEST_PUB.hex())
    return TEST_PUB


def test_roundtrip_pro_features():
    key = lic.make_license({"reports", "team_policy"}, holder="acme", seed=TEST_SEED)
    assert key.startswith("MCPG1.")
    parsed = lic.parse_license(key)
    assert parsed.payload["tier"] == "pro"
    assert parsed.payload["holder"] == "acme"
    assert {"reports", "team_policy"} <= parsed.features
    assert parsed.has("reports")
    assert not parsed.has("encrypted_profiles")


def test_unknown_features_are_ignored():
    key = lic.make_license({"reports", "not_a_real_feature"}, seed=TEST_SEED)
    parsed = lic.parse_license(key)
    assert "not_a_real_feature" not in parsed.features
    assert "reports" in parsed.features


def test_tampered_payload_is_rejected():
    key = lic.make_license({"reports"}, seed=TEST_SEED)
    head, payload_b64, sig = key.split(".")
    import base64
    import json

    pad = "=" * (-len(payload_b64) % 4)
    payload = json.loads(base64.urlsafe_b64decode(payload_b64 + pad))
    payload["features"] = ["all"]
    tampered_payload = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    ).rstrip(b"=").decode()
    with pytest.raises(lic.LicenseError):
        lic.parse_license(f"{head}.{tampered_payload}.{sig}")


def test_wrong_key_is_rejected():
    other_seed = bytes(range(1, 33))
    key = lic.make_license({"reports"}, seed=other_seed)
    with pytest.raises(lic.LicenseError):
        lic.parse_license(key)


def test_expired_license_is_rejected():
    key = lic.make_license({"reports"}, issued="2020-01-01", expires="2020-01-02", seed=TEST_SEED)
    with pytest.raises(lic.LicenseError, match="expired"):
        lic.parse_license(key)


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "not-a-license",
        "MCPG0.aaaa.bbbb",
        "MCPG1.!!!notbase64!!!.aaaa",
        "MCPG1." + "A" * 10 + ".bbbb",
    ],
)
def test_malformed_licenses(bad):
    with pytest.raises(lic.LicenseError):
        lic.parse_license(bad)


def test_known_answer_vector_matches_openssl():
    """Generated with OpenSSL 3 (`pkeyutl -sign -rawin`); must verify and tamper-detect."""
    seed = bytes.fromhex("51e88dd3314a17a3cceb94d7b099dfe4a0d89fe0fb7de557ca739e7cf06c21b3")
    message = b"hello mcpguard"
    signature = bytes.fromhex(
        "27ce10b97eb26d18c9db7d6f6b0136bc32a7e9b64883d6e520404d8840102437ffcf"
        "12dfc8b08a4273c7e7248a2b1c56c5915b29072ae47d5710175069b68207"
    )
    public = ed25519.public_key(seed)
    assert ed25519.verify(public, message, signature) is True
    assert ed25519.verify(public, message + b"!", signature) is False
    assert ed25519.sign(seed, message) == signature


def test_signatures_are_deterministic_and_seeded():
    a = ed25519.sign(TEST_SEED, b"msg")
    b = ed25519.sign(TEST_SEED, b"msg")
    assert a == b
    assert ed25519.sign(TEST_SEED, b"msg2") != a


def test_generate_keypair_roundtrip():
    seed, pub = ed25519.generate_keypair()
    assert len(seed) == 32 and len(pub) == 32
    assert ed25519.verify(pub, b"x", ed25519.sign(seed, b"x")) is True


def test_env_license_loading(monkeypatch):
    key = lic.make_license({"reports"}, seed=TEST_SEED)
    monkeypatch.setenv("MCPG_LICENSE", key)
    loaded = lic.load_license_from_env()
    assert loaded is not None and loaded.has("reports")
    monkeypatch.delenv("MCPG_LICENSE")
    assert lic.load_license_from_env() is None