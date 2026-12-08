#!/usr/bin/env python3
"""Compare two Booking.com pulls for the same stay and print price changes.

Each file can be the free sample CSV or the JSON saved by fetch_paid.py.

    python compare.py data/2026-11-26-sample.csv data/2026-12-08.json
"""
import csv
import json
import sys


def load(path: str) -> dict[str, dict]:
    if path.endswith(".csv"):
        with open(path, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    else:
        with open(path, encoding="utf-8") as fh:
            rows = json.load(fh).get("rows", [])
    return {(r.get("hotelId") or r.get("name")): r for r in rows}


def price(row: dict) -> float | None:
    try:
        return float(row.get("totalPrice") or row.get("price"))
    except (TypeError, ValueError):
        return None


def main(old_path: str, new_path: str) -> int:
    old, new = load(old_path), load(new_path)
    print(f"{'hotel':<48} {'before':>9} {'now':>9} {'change':>8}")
    for key in sorted(old.keys() | new.keys(), key=lambda k: (new.get(k) or old.get(k))["name"]):
        a, b = old.get(key), new.get(key)
        name = (b or a)["name"][:48]
        pa, pb = price(a) if a else None, price(b) if b else None
        change = f"{(pb - pa) / pa:+.1%}" if pa and pb else "-"
        fmt = lambda p: f"{p:9.0f}" if p is not None else f"{'-':>9}"
        print(f"{name:<48} {fmt(pa)} {fmt(pb)} {change:>8}")
    currencies = {r.get("currency") for r in [*old.values(), *new.values()]} - {None, ""}
    print(f"\nprices are whole-stay totals in {', '.join(sorted(currencies)) or 'the source currency'}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
