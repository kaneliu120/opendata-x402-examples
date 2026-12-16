#!/usr/bin/env python3
"""Rank GitHub repository rows by stars and show how fast they got them.

Reads one or more JSON files returned by the github-com search endpoint
(either the full response with a "rows" list, or a bare list of rows),
drops duplicates, and prints the repositories ordered by stars.

    python rank_repos.py crawler.json scraper.json
    python rank_repos.py crawler.json scraper.json --public-out repos.json
"""
import argparse
import json
import sys
from datetime import datetime, timezone

PUBLIC_FIELDS = (
    "fullName", "description", "language", "stargazerCount", "forkCount",
    "createdAt", "pushedAt", "license", "topics", "url", "scrapedAt",
)


def load_rows(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    rows = data.get("rows", []) if isinstance(data, dict) else data
    return [r for r in rows if isinstance(r, dict) and r.get("kind", "repository") == "repository"]


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="JSON files from the search endpoint")
    ap.add_argument("--public-out", help="also write the merged rows, public fields only, to this file")
    args = ap.parse_args()

    merged: dict[str, dict] = {}
    for path in args.files:
        for row in load_rows(path):
            key = (row.get("fullName") or row.get("url") or "").lower()
            if key and key not in merged:
                merged[key] = row
    repos = sorted(merged.values(), key=lambda r: r.get("stargazerCount") or 0, reverse=True)

    print(f"{'#':>2}  {'repository':<44} {'stars':>6} {'forks':>6}  {'created':<10} {'stars/day':>9}")
    for i, row in enumerate(repos, 1):
        created = parse_time(row.get("createdAt"))
        seen = parse_time(row.get("scrapedAt")) or datetime.now(timezone.utc)
        stars = row.get("stargazerCount") or 0
        days = max((seen - created).total_seconds() / 86400, 1.0) if created else None
        rate = f"{stars / days:9.1f}" if days else f"{'-':>9}"
        print(f"{i:>2}  {(row.get('fullName') or '-')[:44]:<44} {stars:>6} {row.get('forkCount') or 0:>6}  "
              f"{created.date().isoformat() if created else '-':<10} {rate}")

    if args.public_out:
        public = []
        for row in repos:
            item = {k: row.get(k) for k in PUBLIC_FIELDS if k in row}
            if row.get("html_url"):
                item["url"] = row["html_url"]
            public.append(item)
        with open(args.public_out, "w", encoding="utf-8") as fh:
            json.dump(public, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        print(f"\nwrote {len(public)} rows with public fields only to {args.public_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
