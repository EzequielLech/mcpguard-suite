// Buy links. Leave empty to show the invoice-request flow (no dead buttons).
window.SPENDGUARD_LINKS = {
  pro: "",
  audit: "",
};

// Buyer-facing USDT payment details. ONLY a public wallet address belongs here.
// Leave network/wallet empty until you confirm them: the UI then shows a clear
// "not configured" state instead of a fake address.
window.SPENDGUARD_PAYMENT = {
  network: "",        // e.g. "TRC20 (Tron)", "Base", "Ethereum", "Arbitrum"
  wallet: "",         // public USDT address (never a private key/seed)
  pro: { usd: 49, label: "SpendGuard Pro Self-Host" },
  audit: { usd: 150, label: "MCP Audit & Fix 48h" },
  issueUrl: "https://github.com/EzequielLech/mcpguard-suite/issues/new",
};

// Backwards-compatible aliases (app.js prefers SPENDGUARD_PAYMENT).
window.SPENDGUARD_WALLET = window.SPENDGUARD_PAYMENT.wallet;
window.SPENDGUARD_NETWORK_HINT = window.SPENDGUARD_PAYMENT.network;
