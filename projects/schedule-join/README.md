# Keep travel notes with the right booking

A row moves on the weekly schedule. Does the rail ticket move with it?

This local Python tool matches two spreadsheet exports by ID, calculates the Monday of each ISO week and lists exceptions separately. The fictional example deliberately reverses the order of the two files.

| ID | Week | Monday | Travel |
|---|---|---|---|
| B2 | 2026-W53 | 2026-12-28 | Car |
| A7 | 2026-W01 | 2025-12-29 | Rail |
| C8 | 2025-W53 | Review | That week does not exist |

## Try it

Run inside this directory with Python 3.10 or later. No packages required.

```sh
python schedule.py
python -m unittest -v test_schedule.py
python schedule.py schedule.csv travel.csv
```

Use UTF-8 CSV with headers `id,year,week` and `id,travel`. Export IDs as text so 007 stays distinct from 7. Output is JSON. Review entries give the source, one-based data row, ID and reason. Unmatched travel entries stay visible. No input is modified.

## Check the same date in a sheet

For a valid ISO year in A2 and week in B2, this Excel or Google Sheets formula returns Monday. Format the result as a date. Adjust separators to your locale.

```text
=DATE(A2,1,4)-WEEKDAY(DATE(A2,1,4),2)+1+7*(B2-1)
```

The formula alone rolls invalid weeks forward. The Python check flags those rows instead. Run it before publishing the schedule. Use a different rule for fiscal calendars.

[Inspect the six tests](test_schedule.py) · [See all projects](../../PORTFOLIO.md)
