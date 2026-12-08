#!/usr/bin/env python3
"""Ask an OpenData x402 endpoint for its price without paying.

The first request carries no payment, so the server answers 402 with the
quote in the PAYMENT-REQUIRED header. Nothing is signed and nothing is spent.

    python quote.py booking-com search '{"destination": "Paris", "maxResults": 5}'
"""
import argparse
import base64
import json
import sys
import urllib.error
import urllib.request

BASE = "https://x402.opendata.best"
USDC_DECIMALS = 6
NETWORK_NAMES = {
    "eip155:8453": "Base",
    "eip155:137": "Polygon",
    "eip155:42161": "Arbitrum",
    "eip155:143": "Monad",
    "eip155:480": "World Chain",
    "solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp": "Solana",
}


def get_quote(site: str, op: str, body: dict, src: str) -> dict:
    url = f"{BASE}/s/{site}/v1/{op}?src={src}"
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"content-type": "application/json", "user-agent": "opendata-x402-examples/quote"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raise SystemExit(f"expected 402, got {resp.status}; no payment was made")
    except urllib.error.HTTPError as err:
        if err.code != 402:
            raise SystemExit(f"HTTP {err.code}: {err.read()[:300]!r}")
        header = err.headers.get("PAYMENT-REQUIRED")
        if header:
            return json.loads(base64.b64decode(header))
        return json.loads(err.read())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("site", help="site slug, e.g. booking-com")
    ap.add_argument("op", help="operation, e.g. search")
    ap.add_argument("body", help="JSON request body")
    ap.add_argument("--src", default="kaneliu120-blog", help="referral tag added as ?src=")
    args = ap.parse_args()

    quote = get_quote(args.site, args.op, json.loads(args.body), args.src)
    print(quote["resource"]["description"])
    print()
    print(f"{'scheme':<7} {'network':<12} {'max charge (USDC)':>18}")
    for acc in quote["accepts"]:
        usdc = int(acc["amount"]) / 10**USDC_DECIMALS
        name = NETWORK_NAMES.get(acc["network"], acc["network"])
        print(f"{acc['scheme']:<7} {name:<12} {usdc:>18.6f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
