"""Issue an offline license after a payment is verified.

Vendor-only tool. Never run this on a public web server with the private key in
the environment; keep the seed offline (password manager / air-gap machine).

Flow:
  1. Create an invoice with paygate.py (or Polar.sh for cards).
  2. Confirm payment out-of-band or via webhook/verify.
  3. Run this script with the buyer's details.
  4. Send the resulting MCPG1... key to the buyer.

The license is self-contained: it carries the features and expiry, signed by the
vendor Ed25519 key. The buyer never needs to call home.
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "suite"))

from mcpguard.license import (  # noqa: E402
    PRO_FEATURES,
    LicenseError,
    load_vendor_seed,
    make_license,
    parse_license,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="issue_license", description="Issue an MCPG1 license (vendor-only).")
    parser.add_argument("--features", required=True, help=f"comma-separated subset of {sorted(PRO_FEATURES)} or 'all'")
    parser.add_argument("--holder", required=True, help="buyer/team label (e.g. email or company)")
    parser.add_argument("--expires", default="", help="ISO date (YYYY-MM-DD) or empty for never")
    parser.add_argument("--out", help="write the key to this file instead of stdout")
    args = parser.parse_args(argv)

    features = set() if args.features.lower() == "all" else {f.strip() for f in args.features.split(",") if f.strip()}
    unknown = features - PRO_FEATURES
    if unknown:
        print(f"unknown features: {sorted(unknown)}", file=sys.stderr)
        return 2
    if not features:
        print("no features selected", file=sys.stderr)
        return 2

    try:
        seed = load_vendor_seed()
    except LicenseError as exc:
        print(f"vendor key error: {exc}", file=sys.stderr)
        return 2
    if not seed:
        print(
            "no vendor signing key: set MCPG_VENDOR_KEY_HEX or MCPG_VENDOR_KEY_FILE "
            "(billing/keys/private_seed.hex is local-only and gitignored)",
            file=sys.stderr,
        )
        return 2

    try:
        key = make_license(features, holder=args.holder, expires=args.expires or None, seed=seed)
    except LicenseError as exc:
        print(f"cannot issue license: {exc}", file=sys.stderr)
        return 2

    # Sanity-check before handing it over.
    parse_license(key)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(key + "\n")
        print(f"license written to {args.out}")
    else:
        print(key)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())