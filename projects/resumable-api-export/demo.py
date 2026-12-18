"""Local HTTP demo; page 2 fails once after page 1 commits."""
from contextlib import contextmanager, closing
import csv
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sqlite3
import tempfile
import threading
from urllib.parse import parse_qs, urlsplit
from sync import run, http_fetch, export_csv, get


PAGES = {
    "": {"items": [{"order_id": "O-101", "amount_cents": 7500, "currency": "USD"},
                   {"order_id": "O-102", "amount_cents": 2100, "currency": "USD"}], "next_cursor": "page2"},
    "page2": {"items": [{"order_id": "O-102", "amount_cents": 2100, "currency": "USD"},
                        {"order_id": "O-103", "amount_cents": 1800, "currency": "EUR"}], "next_cursor": "page3"},
    "page3": {"items": [{"order_id": "O-104", "amount_cents": 4200, "currency": "USD"}], "next_cursor": None}
}


@contextmanager
def local_api():
    calls = []
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def do_GET(self):
            cursor = parse_qs(urlsplit(self.path).query, keep_blank_values=True).get("cursor", [""])[0]
            calls.append(cursor)
            if cursor == "page2" and calls.count("page2") == 1:
                code, data = 503, {"error": "temporary failure"}
            elif cursor in PAGES:
                code, data = 200, PAGES[cursor]
            else:
                code, data = 404, {"error": "unknown cursor"}
            content = json.dumps(data).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/orders", calls
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def demonstrate():
    with tempfile.TemporaryDirectory() as tmp, local_api() as (endpoint, calls):
        database, target = Path(tmp)/"sync.db", Path(tmp)/"orders.csv"
        try:
            run(database, endpoint, lambda cursor: http_fetch(endpoint, cursor))
        except OSError as error:
            print(f"First run stops: HTTP {getattr(error, 'code', 'error')}")
        else:
            raise AssertionError("Expected first run to fail")
        with closing(sqlite3.connect(database)) as conn:
            cursor = get(conn, "cursor")
            count = conn.execute("SELECT count(*) FROM orders").fetchone()[0]
        print(f"Saved checkpoint: {cursor}; {count} rows saved")
        stats = run(database, endpoint, lambda cursor: http_fetch(endpoint, cursor))
        export_csv(database, target)
        with target.open(newline="") as f:
            records = list(csv.DictReader(f))
        print(f"Resume: {stats['pages']} pages, {stats['added']} new, {stats['duplicates']} replay skipped")
        print(f"Final export: {len(records)} unique orders")
        print("Page calls: " + " -> ".join(c or "start" for c in calls))
        if calls != ["", "page2", "page2", "page3"] or len(records) != 4 or not stats["complete"]:
            raise AssertionError("Unexpected recovery")
        return records


if __name__ == "__main__":
    demonstrate()
