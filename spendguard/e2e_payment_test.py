"""Simulated $49 checkout E2E: PayGate invoice -> verify -> Ed25519 license -> activation.

No real money: a stub PayGate server on localhost is used. The vendor seed is read
from billing/keys/private_seed.hex (read-only) and the license is written to a temp
file. billing/keys/ is never modified.

Run: python3 e2e_payment_test.py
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

ROOT = Path(__file__).resolve().parent.parent  # .../agent web3
BILLING = ROOT / "billing"
SUITE = ROOT / "suite"
PY = sys.executable
PRICE = 49
BASE_PYTHONPATH = os.pathsep.join(
    [str(SUITE)] + [str(SUITE.parent / "packages" / pkg) for pkg in ("harnesssync", "mcp_oauth_doctor", "quotaguard", "agentprofiles")]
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
        STATE["invoice"] = {"invoice_id": "inv_spendguard_49", "status": "pending", "amount_usd": PRICE}
        STATE["paid"] = False
        self._send(200, {
            "checkout_url": "http://127.0.0.1:9/paygate/checkout/inv_spendguard_49",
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
    return subprocess.run([PY, *args], cwd=str(BILLING), env=merged, capture_output=True, text=True, timeout=120)


def main() -> int:
    failures: list[str] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        if condition:
            print(f"PASS  {name}")
        else:
            failures.append(name)
            print(f"FAIL  {name}  {detail}")

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    env = os.environ.copy()
    env["PAYGATE_BASE_URL"] = base

    try:
        with tempfile.TemporaryDirectory() as tmp:
            key_file = Path(tmp) / "license.txt"
            created = run(["paygate.py", "create", "--title", "SpendGuard Pro - e2e",
                           "--amount-usd", str(PRICE), "--network", "tron_trc20", "--wallet", "T_e2e"], env)
            check("create $49 invoice (checkout_url)", created.returncode == 0 and "checkout_url" in created.stdout,
                  created.stderr[-300:])
            invoice_id = STATE["invoice"]["invoice_id"] if STATE["invoice"] else ""

            verified = run(["paygate.py", "verify", invoice_id], env) if invoice_id else None
            check("verify invoice -> paid", bool(verified and verified.returncode == 0 and "paid" in verified.stdout),
                  (verified.stderr[-300:] if verified else "no verify output"))

            env_license = os.environ.copy()
            env_license["MCPG_VENDOR_KEY_FILE"] = str(BILLING / "keys/private_seed.hex")
            issued = run(["issue_license.py", "--features", "reports,team_policy",
                          "--holder", "spendguard-e2e@example.com", "--out", str(key_file)], env_license)
            check("issue Ed25519 license", issued.returncode == 0 and key_file.is_file(), issued.stderr[-300:])

            if key_file.is_file():
                raw = key_file.read_text(encoding="utf-8")
                check("license format MCPG1", raw.startswith("MCPG1."), raw[:40])
                check("license does not contain the seed", "seed" not in raw.lower() and len(raw) > 40)

                verified_license = run(["-m", "mcpguard", "license", "verify", raw.strip()], env_license)
                check("mcpguard license verify", verified_license.returncode == 0, verified_license.stderr[-300:])

                pro_env = os.environ.copy()
                pro_env["MCPG_LICENSE_FILE"] = str(key_file)
                pro = run(["-m", "mcpguard", "report", "--format", "json"], pro_env)
                check("activation: Pro feature allowed (reports)", pro.returncode == 0, pro.stderr[-300:])

                free = run(["-m", "mcpguard", "report", "--format", "json"])
                check("free tier blocked without license", free.returncode == 2 and "Pro/Team" in (free.stdout + free.stderr),
                      free.stderr[-300:])
    finally:
        server.shutdown()

    print()
    if failures:
        print(f"RESULT: FAIL ({len(failures)} checks): {', '.join(failures)}")
        return 1
    print(f"RESULT: PASS (all E2E checks, $49 simulated, no real money moved)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
