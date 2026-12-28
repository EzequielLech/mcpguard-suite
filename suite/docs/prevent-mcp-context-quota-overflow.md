# Prevent MCP context / quota overflow in agent sessions

Symptom: a tool returns a huge payload (test output, logs, a big `cat`), the
agent's context fills up, the session gets slow or the provider denies the
request, and you cannot tell which call consumed the budget.

`mcpguard quota` (QuotaGuard) compresses tool output before it reaches context,
keeps an append-only ledger, and can enforce a daily budget. It is designed to
be **fail-open**: if something unexpected fails, the original output is passed
through unchanged and the error goes to stderr, so a compression bug cannot
break your session.

---

## 1. Install/attach the hook

```bash
mcpguard quota init
mcpguard quota snippet
```

`init` writes a sample config; `snippet` prints copy-paste hook blocks for
Claude Code / Codex / OpenCode. Attach the hook to the tool-call event so
output passes through the compressor before it hits context.

## 2. Use the hook

Manual/CLI use (stdin in, compressed stdout out):

```bash
python -m quotaguard hook --tool bash --task my-task < some-output.txt
```

Flags:

- `--tool` — tool name recorded in the ledger/artifact filename
- `--task` — task id for aggregation (default `default`)
- `--strict` — exit `2` when a budget is `EXCEEDED` (otherwise the hook stays
  fail-open and exits `0`)

In a real hook wiring, the command reads the tool result from stdin and writes
the compacted result to stdout, so the agent sees the compacted payload.

## 3. Understand the budget

QuotaGuard tracks a daily budget (default demonstrated at 700 units in the
repo README) and logs a warning when usage approaches it, e.g.:

```
[QuotaGuard] WARN: daily budget 634 / 700 (90.6%) [WARN]
```

`--strict` turns an exceeded budget into exit `2` so your orchestration can react
instead of silently continuing.

Compression is an estimate (`ceil(chars/4)` for tokens) — it is a guardrail and
a budget tool, not an exact tokenizer.

## 4. Inspect and clean up

```bash
mcpguard quota report
mcpguard quota clean
```

`report` prints the ledger summary: tokens seen/compressed/saved per tool, daily
budget, and the top tools. `clean` removes artifacts older than the configured
retention.

Artifacts (full outputs you truncated) are stored under the configured artifacts
directory so nothing is lost; the hook only changes what goes to context.

## 5. Practical policy

- Set a budget that matches your plan/context window, not a fixed magic number.
- Compress the noisy outputs (test logs, build output, large file reads) and
  leave small outputs alone — compression should not trigger when it is not
  needed.
- Keep `--strict` for CI/orchestration, off for interactive sessions where you
  prefer fail-open.
- Treat the ledger as a monitoring signal: if one tool dominates, fix that tool
  (narrow the command, paginate, filter) rather than only compressing it.
- Do not commit artifacts or ledgers with sensitive data; keep them local and
  gitignored.

## 6. Verify

```bash
mcpguard quota doctor
mcpguard doctor
```

The aggregate doctor runs every tool in the suite and shows whether each one is
healthy.

---

## Related

- Suite: https://github.com/EzequielLech/mcpguard-suite
- Live landing: https://landing-three-coral-17.vercel.app
- `mcpguard quota --help` for subcommands (`init`, `hook`, `report`, `clean`,
  `snippet`, `doctor`).