# Excel and Google Sheets automation for sales and inventory

**Your store says $800. Your spreadsheet says $830. Which line explains the extra $30?**

In my [weekly sales demo](projects/weekly-sales), the same order has two real items and a repeated $30 line. The script keeps both items, skips the extra line and saves the week once. Running the import again leaves this week's $800 and last week's $680 unchanged. I tested the Google Apps Script locally with simulated Sheets services and fictional orders.

| What needs fixing? | See the check |
|---|---|
| The weekly report counts a repeat | [Two weeks of sales and a repeat import](projects/weekly-sales) |
| Stock counts disagree across exports | [Conflicting quantities held for review](https://github.com/QuickyBullet/contact-import-check/tree/main/projects/inventory-import-preflight) |
| An order download stops halfway | [All four orders recovered after a failed request](projects/resumable-api-export) |

## What happens with 50,000 rows?

In my [sales report demo](https://github.com/QuickyBullet/ledger-match/tree/main/projects/sales-report-reconciler), five exports contain 50,000 rows at $10 each. The last file repeats 1,000 sales. The correct total is **$490,000**. Choose **Try 50,000 rows** in the offline dashboard to see why.

## Did anything go missing after the import?

[Compare two CSV exports offline](projects/compare-exports). In the **50,000 rows** sample, the rows are in reverse order. One stock count changed from 4 to 9. The checker finds it and shows both row numbers. Try **Contacts** to see why a shared email can hide a missing person.

## Three checks you can make in a minute

| If you’re worried about… | Open this result | What to look for |
|---|---|---|
| Losing a real sale when deleting duplicates | [Sales audit](https://github.com/QuickyBullet/ledger-match/blob/main/projects/sales-report-reconciler/examples/audit.csv) | T-102 repeats at $25.50 and counts once. T-106 has two different amounts. Both stay visible for review. |
| Overwriting stock for the wrong product | [Stock preview](https://github.com/QuickyBullet/contact-import-check/blob/main/projects/inventory-import-preflight/examples/decisions.csv) | `0074` and `74` stay separate. Two conflicting quantities for BAG-01 are held. |
| A customer submitting a form twice | [Receipt log](https://github.com/QuickyBullet/contact-import-check/blob/main/projects/lead-form-receipt-check/examples/trace.txt) | The first reply fails. The retry returns receipt R-1. The saved count stays at one. |

These are independent projects with fictional data. Each includes runnable code and tests. For a similar job, I can deliver a corrected file or script, a list of exceptions and a check you can repeat the next time the data changes.

## Spreadsheet, reporting and storefront fixes

| What broke? | Runnable example | What the tests verify |
|---|---|---|
| A sorted schedule now shows the wrong travel details | [Schedule Join](projects/schedule-join) | All six row orders keep the right notes. An invalid week goes to review. |
| Survey results include a repeated upload | [Survey Audit](projects/survey-audit) | 50,000 sample rows become 49,000 counted responses and 1,000 flagged repeats. |
| Quick Add selects the first size automatically | [Cart Variant Check](projects/cart-variant-check) | No silent substitution. Two simultaneous clicks on the same size produce one local request. |

Run these three examples together from the repository root with Python 3.10+ and Node.js 20+ using `python -m unittest -v test_portfolio_examples`. [Check the latest test runs](https://github.com/QuickyBullet/webhook-relay-lab/actions/workflows/checks.yml).

## Sales and inventory

| Problem | Project | Sample result |
|---|---|---|
| Yesterday’s sales appear in two exports | [Sales Report Reconciler](https://github.com/QuickyBullet/ledger-match/tree/main/projects/sales-report-reconciler) | [11 rows accounted for](https://github.com/QuickyBullet/ledger-match/blob/main/projects/sales-report-reconciler/examples/audit.csv) · One repeat skipped, three rows held for review |
| Two payments claim one invoice | [Ledger Match](https://github.com/QuickyBullet/ledger-match) | [Nine payment decisions](https://github.com/QuickyBullet/ledger-match/blob/main/examples/decisions.csv) · Both competing payments stay on hold |
| A stock update has two quantities for one SKU | [Inventory Import Preflight](https://github.com/QuickyBullet/contact-import-check/tree/main/projects/inventory-import-preflight) | [Eight stock decisions](https://github.com/QuickyBullet/contact-import-check/blob/main/projects/inventory-import-preflight/examples/decisions.csv) · Two updates ready, five held, one unchanged |

## Lead capture and CRM imports

| Problem | Project | Sample result |
|---|---|---|
| A form saves the lead, then the response fails | [Lead Form Receipt Check](https://github.com/QuickyBullet/contact-import-check/tree/main/projects/lead-form-receipt-check) | [HTTP test trace](https://github.com/QuickyBullet/contact-import-check/blob/main/projects/lead-form-receipt-check/examples/trace.txt) · Retrying confirms the original lead and leaves one record |
| Two contacts share the same email address | [Contact Import Check](https://github.com/QuickyBullet/contact-import-check) | [Five review decisions](https://github.com/QuickyBullet/contact-import-check/blob/main/preview/review.csv) · Both contacts are preserved for review |

## API integrations

| Problem | Project | Sample result |
|---|---|---|
| The order export stops on page two | [Resumable API Export](https://github.com/QuickyBullet/webhook-relay-lab/tree/main/projects/resumable-api-export) | [Recovery trace](https://github.com/QuickyBullet/webhook-relay-lab/blob/main/projects/resumable-api-export/examples/trace.txt) · Four unique orders recovered without requesting page one again |
| A provider changes its response format | [API Contract Check](https://github.com/QuickyBullet/webhook-relay-lab/tree/main/projects/api-contract-check) | [Three violations](https://github.com/QuickyBullet/webhook-relay-lab/blob/main/projects/api-contract-check/examples/trace.txt) · Missing SKU, unexpected status and a total sent as text |
| A webhook retries an order already saved | [Webhook Relay Lab](https://github.com/QuickyBullet/webhook-relay-lab) | [Delivery trace](https://github.com/QuickyBullet/webhook-relay-lab/blob/main/examples/trace.txt) · Two HTTP attempts, one stored sale |

## Have a similar workflow?

Send a redacted sample, the output you need and one example that currently goes wrong through the platform where you found me. Keep customer records and credentials private. Those three details let me scope the work and define a test you can use to check the result.
