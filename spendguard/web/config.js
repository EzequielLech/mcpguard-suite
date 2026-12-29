// Buy links. Leave empty to show the invoice-request flow (no dead buttons).
window.SPENDGUARD_LINKS = {
  pro: "",
  audit: "",
};

// Buyer-facing USDT payment details. Public receive address only.
window.SPENDGUARD_PAYMENT = {
  network: "Solana (SPL)",
  wallet: "JBvGmYoophhPosKRcN4V7DyXgwtdoNJE1oEbbWvxBTCu",
  solscan: "https://solscan.io/address/JBvGmYoophhPosKRcN4V7DyXgwtdoNJE1oEbbWvxBTCu",
  supports: "Manual on-chain verification. No automated webhook yet; we reply in the confirmation issue.",
  pro: { usd: 49, label: "SpendGuard Pro Self-Host" },
  audit: { usd: 150, label: "MCP Audit & Fix 48h" },
  issueUrl: "https://github.com/EzequielLech/mcpguard-suite/issues/new",
};

// Backwards-compatible aliases (app.js prefers SPENDGUARD_PAYMENT).
window.SPENDGUARD_WALLET = window.SPENDGUARD_PAYMENT.wallet;
window.SPENDGUARD_NETWORK_HINT = window.SPENDGUARD_PAYMENT.network;