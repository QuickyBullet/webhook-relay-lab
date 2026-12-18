import itertools
import tempfile
import unittest
from pathlib import Path
from schedule import combine, monday, read_table


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(id=k, year="2026", week="1") for k in ["007", "7", "new"]]
        self.notes = [dict(id="007", travel="Rail"), dict(id="7", travel="Car")]

    def test_reordered(self):
        for order in itertools.permutations(self.rows):
            out = combine(order, self.notes)
            self.assertEqual({r["id"]: r["travel"] for r in out["schedule"]},
                             {"007": "Rail", "7": "Car", "new": ""})

    def test_boundary(self):
        self.assertEqual(monday("2026", "1"), "2025-12-29")
        self.assertEqual(monday("2026", "53"), "2026-12-28")
        self.assertEqual(monday("2027", "1"), "2027-01-04")

    def test_bad_week(self):
        self.rows[0].update(year="2025", week="53")
        self.assertEqual(len(combine(self.rows, self.notes)["review"]), 2)

    def test_duplicate_notes(self):
        self.assertEqual(len(combine(self.rows, self.notes * 2)["schedule"]), 1)

    def test_duplicate_schedule(self):
        self.assertEqual(len(combine(self.rows * 2, self.notes)["review"]), 8)

    def test_bad_input(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.csv"
            for value in ["id,id\n1,2\n", "id,travel\n1\n"]:
                p.write_text(value, encoding="utf8")
                with self.assertRaises(ValueError):
                    read_table(p, ["id", "travel"])


if __name__ == "__main__":
    unittest.main()
