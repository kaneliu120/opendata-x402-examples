#!/usr/bin/env python3
"""Buy a few rows from an OpenData x402 endpoint and save them.

Uses the official x402 Python SDK (tested with x402 2.31). Read it before you
use it, and start with a small --max-usd.

Pays in USDC on Base with the x402 "upto" scheme: you sign for at most the
quoted amount and are charged only for rows actually delivered. Calls that
return 0 rows or fail are not charged.

A new wallet needs no Permit2 approval and no ETH for gas: the signer reads
the chain (--rpc-url, default the public Base RPC), so the SDK can sign the
gasless EIP-2612 permit the server offers for exactly the quoted amount.

    export EVM_PRIVATE_KEY=0x...     # a wallet holding a little USDC on Base
    python fetch_paid.py booking-com search \
        '{"destination": "Paris", "checkin": "2027-01-15", "checkout": "2027-01-17", "maxResults": 5}' \
        --max-usd 0.05 --out paris.json

Add --quote-only to stop at the 402 price: nothing is signed or paid, and no
key is needed. quote.py does the same with the standard library only.
"""
import argparse
import asyncio
import base64
import json
import os
import sys

import httpx
from eth_account import Account
from x402 import prefer_network, prefer_scheme, x402Client
from x402.http import x402HTTPClient
from x402.http.clients import x402HttpxClient
from x402.mechanisms.evm import EthAccountSignerWithRPC
from x402.mechanisms.evm.exact.register import register_exact_evm_client
from x402.mechanisms.evm.upto.client import UptoEvmScheme as UptoEvmClientScheme

BASE = "https://x402.opendata.best"
BASE_MAINNET = "eip155:8453"
BASE_RPC = "https://mainnet.base.org"


def build_client(private_key: str, max_usd: float, rpc_url: str = BASE_RPC) -> x402Client:
    # The SDK refuses any single payment above max_amount_per_payment, so a
    # typo in maxResults cannot drain the wallet.
    client = x402Client().set_spend_controls({"max_amount_per_payment": f"${max_usd}"})
    # EthAccountSignerWithRPC (not EthAccountSigner): it can read the token's
    # permit nonce, so a wallet without a Permit2 approval still pays.
    signer = EthAccountSignerWithRPC(Account.from_key(private_key), rpc_url=rpc_url)
    # The SDK ships no register helper for upto; register its client scheme
    # the way register_exact_evm_client does for exact.
    client.register("eip155:*", UptoEvmClientScheme(signer))
    register_exact_evm_client(client, signer)
    client.register_policy(prefer_network(BASE_MAINNET))
    client.register_policy(prefer_scheme("upto"))
    return client


def quote_only(site: str, op: str, body: dict, src: str) -> int:
    """The unpaid first request: print the 402 price and stop."""
    url = f"{BASE}/s/{site}/v1/{op}?src={src}"
    resp = httpx.post(url, json=body, timeout=30)
    if resp.status_code != 402:
        raise SystemExit(f"expected 402, got HTTP {resp.status_code}: {resp.text[:300]}")
    header = resp.headers.get("PAYMENT-REQUIRED")
    quote = json.loads(base64.b64decode(header)) if header else resp.json()
    for acc in quote["accepts"]:
        print(f"{acc['scheme']:<6} {acc['network']:<14} max {int(acc['amount']) / 1e6:.6f} USDC")
    print("quote only: nothing signed, nothing paid")
    return 0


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
    ap.add_argument("--rpc-url", default=os.environ.get("BASE_RPC_URL", BASE_RPC),
                    help="Base RPC the signer reads (default $BASE_RPC_URL or the public Base RPC)")
    ap.add_argument("--quote-only", action="store_true", help="print the 402 price and stop; no key, no payment")
    args = ap.parse_args()

    if args.quote_only:
        return quote_only(args.site, args.op, json.loads(args.body), args.src)

    key = os.environ.get("EVM_PRIVATE_KEY")
    if not key:
        raise SystemExit("set EVM_PRIVATE_KEY to a wallet with USDC on Base")

    result, receipt = asyncio.run(
        fetch(args.site, args.op, json.loads(args.body), args.src, build_client(key, args.max_usd, args.rpc_url))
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
