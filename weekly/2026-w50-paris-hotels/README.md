# Week 50, 2026: one Paris weekend, three weeks apart

Booking.com search for Paris, 15 to 17 January 2027 (two nights), two adults, one room, prices in USD.

- `data/2026-11-26-sample.csv`: the free public sample collected on 26 November 2026.

## Request used

```json
{"destination": "Paris", "checkin": "2027-01-15", "checkout": "2027-01-17", "adults": 2, "rooms": 1, "currency": "USD", "maxResults": 5}
```

```bash
python3 ../../python/quote.py booking-com search '{"destination": "Paris", "checkin": "2027-01-15", "checkout": "2027-01-17", "adults": 2, "rooms": 1, "currency": "USD", "maxResults": 5}'
```
