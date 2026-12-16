"""Signed sale events, a durable outbox and a lease-based delivery worker."""
import hashlib
import hmac
import json
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS sales(
    sale TEXT PRIMARY KEY, amount INTEGER NOT NULL, currency TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events(
    event TEXT PRIMARY KEY, sale TEXT NOT NULL REFERENCES sales(sale)
);
CREATE TABLE IF NOT EXISTS outbox(
    sale TEXT PRIMARY KEY REFERENCES sales(sale), payload TEXT NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('pending','leased','sent','dead')),
    attempts INTEGER NOT NULL DEFAULT 0, due INTEGER NOT NULL,
    token TEXT, last_status INTEGER
);
CREATE INDEX IF NOT EXISTS ready ON outbox(state,due);
"""


class InvalidEvent(ValueError):
    pass


class Conflict(Exception):
    pass


def signature(secret, timestamp, body):
    return hmac.new(secret, str(timestamp).encode() + b"." + body, hashlib.sha256).hexdigest()


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise InvalidEvent("Duplicate JSON key")
    return obj


def verify(secret, timestamp, body, digest, now):
    if not secret or type(timestamp) is not int or abs(now - timestamp) > 300:
        raise InvalidEvent("Missing secret or stale timestamp")
    if not isinstance(body, bytes) or len(body) > 16384:
        raise InvalidEvent("Expected at most 16 KiB of bytes")
    if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
        raise InvalidEvent("Bad signature format")
    if not hmac.compare_digest(signature(secret, timestamp, body), digest):
        raise InvalidEvent("Signature mismatch")
    try:
        item = json.loads(body.decode("utf-8"), object_pairs_hook=unique_keys)
    except (ValueError, RecursionError) as exc:
        raise InvalidEvent("Malformed JSON") from exc
    if type(item) is not dict or set(item) != {"event", "sale", "amount", "currency"}:
        raise InvalidEvent("Invalid sale schema")
    for key in ("event", "sale"):
        if type(item[key]) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", item[key]):
            raise InvalidEvent("Invalid identifier")
    if type(item["amount"]) is not int or not 0 < item["amount"] <= 10**12:
        raise InvalidEvent("Expected positive integer cents")
    if item["currency"] not in ("USD", "EUR", "GBP", "BRL"):
        raise InvalidEvent("Unsupported currency")
    return item


class Relay:
    def __init__(self, path, clock=time.time):
        self.path = Path(path)
        self.clock = clock
        with self.transaction() as db:
            for statement in SCHEMA.strip().split(";"):
                if statement.strip():
                    db.execute(statement)

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def receive(self, secret, timestamp, body, digest):
        now = int(self.clock())
        item = verify(secret, timestamp, body, digest, now)
        event = item.pop("event")
        sale, amount, currency = item["sale"], item["amount"], item["currency"]
        with self.transaction() as db:
            known = db.execute("SELECT sale FROM events WHERE event=?", (event,)).fetchone()
            if known and known["sale"] != sale:
                raise Conflict("Event ID reused for a different sale")
            prior = db.execute("SELECT amount,currency FROM sales WHERE sale=?", (sale,)).fetchone()
            if prior and tuple(prior) != (amount, currency):
                raise Conflict("Sale ID reused with different terms")
            if not prior:
                db.execute("INSERT INTO sales VALUES(?,?,?)", (sale, amount, currency))
                db.execute("INSERT INTO outbox(sale,payload,state,due) VALUES(?,?,'pending',?)",
                           (sale, json.dumps(item, sort_keys=True), now))
            if not known:
                db.execute("INSERT INTO events VALUES(?,?)", (event, sale))
            return "duplicate" if prior else "queued"

    def claim(self, lease=30):
        """Serialize claims. Network calls happen after this transaction closes."""
        now = int(self.clock())
        with self.transaction() as db:
            db.execute("""UPDATE outbox SET state='dead',token=NULL
                          WHERE state='leased' AND due<=? AND attempts>=4""", (now,))
            row = db.execute("""SELECT * FROM outbox WHERE state IN ('pending','leased')
                                AND due<=? ORDER BY due,sale LIMIT 1""", (now,)).fetchone()
            if not row:
                return None
            token = uuid.uuid4().hex
            db.execute("""UPDATE outbox SET state='leased',token=?,due=?,attempts=attempts+1
                          WHERE sale=?""", (token, now + lease, row["sale"]))
            return row["sale"], row["payload"].encode(), token, row["attempts"] + 1

    def deliver(self, send):
        """send receives the sale ID as an idempotency key and raw JSON bytes."""
        job = self.claim()
        if not job:
            return "idle"
        sale, payload, token, attempt = job
        try:
            status = send(sale, payload)
        except OSError:
            status = 0
        if 200 <= status < 300:
            state = "sent"
        elif (status in (0, 408, 429) or 500 <= status < 600) and attempt < 4:
            state = "pending"
        else:
            state = "dead"
        due = int(self.clock()) + 2 ** attempt
        with self.transaction() as db:
            changed = db.execute("""UPDATE outbox SET state=?,due=?,token=NULL,last_status=?
                                    WHERE sale=? AND token=? AND state='leased'""",
                                 (state, due, status, sale, token)).rowcount
        return state if changed else "superseded"

    def snapshot(self):
        with self.transaction() as db:
            return [dict(r) for r in db.execute(
                "SELECT sale,state,attempts,last_status FROM outbox ORDER BY sale")]
