import json
import secrets
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from demo import run
from relay import Conflict, InvalidEvent, Relay, signature


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.now = 1700000000
        self.relay = Relay(Path(tmp.name) / "queue.db", lambda: self.now)
        self.secret = secrets.token_bytes(32)
        self.item = dict(event="e1", sale="s1", amount=123, currency="EUR")

    def ingest(self, body=None, offset=0, digest=None, **overrides):
        if body is None:
            body = json.dumps(self.item | overrides).encode()
        ts = self.now + offset
        digest = digest or signature(self.secret, ts, body)
        return self.relay.receive(self.secret, ts, body, digest)

    def test_loopback_http_demo(self):
        self.assertEqual(run(), ["evt-01  queued", "evt-01  duplicate", "evt-02  duplicate",
                                 "HTTP 503  pending", "restart   idle", "HTTP 200  sent",
                                 "2 HTTP attempts / 1 destination row"])

    def test_stale_future_and_bad_signatures(self):
        for args in ({"offset": -301}, {"offset": 301}, {"digest": "0" * 64},
                     {"digest": signature(self.secret, self.now, b"different body")}):
            with self.subTest(args=args), self.assertRaises(InvalidEvent):
                self.ingest(**args)
        self.assertEqual(self.relay.snapshot(), [])

    def test_invalid_payloads(self):
        for args in ({"amount": True}, {"amount": 4.1}, {"currency": "XYZ"}, {"amount": -1},
                     {"amount": 0}, {"event": ""}, {"unexpected": 123}, {"body": b"["},
                     {"body": b"a" * 16385}, {"body": b'{"sale":"s2","sale":"s1",'
                      b'"currency":"EUR","amount":123,"event":"e1"}'}):
            with self.subTest(field=next(iter(args))), self.assertRaises(InvalidEvent):
                self.ingest(**args)
        self.assertEqual(self.relay.snapshot(), [])

    def test_two_kinds_of_replay(self):
        self.assertEqual(self.ingest(), "queued")
        self.assertEqual(self.ingest(), "duplicate")
        self.assertEqual(self.ingest(event="e2"), "duplicate")
        self.assertEqual(len(self.relay.snapshot()), 1)

    def test_conflicts_do_not_mutate_history(self):
        self.ingest()
        for fields in ({"sale": "s2"}, {"amount": 444}, {"currency": "USD", "event": "e2"}):
            with self.assertRaises(Conflict):
                self.ingest(**fields)
        self.assertEqual(self.ingest(event="e2", sale="s2"), "queued")
        self.assertEqual(len(self.relay.snapshot()), 2)

    def test_atomic_rollback_on_outbox_failure(self):
        with self.relay.transaction() as db:
            db.execute("""CREATE TRIGGER fail BEFORE INSERT ON outbox
                          BEGIN SELECT RAISE(ABORT,'simulated failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.ingest()
        with self.relay.transaction() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sales").fetchone()[0], 0)
            db.execute("DROP TRIGGER fail")
        self.assertEqual(self.ingest(), "queued")

    def test_concurrent_retries_and_workers(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            states = list(pool.map(lambda _: self.ingest(), range(24)))
            self.assertEqual(states.count("queued"), 1)
            self.assertEqual(states.count("duplicate"), 23)
            workers = list(pool.map(lambda _: self.relay.deliver(lambda *_: 201), range(8)))
            self.assertEqual(workers.count("sent"), 1)
            self.assertEqual(workers.count("idle"), 7)

    def test_expired_worker_cannot_overwrite_success(self):
        self.ingest()

        def slow(*_):
            self.now += 31
            self.assertEqual(self.relay.deliver(lambda *_: 204), "sent")
            return 503

        self.assertEqual(self.relay.deliver(slow), "superseded")
        self.assertEqual(self.relay.snapshot()[0]["state"], "sent")

    def test_backoff_and_retry_limit(self):
        self.ingest()
        for i, code in enumerate([429, 503, 408, 500], start=1):
            self.assertEqual(self.relay.deliver(lambda *_: code), "pending" if i < 4 else "dead")
            self.now += 2 ** i - 1
            self.assertEqual(self.relay.deliver(lambda *_: 200), "idle")
            self.now += 1
        self.assertEqual(self.relay.snapshot()[0]["attempts"], 4)
        self.assertEqual(self.relay.deliver(lambda *_: 200), "idle")

    def test_timeout_then_success(self):
        def timeout(*_):
            raise TimeoutError()

        self.ingest()
        self.assertEqual(self.relay.deliver(timeout), "pending")
        self.now += 2
        self.assertEqual(self.relay.deliver(lambda *_: 202), "sent")

    def test_abandoned_workers_are_bounded(self):
        self.ingest()
        for _ in range(4):
            self.assertIsNotNone(self.relay.claim())
            self.now += 31
        self.assertIsNone(self.relay.claim())
        self.assertEqual(self.relay.snapshot()[0]["state"], "dead")

    def test_permanent_rejection(self):
        self.ingest()
        self.assertEqual(self.relay.deliver(lambda *_: 422), "dead")
        self.now += 120
        self.assertEqual(self.relay.deliver(lambda *_: 200), "idle")


if __name__ == "__main__":
    unittest.main()
