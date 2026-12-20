# Webhook Relay Lab

A sales system saves an order, but its response fails. Retrying blindly could create a second order. This Python demo reproduces the failure over local HTTP and shows how the sender and receiver cooperate to keep a single sale.

**[Sales and inventory automation portfolio](https://github.com/QuickyBullet/webhook-relay-lab/blob/main/PORTFOLIO.md)** · [Weekly sales](projects/weekly-sales) · [API Contract Check](projects/api-contract-check) · [Resumable API Export](projects/resumable-api-export)

[CRM contact check](projects/crm-check) · [Watch the webhook test walkthrough](https://raw.githubusercontent.com/QuickyBullet/webhook-relay-lab/main/docs/Webhook-Recovery.mp4)

![Three signed deliveries queue one sale. The receiver saves it before an HTTP 503. After a restart the retry succeeds with one stored row.](docs/overview.svg)

**[See the execution trace](examples/trace.txt)** · [Relay and schema](relay.py) · [HTTP receiver](demo.py) · [Tests](test_relay.py)

## What this means for your integration

A webhook that says “retry” is not enough if the first attempt already changed a customer record. This demonstration shows a way to investigate duplicate-event bugs, make retries observable, and test failure recovery before changing a live workflow. The sample is a reproducible proof, not a claim about a deployed client system.

**Verified locally:** all 12 unit and integration tests passed on Python 3.13, including an HTTP receiver that deliberately fails after saving the order.

## Reproduce the failure

Use Python 3.11 or newer from the repository root. No account, API token or third-party package is needed. The receiver listens on an ephemeral port on `127.0.0.1` for the duration of the demo.

```sh
python demo.py
python -m unittest -v
```

Expected output from the demo

```text
evt-01  queued
evt-01  duplicate
evt-02  duplicate
HTTP 503  pending
restart   idle
HTTP 200  sent
2 HTTP attempts / 1 destination row
```

The first two inputs repeat an event ID. The third uses a fresh event ID for the same sale. The relay queues one outbound payload, then the receiver deliberately returns a 503 **after saving it**. The demo reopens the SQLite database, advances a controlled clock by two seconds and retries with the same sale key. It checks the actual destination contents and outbox state before exiting.

## How the relay handles failures

| Failure | Behavior | Test evidence |
| --- | --- | --- |
| Duplicate events arrive concurrently | A transaction serializes writes and a sale ID has one outbox row | 24 calls across eight threads |
| The same ID arrives with a different amount | Reject the conflict and preserve the original sale | Conflicting amount, currency and event identity |
| The queue write fails | Roll back the sale in the same transaction | SQLite trigger aborts the insert |
| A worker disappears mid-delivery | Reclaim its lease after 30 seconds | An expired worker cannot overwrite a newer success |
| A remote service times out or throttles | Retry with delays of 2, 4 and 8 seconds | Timeouts, HTTP 408, 429 and server errors |
| The destination rejects the payload | Stop on permanent failure or after four attempts | HTTP 422 and exhausted retries end in `dead` |

### Input contract

```json
{"event":"evt-01","sale":"S-1042","amount":12500,"currency":"USD"}
```

The amount is integer cents. The event identifies a notification and the sale identifies the business record. The sample signer uses HMAC-SHA256 over the ASCII Unix timestamp, a dot and the original JSON bytes. Verification rejects timestamps more than five minutes from the local clock, malformed identifiers, unexpected fields, duplicate JSON keys and bodies over 16 KiB.

### Delivery contract

[Relay.receive](relay.py) persists the event, sale and pending work in one transaction. A worker claims a row, commits the lease, then performs network I/O outside the transaction. A unique lease token prevents a late worker from changing a row another worker has reclaimed.

The sender can deliver more than once. **The receiver must honor the sale ID as an idempotency key** to avoid duplicate effects. The demo receiver uses an in-memory dictionary. A real destination needs a durable unique constraint or an equivalent API guarantee.

## Scope

This is a single-source prototype. The inbound event is passed directly to Python and the outbound delivery uses real loopback HTTP. The demo reopens the sender database while the receiver stays alive. Its temporary data is discarded on exit.

A deployment would need the provider’s signature format, a persistent receiver, key management, monitoring, a dead-letter review process and provider-specific retry rules. Refunds and updates would require their own event model.

This independent demo uses fictional data.
