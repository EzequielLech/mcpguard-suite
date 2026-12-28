# Billing & licensing ($0 infra)

## What exists here

| File | Purpose |
| --- | --- |
| `paygate.py` | Client for the merchant's PayGate USDT API: create a hosted invoice, read it, verify it. Non-custodial: funds go directly to the merchant wallet. |
| `issue_license.py` | Vendor-only: signs an `MCPG1…` Ed25519 license for a buyer/team after payment is confirmed. |
| `keys/private_seed.hex` | **Private signing seed. Gitignored. Never commit, never upload.** |
| `suite/` | The product. `mcpguard license create` does the same job with the same key. |

## Flow

```
Buyer lands on landing/ -> clicks "Buy Pro"
        |
        +-- Card  -> Polar.sh (Merchant of Record, $0 fixed platform fee) -> Polar webhook -> you
        +-- USDT  -> paygate.py create --amount-usd 19 --network <chain> --wallet <merchant wallet>
                     -> buyer pays the invoice directly to the wallet (no custody)
                     -> confirm via GET /api/v1/paygate/invoices/{id}/verify (or webhook)
                           |
                           v
        issue_license.py --features ... --holder buyer@example.com --out key.txt
                           |
                           v
        Buyer runs: mcpguard license info   (or sets MCPG_LICENSE)
```

`paygate.py` talks to the endpoint shape used by the merchant app
(`POST /api/v1/paygate/invoices` -> `{checkout_url, invoice}`,
`GET /api/v1/paygate/invoices/{id}/verify`). Set `PAYGATE_BASE_URL` (and
`PAYGATE_API_KEY` if required) before using it.

```bash
export PAYGATE_BASE_URL="https://your-paygate-host"
python billing/paygate.py create \
  --title "mcpguard Pro - buyer@example.com" \
  --amount-usd 19 \
  --network tron_trc20 \
  --wallet "T..." 
```

## Polar.sh (card payments)

Polar.sh is a Merchant of Record: they handle tax/cards, you keep a high
majority, and there is **no monthly fee at the Free/indie tier**. Use it as the
checkout link on the landing page for card buyers, and keep PayGate USDT for
crypto buyers. Either way the deliverable is the same: an `MCPG1…` key.

Polar also gives you a hosted checkout + webhook endpoint; verify the webhook
signature before fulfilling, and treat "email received" as a hint, not proof.

## License format

```
MCPG1.<base64url(payload_json)>.<base64url(ed25519_signature)>
```

Payload: `{"v":1,"tier":"pro","features":[...],"holder":"...","issued":"YYYY-MM-DD","expires":null|"YYYY-MM-DD"}`.

Verification is offline and uses the public key compiled into
`mcpguard/license.py`. Unknown features are ignored, not granted; expired
licenses are rejected with an actionable message.

## Security rules (non-negotiable)

1. `keys/private_seed.hex` is **not** committed (`.gitignore`). If it leaks:
   generate a new keypair (`mcpguard license keygen`), update
   `VENDOR_PUBLIC_KEY_HEX`, ship a new release, and tell buyers to re-issue.
2. Never log full license keys in shared channels; mask them
   (`MCPG1.abcd…wxyz`).
3. Do not issue licenses from a CI runner with long-lived keys. Issue from a
   trusted machine or a secrets manager with short-lived access.
4. The free CLI never needs the private key. If a build contains it, the build
   is compromised.

## Local testing without money

```bash
# Dry-run the CLI (no network)
python billing/paygate.py create --help

# Issue and verify a license against the real vendor key
export MCPG_VENDOR_KEY_FILE="D:/agent web3/billing/keys/private_seed.hex"
python billing/issue_license.py --features reports --holder test@example.com --out /tmp/key.txt
python -m mcpguard license verify "$(cat /tmp/key.txt)"
```