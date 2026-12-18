import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from demo import PAGES, local_api
from sync import *

class SyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name)/"orders.db"
    def tearDown(self):
        self.tmp.cleanup()
    def state(self):
        with closing(sqlite3.connect(self.db)) as conn:
            return get(conn, "cursor"), conn.execute("SELECT count(*) FROM orders").fetchone()[0], get(conn, "complete")

    def test_normal_paginated_sync(self):
        r = run(self.db, "sample", lambda c: PAGES[c])
        self.assertEqual(r, {"pages":3,"added":4,"duplicates":1,"complete":True})
        self.assertEqual(self.state(), ("",4,"1"))

    def test_http_recovery_real_loopback(self):
        with local_api() as (endpoint,calls):
            with self.assertRaises(OSError):
                run(self.db, endpoint, lambda c: http_fetch(endpoint,c))
            self.assertEqual(self.state(), ("page2",2,"0"))
            r = run(self.db, endpoint, lambda c: http_fetch(endpoint,c))
            self.assertTrue(r["complete"])
            self.assertEqual(calls, ["","page2","page2","page3"])
            self.assertEqual(self.state(), ("",4,"1"))

    def test_conflicting_duplicate_rolls_back_entire_page(self):
        def fetch(cursor):
            if not cursor: return PAGES[""]
            return {"items":[{"order_id":"O-500","amount_cents":1,"currency":"USD"},
                             {"order_id":"O-102","amount_cents":999,"currency":"USD"}],
                    "next_cursor":None}
        with self.assertRaisesRegex(ValueError,"Conflicting"):
            run(self.db,"sample",fetch)
        self.assertEqual(self.state(), ("page2",2,"0"))

    def test_pagination_cycle_stops_without_advancing(self):
        with self.assertRaisesRegex(ValueError,"cycle"):
            run(self.db,"sample",lambda c:PAGES[""] if not c else {"items":[],"next_cursor":"page2"})
        self.assertEqual(self.state(), ("page2",2,"0"))

    def test_incorrect_page_contract_does_not_commit(self):
        with self.assertRaises(ValueError):
            run(self.db,"sample",lambda c:{"items":[{"order_id":"A","amount_cents":True,"currency":"USD"}],"next_cursor":None})
        self.assertEqual(self.state(), ("",0,"0"))

    def test_completed_sync_does_not_request_pages(self):
        run(self.db,"sample",lambda c:PAGES[c])
        def should_not_call(c): raise AssertionError()
        self.assertEqual(run(self.db,"sample",should_not_call)["pages"],0)

    def test_source_binding(self):
        run(self.db,"sample",lambda c:PAGES[c])
        with self.assertRaisesRegex(ValueError,"another source"):
            run(self.db,"other",lambda c:PAGES[c])

    def test_partial_export_denied(self):
        with self.assertRaises(ValueError):
            run(self.db,"sample",lambda c:PAGES[c],max_pages=1)
        out=Path(self.tmp.name)/"orders.csv"
        with self.assertRaisesRegex(ValueError,"not completed"):
            export_csv(self.db,out)
        self.assertFalse(out.exists())
        run(self.db,"sample",lambda c:PAGES[c])
        export_csv(self.db,out)
        self.assertEqual(len(out.read_text().splitlines()),5)
        with self.assertRaises(FileExistsError):
            export_csv(self.db,out)

    def test_invalid_cursor_rejected(self):
        with self.assertRaises(ValueError):
            run(self.db,"sample",lambda c:{"items":[],"next_cursor":"?bad"})
        self.assertEqual(self.state(), ("",0,"0"))

if __name__=="__main__":
    unittest.main()
