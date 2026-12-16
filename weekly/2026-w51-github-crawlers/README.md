# Week 51, 2026: new Python crawler and scraper repositories on GitHub

Two GitHub repository searches for Python projects created on or after 9 December 2026, sorted by stars, five results each.

- `data/crawler.json`: search text `crawler language:python created:>=2026-12-09`, collected on 16 December 2026 at 01:53 UTC.
- `data/scraper.json`: search text `scraper language:python created:>=2026-12-09`, collected on 16 December 2026 at 01:53 UTC.

Both files were collected by us from our own service and keep only public repository fields (name, description, language, stars, forks, dates, licence, topics, link). `enrichDetails` was off, so no profile details were collected.

Write-up: [New this week: Python crawler repos on GitHub](https://kaneliu120.github.io/x402-weekly/2026-w51-github-crawlers/).

## Requests used

```bash
cd ../../python
python3 quote.py github-com search '{"searchType": "repositories", "query": "crawler language:python created:>=2026-12-09", "sort": "stars", "order": "desc", "enrichDetails": false, "maxResults": 5}'
python3 quote.py github-com search '{"searchType": "repositories", "query": "scraper language:python created:>=2026-12-09", "sort": "stars", "order": "desc", "enrichDetails": false, "maxResults": 5}'
```

## Rank them

```bash
python3 rank_repos.py ../weekly/2026-w51-github-crawlers/data/crawler.json ../weekly/2026-w51-github-crawlers/data/scraper.json
```
