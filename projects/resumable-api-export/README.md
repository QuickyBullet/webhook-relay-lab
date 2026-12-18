# Resumable API Export

You need all the orders from a paginated API, not just the first page. If page two fails, should you start over, lose the first page, or duplicate what you already saved?

This Python demonstration writes each page and its continuation cursor to SQLite in one transaction. It resumes from the last committed checkpoint, skips exact repeated order IDs, and stops before overwriting a conflicting order. A partial run cannot produce a supposedly complete CSV.

[Browse the full project portfolio](https://github.com/QuickyBullet/webhook-relay-lab/blob/main/PORTFOLIO.md) · [Automated checks](https://github.com/QuickyBullet/webhook-relay-lab/actions/workflows/resumable-api-export.yml)

## Real loopback demo

Requires Python 3.11+; no additional packages or API keys.

From the repository root, enter the project folder first.

```sh
cd projects/resumable-api-export
python demo.py
python -m unittest -v
```

The [observed execution trace](examples/trace.txt) shows page two returning HTTP 503 after page one committed two records. Restarting the sync requests page two again, skips one duplicate and saves two more unique orders. The [final export](examples/orders.csv) has **4 unique orders**; page one was fetched only once.

## Use an authorized, compatible endpoint

```sh
python sync.py https://example.invalid/orders orders.db --out orders.csv
```

The endpoint above is illustrative, not live. It must implement the sample response contract in [demo.py](demo.py): an `items` list with string order ID, integer amount in cents, currency, and a stable continuation cursor or null. The cursor is sent as a query parameter. Use a fresh checkpoint for each separate source; completed runs are one-off snapshot exports. Inspect or resolve conflicting records before repeating the failed page. The script never overwrites an existing CSV.

## Scope

This is an independent fictional dataset and a controlled local HTTP endpoint. Production integrations need provider-specific authentication, rate limiting, backoff policy, snapshot consistency and observability. Changes/deletions to existing orders, expiring cursors and incremental recurring synchronization require a documented model beyond this example. No external API or business account is needed to run the demo.
