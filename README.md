# opendata-x402-examples

Small, runnable examples for [OpenData Shop](https://x402.opendata.best) data endpoints that are paid per row over [x402](https://x402.org).

Every endpoint answers an unpaid request with HTTP 402 and a price quote. You can read the quote for free, decide, and only then pay. Calls that return 0 rows or fail are never charged. With the `upto` scheme you pay only for rows actually delivered.

A weekly write-up that uses these scripts: [x402 weekly](https://kaneliu120.github.io/x402-weekly/).

## Scripts

| File | What it does | Status |
|---|---|---|
| [`python/quote.py`](python/quote.py) | Sends an unpaid request and prints the 402 quote for every accepted network. Standard library only; signs nothing, spends nothing. | Tested against the live API |
| [`python/compare.py`](python/compare.py) | Compares two Booking.com pulls of the same stay and prints price changes per hotel. Reads the free sample CSV or saved JSON. | Tested offline |
| [`python/rank_repos.py`](python/rank_repos.py) | Merges GitHub repository searches, drops duplicates, ranks by stars and shows stars per day since creation. Can write a copy with public fields only. | Tested offline |
| [`python/fetch_paid.py`](python/fetch_paid.py) | Pays with the official x402 Python SDK (`upto` on Base, with a per-payment spending cap) and saves the rows. `--quote-only` stops at the price. | Same SDK calls paid live on 2026-12-16 (x402 2.31, week 51 data) |

## Quick start: read a price for free

```bash
cd python
python3 quote.py booking-com search \
  '{"destination": "Paris", "checkin": "2027-01-15", "checkout": "2027-01-17", "maxResults": 5}'
```

```text
scheme  network       max charge (USDC)
upto    Base                   0.025000
exact   Base                   0.025000
...
```

Any site and operation from the per-site specs works the same way, for example `github-com search '{"query": "language:python web crawler", "maxResults": 3}'`.

## Paying (example code)

```bash
pip install -r python/requirements.txt
export EVM_PRIVATE_KEY=0x...   # a wallet with a little USDC on Base; never commit it
python3 python/fetch_paid.py booking-com search '{"destination": "Paris", "maxResults": 5}' --max-usd 0.05 --out paris.json
```

The SDK refuses to sign any single payment above `--max-usd`.

- `requirements.txt` installs `x402[httpx,evm,extensions]`: the `upto` scheme needs the extensions extra.
- A new wallet needs no Permit2 approval and no ETH: the script signs with `EthAccountSignerWithRPC`, which reads the chain (`--rpc-url`, default `https://mainnet.base.org`) so the SDK can sign the gasless EIP-2612 permit the server offers for the quoted amount.
- Add `--quote-only` to print the 402 price and stop; nothing is signed and no key is needed.

## Where to find endpoints

- Per-site OpenAPI: `https://x402.opendata.best/s/<site>/openapi.json`, e.g. [booking-com](https://x402.opendata.best/s/booking-com/openapi.json)
- MCP (Streamable HTTP): `https://x402.opendata.best/mcp`
- Agent-readable overview: [llms.txt](https://x402.opendata.best/llms.txt)

## The `src` tag

Example URLs carry `?src=kaneliu120-blog`. It only tells us which tutorial a call came from. Change or remove it with `--src`.

## Weekly data

`weekly/<year>-w<week>-<topic>/` holds the inputs and data behind each weekly post. `weekly/2026-w50-paris-hotels/data/2026-11-26-sample.csv` is the free public sample from [OpenData Shop](https://shop.opendata.best/samples/booking-hotels-list.csv).

## License

MIT
