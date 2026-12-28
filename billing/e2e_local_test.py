"""End-to-end billing test with a simulated PayGate server and no real money.

Flow: stub invoice API -> create invoice -> verify (paid) -> issue Ed25519
license -> `mcpguard license verify` -> Pro feature allowed / free blocked.

The vendor seed is read from billing/keys/private_seed.hex (read-only) and the
issued key is written to a temp file. No network calls leave localhost, no card
or wallet is touched, and billing/keys/ is never modified.

Run: python3 billing/e2e_local_test.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
SUITE = ROOT / "suite"
PACKAGES = SUITE.parent / "packages"
BASE_PYTHONPATH = os.pathsep.join(
    [str(SUITE)] + [str(PACKAGES / pkg) for pkg in ("harnesssync", "mcp_oauth_doctor", "quotaguard", "agentprofiles")]
)
STATE = {"paid": False, "invoice": None}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/v1/paygate/invoices":
            return self._send(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length", 0))
        json.loads(self.rfile.read(length) or b"{}")
        STATE["invoice"] = {"invoice_id": "inv_e2e_1", "status": "pending", "amount_usd": 19}
        STATE["paid"] = False
        self._send(200, {
            "checkout_url": "http://127.0.0.1:9/paygate/checkout/inv_e2e_1",
            "invoice": STATE["invoice"],
        })

    def do_GET(self) -> None:  # noqa: N802
        if self.path.endswith("/verify"):
            STATE["paid"] = True
            STATE["invoice"]["status"] = "paid"
            return self._send(200, {"status": "paid", "verified": True, "invoice": STATE["invoice"]})
        if self.path.startswith("/api/v1/paygate/invoices/"):
            return self._send(200, {"invoice": STATE["invoice"]})
        return self._send(404, {"error": "not found"})

    def log_message(self, *args) -> None:
        pass


def run(args: list[str], env: dict | None = None) -> subprocess.CompletedProcess:
    merged = os.environ.copy()
    merged["PYTHONPATH"] = os.pathsep.join([BASE_PYTHONPATH, merged.get("PYTHONPATH", "")]).strip(os.pathsep)
    if env:
        merged.update(env)
    return subprocess.run([PY, *args], cwd=str(ROOT), env=merged,
                          capture_output=True, text=True, timeout=120)


def main() -> int:
    failures: list[str] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        if condition:
            print(f"PASS  {name}")
        else:
            failures.append(name)
            print(f"FAIL  {name}  {detail}")

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"

    env = os.environ.copy()
    env["PAYGATE_BASE_URL"] = base

    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            key_file = tmp_path / "license.txt"

            created = run(["billing/paygate.py", "create", "--title", "mcpguard Pro - e2e",
                           "--amount-usd", "19", "--network", "tron_trc20", "--wallet", "T_e2e"], env)
            check("create invoice (HTTP 200 + checkout_url)", created.returncode == 0 and "checkout_url" in created.stdout,
                  created.stderr[-300:])
            invoice_id = STATE["invoice"]["invoice_id"] if STATE["invoice"] else ""

            verified = run(["billing/paygate.py", "verify", invoice_id], env) if invoice_id else None
            check("verify invoice -> paid", bool(verified and verified.returncode == 0 and "paid" in verified.stdout),
                  (verified.stderr[-300:] if verified else "no verify output"))

            env_license = os.environ.copy()
            env_license["MCPG_VENDOR_KEY_FILE"] = str(ROOT / "billing/keys/private_seed.hex")
            issued = run(["billing/issue_license.py", "--features", "reports,team_policy",
                          "--holder", "e2e@example.com", "--out", str(key_file)], env_license)
            check("issue license (Ed25519)", issued.returncode == 0 and key_file.is_file(),
                  issued.stderr[-300:])

            if key_file.is_file():
                verified_license = run(["-m", "mcpguard", "license", "verify", key_file.read_text().strip()], env_license)
                check("mcpguard license verify", verified_license.returncode == 0,
                      verified_license.stderr[-300:])

                pro_env = os.environ.copy()
                pro_env["MCPG_LICENSE_FILE"] = str(key_file)
                pro = run(["-m", "mcpguard", "report", "--format", "json"], pro_env)
                check("Pro feature allowed (reports)", pro.returncode == 0, pro.stderr[-300:])

                policy_file = tmp_path / "team.json"
                init = run(["-m", "mcpguard", "team", "init", "--policy", str(policy_file)], env_license)
                configs = tmp_path / "configs"
                configs.mkdir()
                (configs / ".mcp.json").write_text(json.dumps({"mcpServers": {
                    "local": {"command": "npx", "args": ["-y", "srv"], "env": {"MCP_TOKEN": "${MCP_TOKEN}"}}
                }}), encoding="utf-8")
                team_env = os.environ.copy()
                team_env["MCPG_LICENSE_FILE"] = str(key_file)
                team = run(["-m", "mcpguard", "team", "check", "--policy", str(policy_file),
                            "--config", str(configs)], team_env)
                check("Pro feature allowed (team_policy)", team.returncode == 0, team.stderr[-300:])

                free = run(["-m", "mcpguard", "report", "--format", "json"])
                check("free tier blocked without license", free.returncode == 2 and "Pro/Team" in (free.stdout + free.stderr),
                      free.stderr[-300:])

                raw = key_file.read_text(encoding="utf-8")
                check("license does not contain the seed", "seed" not in raw.lower() and len(raw) > 40)
    finally:
        server.shutdown()

    print()
    if failures:
        print(f"RESULT: FAIL ({len(failures)} of 8 checks)")
        for name in failures:
            print(f"  - {name}")
        return 1
    print("RESULT: PASS (8/8 billing checks, no real money moved)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
