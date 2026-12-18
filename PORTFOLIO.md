# Python and JavaScript automation projects

A customer clicks twice. An order API cuts out halfway through an export. Two stores send overlapping sales files. What ends up in your records?

Choose a problem below to inspect the result on GitHub. Each example uses fictional data and includes runnable code and automated tests.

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
