# USDT spend cap for web3 AI agents

**Target:** `USDT spend cap AI agent`, `Solana USDT agent limit`, `MCP agent budget USDT`
**Read time:** ~7 minutes
**Stack:** agents that call paid tools or transfer USDT; Solana SPL, ERC-20, or TRC-20 depending on the wallet.

A USDT cap is not one number. It is a set of limits that answer four questions: how much can one call spend, how much can one tool spend, how much can the agent spend today, and where can the money go. If you only set a daily cap, a single large call or a loop of small calls can still breach your tolerance.

## Why USDT is different

USDT is a stablecoin, but the transfer is still on-chain and irreversible. A wrong address, a wrong network, or a repeated call is not a refundable UI action. The agent may also see prices in USD while the wallet holds a token with its own decimals and mint; a USD budget is a policy, not an automatic on-chain invariant.

Practical consequences:

- **Network matters more than the ticker.** A Solana SPL USDT address, an Ethereum ERC-20 address, and a Tron TRC-20 address are different rails. Sending on the wrong network can lose the funds. SpendGuard's checkout is Solana (SPL) USDT; the analyzer is chain-agnostic and reads the `chain` and `to` fields you provide.
- **USD amounts need a source.** The engine uses `amount_usd` from the event. If your logger estimates USD differently from the treasury/swap venue, the cap is only as good as that estimate.
- **Caps block, they do not recover.** A blocked transaction should stop before execution if the enforcement is in the execution path. If the agent already sent, the analyzer can only document the exposure; on-chain transfers are final.
- **Small repeats are the dangerous pattern.** A $2 cap and 100 calls is $200; a daily cap may catch it later, after the money left. Use per-tool/per-call caps plus velocity/loop rules.

## Cap structure

Use all of these where the execution path supports them:

| Limit | Purpose | Example |
| --- | --- | --- |
| Per-call | Stop one oversized action | $25 |
| Per-tool | Stop one tool from dominating | $100/day for `transfer` |
| Daily/run | Stop a runaway run | $500/day, $250/run |
| Destination allowlist | Stop payments to unknown addresses | Only treasury/verified addresses |
| Chain allowlist | Stop cross-network mistakes | `solana` only, or explicit list |
| Loop/velocity | Stop repeated calls | 3 repeats/60s, or 2 in the safe policy |
| Human approval | Stop above a threshold | > $250 requires approval |

The exact values depend on your runway, the cost of a mistake, and the agent's job. Start with a per-call cap below the largest loss you can tolerate without escalation, a daily cap at a fraction of daily treasury flow, and a per-tool cap for the tool that most often loops. Then tighten after the first real run using the policy diff.

Example input:

```json
{
  "config": {
    "daily_cap_usd": 500,
    "per_call_cap_usd": 25,
    "per_tool_caps_usd": {"transfer": 100, "api_call": 80},
    "allowed_destinations": ["TYourTreasuryAddressLikeThis"],
    "allowed_chains": ["solana"]
  },
  "events": [
    {"ts": "2026-12-28T12:00:00Z", "tool": "transfer", "chain": "solana",
     "to": "TYourTreasuryAddressLikeThis", "amount_usd": 20, "args_hash": "0xabc"},
    {"ts": "2026-12-28T12:01:00Z", "tool": "transfer", "chain": "solana",
     "to": "TYourTreasuryAddressLikeThis", "amount_usd": 20, "args_hash": "0xabc"},
    {"ts": "2026-12-28T12:02:00Z", "tool": "transfer", "chain": "solana",
     "to": "TUnknownAddressLikeThis", "amount_usd": 200, "args_hash": "0xdef"}
  ]
}
```

The third event should be `BLOCKED` for `destination_not_allowed`; the repeated first two may also be flagged by the loop rule if they share the same `args_hash` inside the window. The dashboard's `invalid_destination.json` is the Ethereum version of this pattern.

Run it:

```bash
python cli.py analyze fixtures/invalid_destination.json --format markdown
```

Or paste the JSON into the [free dashboard](https://web-seven-kappa-68.vercel.app/). The output gives exposure, risk, per-event status, the policy diff, and a safe policy you can copy.

## Solana/USDT operational notes

- **Use a treasury-separated wallet.** The agent's hot wallet should hold only what the current run can spend. A cap on paper does not help if the wallet contains the whole treasury.
- **Verify the mint and decimals.** USDT on Solana is a specific token mint; another token can use the same ticker. Check the mint/decimals for the asset you are moving, and log the mint/asset alongside the amount.
- **Check the network before sending.** The checkout says Solana (SPL). If your buyer's wallet is on Ethereum or Tron, the address/network will not match. Do not bridge or send blindly to "fix" it.
- **Record the tx hash and sender wallet.** The confirmation issue asks for both. That is what makes manual on-chain verification possible.
- **Have a recovery plan.** For a wrong send, contact the exchange/merchant/custicer immediately with the tx hash; there is no generic undo. For a compromised key, move remaining funds and rotate keys; do not wait for a report.

## What the analyzer does and does not do

It reads JSON/config and applies rules. It does not call your wallet, sign, broadcast, or reconcile on-chain balances. It does not know the real USD value of a token unless your event includes `amount_usd` or your logging layer supplies it. It does not replace permit2/allowlists, exchange whitelists, or treasury policy. It is a deterministic guard rail for the data you feed it.

For a live agent, the strongest pattern is: the executor enforces the caps before it calls the chain, the logger emits every attempted action, and SpendGuard reviews the log and the config. The dashboard's **Remediate** view gives you the policy diff and a CLI command; the audit can help you place the controls in your actual setup.

## Get the cap reviewed

- **Free:** [Open the dashboard](https://web-seven-kappa-68.vercel.app/) and test your own JSON or one of the three samples.
- **Pro $49:** offline CLI + engine + source archive, unlimited scans, offline license. The browser stays free.
- **Audit $150:** [MCP Audit & Fix 48h](https://web-seven-kappa-68.vercel.app/#view-remediate) — send your repo/URL or config bundle, including the agent framework, chains, wallets/allowlists, and key workflows. You get a written report with findings, severity, deterministic fixes, and one follow-up within 48h of scope confirmation.

Pay is USDT (Solana SPL) to a public address. The checkout panel shows the amount, network, address with a Solscan link, the step-by-step confirmation flow, and the refund policy. If you need an invoice/receipt, copy the invoice request and include it in the issue.