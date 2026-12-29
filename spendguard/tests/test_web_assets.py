"""Static checks for the deployed dashboard."""

from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1] / "web"


def _read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def test_assets_exist():
    for name in ("index.html", "styles.css", "app.js", "analyzer.js", "config.js"):
        assert (ROOT / name).is_file(), name
    for name in ("loop_infinite.json", "risky_cap.json", "invalid_destination.json"):
        assert (ROOT / "fixtures" / name).is_file(), name


def test_three_views_and_controls():
    html = _read("index.html")
    for view in ("view-connect", "view-spend", "view-remediate"):
        assert f'id="{view}"' in html
    assert "Analyze Risk" in html
    assert "Copy Safe Policy" in html
    assert "Copy CLI Command" in html
    assert "$49" in html and "$150" in html


def test_no_visual_violations():
    css = _read("styles.css")
    assert "gradient" not in css.lower()
    assert "backdrop-filter" not in css.lower()
    assert "#0A0A0B" in css and "#101012" in css
    assert "#22C55E" in css and "#EF4444" in css and "#F59E0B" in css


def test_buy_links_are_configurable_not_dead():
    config = _read("config.js")
    assert "SPENDGUARD_LINKS" in config
    assert 'pro: ""' in config and 'audit: ""' in config
    app = _read("app.js")
    assert "Open confirmation issue" in app
    assert "Refund policy" in app
    assert "solscan" in app.lower()


def test_seo_and_docs_present():
    html = _read("index.html")
    assert 'property="og:title"' in html
    assert "docs/prevent-ai-agent-infinite-loop-spend.html" in html
    assert "docs/usdt-spend-cap-for-web3-ai-agents.html" in html
    for name in ("prevent-ai-agent-infinite-loop-spend.html", "usdt-spend-cap-for-web3-ai-agents.html", "docs.css"):
        assert (ROOT / "docs" / name).is_file(), name
    for name in ("favicon.svg", "robots.txt", "sitemap.xml"):
        assert (ROOT / name).is_file(), name
