"""PayGate USDT invoice client (non-custodial).

Endpoint shape documented by the merchant app (POST /api/v1/paygate/invoices):
    {title, amount_usd, network, merchant_wallet, webhook_url}
  -> {checkout_url, invoice: {invoice_id, ...}}

This module does NOT move funds and does NOT mark orders paid on trust: it only
creates invoices and, when asked, reads the verification endpoint. Anything
that unlocks a license must be backed by a verified payment (see fulfill.py).

Set PAYGATE_BASE_URL (e.g. https://chainguard-studio-production.up.railway.app)
and optionally PAYGATE_API_KEY if the merchant requires one.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

__all__ = ["PayGateError", "PayGateClient", "main"]


class PayGateError(RuntimeError):
    pass


class PayGateClient:
    def __init__(self, base_url: str, api_key: str | None = None, timeout: float = 20.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        url = f"{self.base_url}{path}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            raise PayGateError(f"{method} {path} -> HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise PayGateError(f"{method} {path} -> {exc.reason}") from exc

    def create_invoice(
        self,
        *,
        title: str,
        amount_usd: float,
        network: str,
        merchant_wallet: str,
        webhook_url: str | None = None,
    ) -> dict:
        payload = {
            "title": title,
            "amount_usd": amount_usd,
            "network": network,
            "merchant_wallet": merchant_wallet,
        }
        if webhook_url:
            payload["webhook_url"] = webhook_url
        result = self._request("POST", "/api/v1/paygate/invoices", payload)
        if "checkout_url" not in result:
            raise PayGateError(f"unexpected response (no checkout_url): {result}")
        return result

    def invoice(self, invoice_id: str) -> dict:
        return self._request("GET", f"/api/v1/paygate/invoices/{invoice_id}")

    def verify_invoice(self, invoice_id: str) -> dict:
        return self._request("GET", f"/api/v1/paygate/invoices/{invoice_id}/verify")


def _client() -> PayGateClient:
    base = os.environ.get("PAYGATE_BASE_URL", "").strip()
    if not base:
        raise PayGateError(
            "PAYGATE_BASE_URL is not set (e.g. https://your-host). "
            "See billing/README.md for the local simulator path."
        )
    return PayGateClient(base, os.environ.get("PAYGATE_API_KEY") or None)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="paygate", description="Create/verify PayGate USDT invoices.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_create = sub.add_parser("create", help="create a hosted checkout invoice")
    # Defaults mirror spendguard/web/config.js (window.SPENDGUARD_PAYMENT).
    # Solana (SPL) + public receive address; override with env if needed.
    # No private keys or seeds belong in this file.
    default_network = os.environ.get("SPENDGUARD_NETWORK", "solana").strip()
    default_wallet = os.environ.get("SPENDGUARD_WALLET", "JBvGmYoophhPosKRcN4V7DyXgwtdoNJE1oEbbWvxBTCu").strip()
    p_create.add_argument("--title", required=True)
    p_create.add_argument("--amount-usd", type=float, required=True)
    p_create.add_argument("--network", default=default_network, help="e.g. tron(trc20), eth, base, solana (or set SPENDGUARD_NETWORK)")
    p_create.add_argument("--wallet", default=default_wallet, help="merchant wallet that receives funds (or set SPENDGUARD_WALLET)")
    p_create.add_argument("--webhook-url", default=None)

    p_verify = sub.add_parser("verify", help="check whether an invoice is paid/verified")
    p_verify.add_argument("invoice_id")

    args = parser.parse_args(argv)
    if args.cmd == "create" and (not args.network or not args.wallet):
        print("paygate: missing network/wallet. Set SPENDGUARD_NETWORK/SPENDGUARD_WALLET or pass --network/--wallet.", file=sys.stderr)
        return 2
    try:
        client = _client()
        if args.cmd == "create":
            result = client.create_invoice(
                title=args.title,
                amount_usd=args.amount_usd,
                network=args.network,
                merchant_wallet=args.wallet,
                webhook_url=args.webhook_url,
            )
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        result = client.verify_invoice(args.invoice_id)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except PayGateError as exc:
        print(f"paygate: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())