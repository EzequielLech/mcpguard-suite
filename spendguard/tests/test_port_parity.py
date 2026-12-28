"""Verify the browser port matches the Python engine on the real fixtures."""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess

import pytest

from engine import analyze

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "fixtures"


def _node_output() -> dict[str, dict]:
    if shutil.which("node") is None:
        pytest.skip("node not available")
    script = r"""
const fs = require('fs');
const { analyze } = require('./web/analyzer.js');
const out = {};
for (const f of ['loop_infinite.json', 'risky_cap.json', 'invalid_destination.json']) {
  out[f] = analyze(JSON.parse(fs.readFileSync('fixtures/' + f, 'utf8')));
}
process.stdout.write(JSON.stringify(out));
"""
    env = os.environ.copy()
    env["NODE_PATH"] = str(ROOT / "web")
    result = subprocess.run(["node", "-e", script], cwd=str(ROOT), capture_output=True, text=True, env=env, timeout=60)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


@pytest.mark.parametrize("name", ["loop_infinite.json", "risky_cap.json", "invalid_destination.json"])
def test_browser_port_matches_python(name: str):
    python = analyze(json.loads((FIXTURES / name).read_text(encoding="utf-8")))
    browser = _node_output()[name]
    assert browser["risk_level"] == python["risk_level"]
    assert browser["exposure_usd"] == pytest.approx(python["exposure_usd"], rel=1e-9)
    assert [e["status"] for e in browser["events"]] == [e["status"] for e in python["events"]]
    assert len(browser["loops"]) == len(python["loops"])
