# API Contract Check

Your payment integration worked yesterday. Today the provider returns the same total as a string, changes a status, and removes a nested field. Which part of your workflow breaks first?

This Python CLI identifies those three regressions before a downstream consumer processes the response. It checks declared contracts rather than assuming a single example describes every valid response.

| Sample | Result |
| --- | --- |
| [Healthy order](examples/healthy.json) | Pass — including a new optional field |
| [Changed order](examples/regression.json) | Fail — wrong amount type, unknown status, missing SKU |

[Browse the full project portfolio](https://github.com/QuickyBullet/webhook-relay-lab/blob/main/PORTFOLIO.md) · [Automated checks](https://github.com/QuickyBullet/webhook-relay-lab/actions/workflows/api-contract-check.yml)

## See it fail safely

Python 3.11+; no third-party dependencies, API keys, or account required.

From the repository root, enter the project folder first.

```sh
cd projects/api-contract-check
python contract_check.py examples/order-contract.json examples/healthy.json
python contract_check.py examples/order-contract.json examples/regression.json
python -m unittest -v
```

The second command intentionally returns exit code 1:

```text
FAIL  examples/regression.json  (3 violations)
  MISSING /items/0/sku: Required property is missing
  ENUM    /status: Value is outside the contract's allowed set
  TYPE    /total_cents: Expected integer, got string
```

Use `--format json` for a machine-readable report. Exit codes: 0 means all responses satisfy the contract, 1 means a contract violation, 2 means invalid input or an unreadable file.

## What it protects against

- Missing required properties, including deeply nested items.
- Changes to JSON types, including booleans masquerading as integers.
- Status values outside an explicit set.
- Unexpected properties when explicitly disallowed; additive fields are allowed by default.
- Ambiguous JSON with duplicate keys and unsupported non-finite numbers.

The included GitHub Actions workflow runs unit tests and a passing example on Python 3.11–3.13.

## Scope

This is an independent demonstration using fictional order data. The supported contract is deliberately small and is **not** a complete JSON Schema implementation. It does not test network behavior or detect undocumented semantic changes. It validates captured JSON response bodies, never calls a live API, and prints only file paths, error locations and error categories under normal validation.

For a real integration, define the contract with the downstream consumer, sanitize representative payloads, and run the checker at the integration boundary or in CI.
