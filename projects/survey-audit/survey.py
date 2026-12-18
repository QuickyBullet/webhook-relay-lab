"""Audit survey exports using an in-memory SQLite table, without printing comments."""
import csv
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

QUERY = """
WITH grouped AS (
 SELECT response_id, COUNT(*) AS copies, COUNT(DISTINCT theme) AS versions
 FROM responses GROUP BY response_id
), tagged AS (
 SELECT r.*, versions,
        ROW_NUMBER() OVER (PARTITION BY response_id ORDER BY seq) AS rn
 FROM responses r JOIN grouped USING(response_id)
)
SELECT seq, response_id, theme,
 CASE WHEN response_id = '' THEN 'missing ID'
      WHEN versions > 1 THEN 'conflicting answers'
      WHEN theme = '' THEN 'incomplete'
      WHEN rn > 1 THEN 'repeated ID'
      ELSE 'counted' END AS decision
 FROM tagged ORDER BY seq
"""


def audit(rows):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE responses(seq INTEGER PRIMARY KEY, response_id TEXT, theme TEXT)")
        db.executemany("INSERT INTO responses VALUES (?, ?, ?)",
                       ((i, key.strip(), theme.strip().casefold())
                        for i, (key, theme) in enumerate(rows, 1)))
        db.execute("CREATE TEMP TABLE decisions AS " + QUERY)
        totals = dict(db.execute("SELECT theme, COUNT(*) FROM decisions WHERE decision='counted' "
                                 "GROUP BY theme ORDER BY COUNT(*) DESC, theme"))
        review = list(db.execute("SELECT seq, response_id, decision FROM decisions "
                                 "WHERE decision!='counted' ORDER BY seq"))
        n = db.execute("SELECT COUNT(*) FROM responses").fetchone()[0]
        return {"received": n, "counted": sum(totals.values()), "themes": totals, "review": review}


def read(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        parsed = csv.reader(stream, strict=True)
        if next(parsed, None) != ["response_id", "theme"]:
            raise ValueError("Expected response_id,theme as the first row")
        yield from parsed


if __name__ == "__main__":
    example = [("01", "delivery"), ("02", "Delivery"), ("03", "billing"),
               ("03", "billing"), ("04", "")]
    if len(sys.argv) > 2:
        raise SystemExit("Usage: python survey.py [responses.csv]")
    print(json.dumps(audit(read(sys.argv[1]) if len(sys.argv) == 2 else example), indent=2))
