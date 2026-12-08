#!/usr/bin/env python3
"""Buy a few rows from an OpenData x402 endpoint and save them.

Example code. It follows the official x402 Python SDK examples, but it has not
been run end-to-end against a live payment. Read it before you use it, and
start with a small --max-usd.

Pays in USDC on Base with the x402 "upto" scheme: you sign for at most the
quoted amount and are charged only for rows actually delivered. Calls that
return 0 rows or fail are not charged.

    export EVM_PRIVATE_KEY=0x...     # a wallet holding a little USDC on Base
    python fetch_paid.py booking-com search \
        '{"destination": "Paris", "checkin": "2027-01-15", "checkout": "2027-01-17", "maxResults": 5}' \
        --max-usd 0.05 --out paris.json

Run quote.py first to see the price without paying.
"""
import argparse
import asyncio
import json
import os
import sys

from eth_account import Account
from x402 import prefer_network, prefer_scheme, x402Client
from x402.http import x402HTTPClient
from x402.http.clients import x402HttpxClient
from x402.mechanisms.evm import EthAccountSigner
from x402.mechanisms.evm.exact.register import register_exact_evm_client
from x402.mechanisms.evm.upto.register import register_upto_evm_client

BASE = "https://x402.opendata.best"
BASE_MAINNET = "eip155:8453"


def build_client(private_key: str, max_usd: float) -> x402Client:
    # The SDK refuses any single payment above max_amount_per_payment, so a
    # typo in maxResults cannot drain the wallet.
    client = x402Client().set_spend_controls({"max_amount_per_payment": f"${max_usd}"})
    signer = EthAccountSigner(Account.from_key(private_key))
    register_upto_evm_client(client, signer)
    register_exact_evm_client(client, signer)
    client.register_policy(prefer_network(BASE_MAINNET))
    client.register_policy(prefer_scheme("upto"))
    return client


async def fetch(site: str, op: str, body: dict, src: str, client: x402Client) -> tuple[dict, dict | None]:
    url = f"{BASE}/s/{site}/v1/{op}?src={src}"
    async with x402HttpxClient(client, timeout=90) as http:
        resp = await http.post(url, json=body)
        await resp.aread()
    if resp.status_code != 200:
        raise SystemExit(f"HTTP {resp.status_code}: {resp.text[:300]}")
    try:
        receipt = x402HTTPClient(client).get_payment_settle_response(lambda name: resp.headers.get(name))
        receipt = receipt.model_dump(mode="json")
    except ValueError:
        receipt = None
    return resp.json(), receipt


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("site", help="site slug, e.g. booking-com")
    ap.add_argument("op", help="operation, e.g. search")
    ap.add_argument("body", help="JSON request body")
    ap.add_argument("--max-usd", type=float, default=0.05, help="refuse to sign for more than this (default 0.05)")
    ap.add_argument("--src", default="kaneliu120-blog", help="referral tag added as ?src=")
    ap.add_argument("--out", help="write the rows to this JSON file")
    args = ap.parse_args()

    key = os.environ.get("EVM_PRIVATE_KEY")
    if not key:
        raise SystemExit("set EVM_PRIVATE_KEY to a wallet with USDC on Base")

    result, receipt = asyncio.run(
        fetch(args.site, args.op, json.loads(args.body), args.src, build_client(key, args.max_usd))
    )
    rows = result.get("rows", [])
    pay = (result.get("meta") or {}).get("payment") or {}
    print(f"rows delivered: {result.get('rowsDelivered', len(rows))}, billed: {result.get('rowsBilled')}")
    if pay:
        print(f"quoted {pay.get('quotedMicrousd', 0) / 1e6:.6f} USDC, "
              f"settled {pay.get('settledMicrousd', 0) / 1e6:.6f} USDC on {pay.get('network')}")
        print(f"transaction: {pay.get('transaction')}")
    elif receipt:
        print(f"receipt: {json.dumps(receipt)}")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
        print(f"saved {len(rows)} rows to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
