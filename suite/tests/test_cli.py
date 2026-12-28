"""CLI contract tests: exit codes, actionable errors, upsell, gating."""

from __future__ import annotations

import pytest

from mcpguard.cli import main
from mcpguard.pro import Pro, ProFeatureError, current_license, reset_cache
from mcpguard import ed25519, license as lic


TEST_SEED = bytes.fromhex("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f")


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    reset_cache()
    monkeypatch.delenv("MCPG_LICENSE", raising=False)
    monkeypatch.delenv("MCPG_LICENSE_FILE", raising=False)
    monkeypatch.setattr(lic, "VENDOR_PUBLIC_KEY_HEX", ed25519.public_key(TEST_SEED).hex())
    yield
    reset_cache()


def run(argv):
    return main(argv)


def test_version(capsys):
    assert run(["--version"]) == 0
    out = capsys.readouterr().out
    assert "mcpguard-suite" in out


def test_help_lists_all_tools(capsys):
    assert run(["--help"]) == 0
    out = capsys.readouterr().out
    for tool in ("sync", "oauth", "quota", "profiles", "doctor", "report", "license"):
        assert tool in out


def test_license_info_free_tier(capsys):
    assert run(["license", "info"]) == 0
    out = capsys.readouterr().out.lower()
    assert "free tier" in out


def test_report_is_pro_gated(capsys):
    assert run(["report"]) == 2
    err = capsys.readouterr().err.lower()
    assert "pro/team feature" in err
    assert "upsell" not in err  # upsell is a separate line, not embedded in the error
    assert "team_policy" in err.lower()
    assert "one-time $19" in err.lower()


def test_report_works_with_license(tmp_path, monkeypatch, capsys):
    key = lic.make_license({"reports"}, seed=TEST_SEED)
    monkeypatch.setenv("MCPG_LICENSE", key)
    assert run(["report", "--format", "json"]) == 0
    out = capsys.readouterr().out
    assert '"tool": "mcpguard-suite"' in out or '"tool": "mcpguard-suite"' in out.replace(" ", "")


def test_license_verify_valid_and_invalid(capsys):
    key = lic.make_license({"reports"}, seed=TEST_SEED)
    assert run(["license", "verify", key]) == 0
    assert "valid license" in capsys.readouterr().out.lower()
    assert run(["license", "verify", "MCPG1.bad.bad"]) == 2
    assert "invalid license" in capsys.readouterr().err.lower()


def test_license_create_requires_vendor_key(capsys, monkeypatch):
    monkeypatch.delenv("MCPG_VENDOR_KEY_HEX", raising=False)
    monkeypatch.delenv("MCPG_VENDOR_KEY_FILE", raising=False)
    assert run(["license", "create", "--features", "reports"]) == 2
    assert "vendor signing key" in capsys.readouterr().err.lower()


def test_doctor_runs(tmp_path, monkeypatch, capsys):
    # HarnessSync's doctor needs a project with AGENTS.md; run in a temp project.
    (tmp_path / "AGENTS.md").write_text("# Test project\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert run(["doctor"]) == 0
    out = capsys.readouterr().out
    assert "healthy: yes" in out


def test_passthrough_quota_help():
    assert run(["quota", "--help"]) in (0, 2)


def test_pro_require():
    reset_cache()
    with pytest.raises(ProFeatureError):
        Pro(None).require("reports")
    lic_obj = lic.parse_license(lic.make_license({"reports"}, seed=TEST_SEED))
    assert Pro(lic_obj).allow("reports") is True
    Pro(lic_obj).require("reports")  # must not raise