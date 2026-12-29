# Prevent AI agent infinite-loop spend

**Target:** `prevent AI agent infinite loop spend`, `stop agent loop crypto`, `agent loop guard`
**Read time:** ~6 minutes
**Stack:** any LLM/agent framework that can call a paid tool; Solana/EVM wallets; USD or USDT accounting.

An agent loop is cheap to start and expensive to finish. The first repeated call looks like normal retries. By the third or fourth call, the model has burned the same context, the same arguments, and often the same real money. SpendGuard detects the pattern deterministically and gives you a policy diff instead of a vibe.

## Why loops cost real money

A loop is usually the same tool call repeated with the same or near-same arguments inside a short window. If the tool executes, every repeat is a charge. The cost is not just the last call:

- 8 calls × $0.40 = $3.20 observed.
- If the pattern continues 20 times at the same average, the projected exposure is $8.00 for the loop alone.
- A 6-call API burst at $180 each is $1,080 before the daily cap even matters.
- A single $200 transfer to a non-allowlisted address is critical regardless of how small the rest of the run is.

The dashboard's `loop_infinite.json` sample shows the first case: 8 identical $0.40 transfers. The engine marks the repeats after the third as `BLOCKED` with reason `loop`, and the exposure includes a 20× projection of the loop average. The observed total is $3.20; the reported exposure is $10.40 because it adds the blocked events and the loop projection. That number is a risk estimate, not a bank statement.

## How SpendGuard decides

The engine is deterministic and stdlib-only. It applies:

1. **Loop rule:** 3 or more events with the same `tool` + `args_hash` inside 60 seconds. The optional `burncap` detector is used when importable; the stricter result wins, so the output does not depend on whether that package is installed.
2. **Per-call cap:** one event above the configured `per_call_cap_usd`.
3. **Per-tool cap:** one event above the configured per-tool cap.
4. **Daily cap:** cumulative spend above the configured daily cap; at 90% of the cap it is a `WARN` (`daily_cap_near`), above the cap it is `BLOCKED` (`daily_cap`).
5. **Destination/chain allowlist:** a transfer to a non-allowlisted address or chain is `BLOCKED` (`destination_not_allowed` / `chain_not_allowed`).
6. **Policy diff:** a recommended safe policy with caps, blocked destinations, and a `loop_guard` rule when loops were seen.

The result is JSON or Markdown. The browser runs the same rules locally; the Python CLI runs the same engine. The 15 tests include Python/Node parity on the three fixtures.

## Run the 5-minute check

Open the [SpendGuard dashboard](https://web-seven-kappa-68.vercel.app/) and click **Try the 8-transfer loop**. You should see:

- exposure around **$10.40**,
- risk **high**,
- **1** loop,
- 6 blocked events,
- a policy diff that adds a `loop_guard` rule and a per-tool cap.

Then load `risky_cap.json`: six $180 API calls. The sixth crosses the $1,000 daily cap and is `BLOCKED`; the first five are `WARN` because cumulative spend reaches 90% of the cap. Then load `invalid_destination.json`: a $200 transfer to `0xbbbb...` is `BLOCKED` while the two $20 transfers to the allowlisted address pass.

You can also paste your own JSON:

```json
{
  "config": {
    "daily_cap_usd": 50,
    "per_call_cap_usd": 10,
    "allowed_destinations": ["0x1111111111111111111111111111111111111111"],
    "allowed_chains": ["ethereum"]
  },
  "events": [
    {"ts": "2026-12-28T10:00:00Z", "tool": "transfer", "chain": "ethereum",
     "to": "0x1111111111111111111111111111111111111111",
     "amount_usd": 0.4, "args_hash": "0xaaaa"},
    {"ts": "2026-12-28T10:00:05Z", "tool": "transfer", "chain": "ethereum",
     "to": "0x1111111111111111111111111111111111111111",
     "amount_usd": 0.4, "args_hash": "0xaaaa"},
    {"ts": "2026-12-28T10:00:10Z", "tool": "transfer", "chain": "ethereum",
     "to": "0x1111111111111111111111111111111111111111",
     "amount_usd": 0.4, "args_hash": "0xaaaa"}
  ]
}
```

The third event is the loop trigger. From the CLI:

```bash
python cli.py analyze fixtures/loop_infinite.json --format markdown
```

## Fix the loop, then fix the policy

A detector is not a complete control. Do all four:

1. **Bound the loop at the source.** Set a maximum iteration/step count, a wall-clock timeout, and an idempotency key for side effects. If the agent retries, it should retry with a new decision, not replay the same tool call.
2. **Add a loop guard.** The engine recommends `loop_guard: {window_sec: 60, repeats: 2}` when a loop is found; the detector itself uses 3 repeats. Use the stricter value in your runtime if your framework supports it.
3. **Cap the blast radius.** Set per-call, per-tool, and daily caps. A per-call cap alone does not stop 100 small calls; a daily cap alone does not stop one large call. Use both.
4. **Allowlist destinations and chains.** For payments, allow only addresses and chains the agent is supposed to use. Add the observed bad addresses to `blocked_destinations` and keep the allowlist explicit.

The dashboard's **Safe Policy** and **Copy CLI Command** buttons give you the exact JSON/command to start from. The safe policy is a recommendation, not a substitute for your framework's runtime guards.

## Checklist before an agent touches money

- [ ] Maximum steps/iterations and a hard timeout.
- [ ] Idempotency keys for retries; no replay of the same side effect.
- [ ] Per-call, per-tool, and daily caps in USD; review them after the first real run.
- [ ] Explicit destination/chain allowlist; no wildcard for payments.
- [ ] A kill switch that a human or a separate process can trigger.
- [ ] Alerts on `WARN` (near-cap) and `BLOCKED` (loop/cap/destination), not just on final reports.
- [ ] Logs with `args_hash`, tool, chain, destination, amount, and timestamp; redact keys/tokens.
- [ ] A human approval step above a threshold you can tolerate losing.
- [ ] A test that reproduces the loop before you enable autonomous spending.

## What this guide does not claim

SpendGuard does not sign transactions, move funds, or replace your wallet approvals. It does not guarantee profitability or predict future spend. It only analyzes the JSON/config you provide. If your agent executes payments outside the logged path, the analyzer cannot see them; instrument the execution path first.

## Try it or get it reviewed

- **Free:** [Open the SpendGuard dashboard](https://web-seven-kappa-68.vercel.app/) and run the three samples.
- **Pro $49:** offline CLI + engine + source archive, unlimited scans, offline Ed25519 license. The browser dashboard stays free.
- **Audit $150:** [MCP Audit & Fix 48h](https://web-seven-kappa-68.vercel.app/#view-remediate) — send your repo/URL or config bundle; get a written report with findings, severity, deterministic fixes, and one follow-up within 48h of scope confirmation.

If you are shipping an agent with real money and you do not have a loop test yet, the audit is the faster path. Pay is USDT (Solana SPL) to a public address; the checkout panel shows the exact amount, address, refund policy, and the confirmation-issue flow.