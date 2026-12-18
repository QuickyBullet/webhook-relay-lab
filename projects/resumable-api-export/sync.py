"""Resume a paginated JSON order export without double-counting or losing a page."""
import argparse
import csv
from contextlib import closing
import json
import re
import sqlite3
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen


SCHEMA = """
CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS orders (
  order_id TEXT PRIMARY KEY, amount_cents INTEGER NOT NULL, currency TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS visited (cursor TEXT PRIMARY KEY);
"""


def cursor_ok(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[A-Za-z0-9_-]{1,100}", value))


def item_tuple(item):
    if not isinstance(item, dict) or set(item) != {"order_id", "amount_cents", "currency"}:
        raise ValueError("Unexpected order shape")
    oid, amount, currency = item["order_id"], item["amount_cents"], item["currency"]
    if not isinstance(oid, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", oid):
        raise ValueError("Invalid order ID")
    if type(amount) is not int or not 0 <= amount <= 10**12:
        raise ValueError("Invalid amount in cents")
    if not isinstance(currency, str) or currency not in {"USD", "EUR", "BRL", "GBP"}:
        raise ValueError("Unsupported currency")
    return oid, amount, currency


def normalize_page(page):
    if not isinstance(page, dict) or set(page) != {"items", "next_cursor"}:
        raise ValueError("Response does not match the documented page")
    if not isinstance(page["items"], list) or len(page["items"]) > 500:
        raise ValueError("Invalid or oversized page")
    next_cursor = page["next_cursor"]
    if next_cursor is not None and not cursor_ok(next_cursor):
        raise ValueError("Invalid page cursor")
    return [item_tuple(item) for item in page["items"]], next_cursor


def get(conn, key, default=None):
    row = conn.execute("SELECT value FROM metadata WHERE key=?", (key,)).fetchone()
    return default if row is None else row[0]


def put(conn, key, value):
    conn.execute("INSERT INTO metadata(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


def run(database, source, fetch_page, max_pages=1000):
    if not source:
        raise ValueError("Source identity required")
    result = {"pages": 0, "added": 0, "duplicates": 0, "complete": False}
    with closing(sqlite3.connect(database, timeout=3)) as conn:
        conn.executescript(SCHEMA)
        # Bind this checkpoint to a single source; opening another feed must not mix records.
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            previous = get(conn, "source")
            if previous is not None and previous != source:
                raise ValueError("Database belongs to another source")
            if previous is None:
                put(conn, "source", source)
                put(conn, "cursor", "")
                put(conn, "complete", "0")
        if get(conn, "complete") == "1":
            result["complete"] = True
            return result
        for _ in range(max_pages):
            cursor = get(conn, "cursor", "")
            items, next_cursor = normalize_page(fetch_page(cursor))
            with conn:
                # Acquire lock and verify we still own the same checkpoint.
                conn.execute("BEGIN IMMEDIATE")
                if get(conn, "complete") == "1" or get(conn, "cursor", "") != cursor:
                    raise ValueError("Another sync worker advanced the checkpoint")
                if conn.execute("SELECT 1 FROM visited WHERE cursor=?", (cursor,)).fetchone():
                    raise ValueError("Cursor already processed")
                if next_cursor == cursor or (next_cursor is not None and conn.execute(
                    "SELECT 1 FROM visited WHERE cursor=?", (next_cursor,)).fetchone()):
                    raise ValueError("Pagination cycle")
                added = duplicates = 0
                for oid, amount, currency in items:
                    old = conn.execute("SELECT amount_cents,currency FROM orders WHERE order_id=?", (oid,)).fetchone()
                    if old:
                        if old != (amount, currency):
                            raise ValueError(f"Conflicting replay for {oid}")
                        duplicates += 1
                    else:
                        conn.execute("INSERT INTO orders VALUES(?,?,?)", (oid, amount, currency))
                        added += 1
                conn.execute("INSERT INTO visited VALUES(?)", (cursor,))
                put(conn, "cursor", next_cursor or "")
                put(conn, "complete", "1" if next_cursor is None else "0")
            result["pages"] += 1
            result["added"] += added
            result["duplicates"] += duplicates
            if next_cursor is None:
                result["complete"] = True
                return result
        raise ValueError("Page budget reached; last successful checkpoint preserved")


def http_fetch(endpoint, cursor):
    parsed = urlsplit(endpoint)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Supply an HTTP(S) endpoint without credentials, query, or fragment")
    url = endpoint + "?" + urlencode({"cursor": cursor})
    with urlopen(url, timeout=5) as response:
        raw = response.read(1_000_001)
    if len(raw) > 1_000_000:
        raise ValueError("Response is too large")
    return json.loads(raw.decode("utf-8"))


def export_csv(database, target):
    # Exclusive create avoids accidentally replacing an earlier export.
    with closing(sqlite3.connect(database)) as conn:
        if get(conn, "complete") != "1":
            raise ValueError("Sync has not completed; do not export a partial dataset")
        with Path(target).open("x", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(("order_id", "amount_cents", "currency"))
            writer.writerows(conn.execute("SELECT order_id,amount_cents,currency FROM orders ORDER BY order_id"))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("endpoint")
    p.add_argument("database", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    try:
        stats = run(a.database, a.endpoint, lambda cursor: http_fetch(a.endpoint, cursor))
        export_csv(a.database, a.out)
        print(json.dumps(stats))
    except (OSError, URLError, ValueError, sqlite3.Error) as e:
        print(f"Sync stopped: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
