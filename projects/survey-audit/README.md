# Which complaint came up most?

The raw count shows delivery and billing tied at two each. One billing response was imported twice. After review, delivery accounts for two of three complete, unique responses.

| Source row | Response ID | Theme | Decision |
|---|---|---|---|
| 1 | 01 | Delivery | Count |
| 2 | 02 | Delivery | Count |
| 3 | 03 | Billing | Count |
| 4 | 03 | Billing | Review repeated ID |
| 5 | 04 | Blank | Review incomplete response |

## Try the audit

Use Python 3.10+ with standard SQLite support. Run inside this directory.

```sh
python survey.py
python -m unittest -v test_survey.py
python survey.py responses.csv
```

Supply a UTF-8 CSV with exactly two columns, `response_id,theme`. The input needs a stable ID per response and a preassigned theme. This tool does not classify raw comments. It groups trimmed, case-insensitive themes and keeps separate IDs even when answers match.

Conflicting answers for one ID all go to review. Output is JSON with counts and a review list containing the data row number, ID and reason. The database stays in memory. Use anonymous IDs if you share the result.

## Scale check

[The test suite](test_survey.py) generates 50,000 fictional responses. It checks that 49,000 count and the other 1,000 have review entries. No external services or customer files are needed.

[See all projects](../../PORTFOLIO.md)
