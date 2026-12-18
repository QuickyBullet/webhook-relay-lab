"""Join exported planning sheets by record ID. Python 3.10+, standard library."""
import csv
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path


def read_table(path, columns):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if len(set(fields)) != len(fields) or not set(columns) <= set(fields):
            raise ValueError(f"{path}: expected unique headers including {columns}")
        rows = list(reader)
        if any(None in r or None in r.values() for r in rows):
            raise ValueError(f"{path}: inconsistent row length")
        return rows


def monday(year, week):
    return date.fromisocalendar(int(year), int(week), 1).isoformat()


def combine(records, travel):
    counts = Counter(row["id"].strip() for row in records)
    notes = Counter(row["id"].strip() for row in travel)
    lookup = {r["id"].strip(): r["travel"] for r in travel}
    result, issues = [], []
    for index, row in enumerate(records, 1):
        key = row["id"].strip()
        if not key or counts[key] != 1 or notes[key] > 1:
            issues.append(["schedule", index, key, "missing or ambiguous ID"])
            continue
        try:
            start = monday(row["year"], row["week"])
        except (ValueError, OverflowError):
            issues.append(["schedule", index, key, "invalid ISO week"])
            continue
        result.append({"id": key, "monday": start, "travel": lookup.get(key, "")})
    linked = {r["id"] for r in result}
    for index, row in enumerate(travel, 1):
        key = row["id"].strip()
        if key not in linked:
            issues.append(["travel", index, key, "unlinked note"])
    return {"schedule": result, "review": issues}


if __name__ == "__main__":
    if len(sys.argv) == 1:
        items = [{"id": k, "year": y, "week": w} for k, y, w in
                 [("B2", "2026", "53"), ("A7", "2026", "1"), ("C8", "2025", "53")]]
        notes = [{"id": "A7", "travel": "Rail"}, {"id": "B2", "travel": "Car"}]
    elif len(sys.argv) == 3:
        items = read_table(sys.argv[1], ["id", "year", "week"])
        notes = read_table(sys.argv[2], ["id", "travel"])
    else:
        raise SystemExit("Usage: python schedule.py [schedule.csv travel.csv]")
    print(json.dumps(combine(items, notes), indent=2))
