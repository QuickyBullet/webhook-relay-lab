import copy
import csv
import tempfile
import unittest
from pathlib import Path
from reconcile import DEMO, FIELDS, audit, cents, read, report


class Tests(unittest.TestCase):
    def setUp(self):
        self.d = copy.deepcopy(DEMO)

    def test_totals(self):
        r = audit(self.d)
        self.assertEqual([r[k] for k in ("raw","matched","repeats","held")],
                         [480000,310000,100000,70000])
        self.assertEqual({f[0] for f in r["flags"]},{"D03","D04","L06","L07"})
        self.assertEqual(r["channels"]["Social"]["crm"],2)
        html = report(r,True)
        for marker in ("3.50×","2.50×","Fictional","D04"):
            self.assertIn(marker,html)

    def test_reorder(self):
        self.assertEqual(audit(self.d), audit({k:list(reversed(v)) for k,v in self.d.items()}))

    def test_conflict(self):
        self.d["wins"].append(("D03","L04","999"))
        r=audit(self.d)
        self.assertEqual(r["matched"],210000)
        self.assertEqual(r["held"],369900)
        self.assertEqual(r["repeats"],0)

    def test_multiple_sales_per_lead(self):
        self.d["wins"].append(("D05","L01","1200.00"))
        self.assertEqual(audit(self.d)["channels"]["Search"]["deals"],3)

    def test_unmatched_repeat(self):
        self.d["wins"].append(("D04","L07","700.00"))
        r=audit(self.d)
        self.assertEqual((r["repeats"],r["held"]),(170000,70000))

    def test_no_spend(self):
        self.d["spend"][0]=("Search","0.00")
        self.assertIn("<td>—</td>",report(audit(self.d),False))

    def test_input_quality(self):
        for table, row in (("crm",("L01",)),("spend",("Social","400")),
                           ("forms",("L01","Social")),("forms",("L99","Unmapped")),
                           ("wins",("","L02","1")),("crm",(" L01",))):
            with self.subTest(table=table,row=row):
                d=copy.deepcopy(DEMO)
                d[table].append(row)
                with self.assertRaises(ValueError):
                    audit(d)

    def test_money(self):
        self.assertEqual(cents("0.01"),1)
        for s in ["-1","0.002","NaN","$2","1,500","","1e2"]:
            with self.assertRaises(ValueError):
                cents(s)

    def test_escape(self):
        self.d["crm"].append(("<script>",))
        html=report(audit(self.d),False)
        self.assertIn("&lt;script&gt;",html)
        self.assertNotIn("<script>",html)
        self.assertNotIn("Social appeared",html)

    def test_csv(self):
        with tempfile.TemporaryDirectory() as folder:
            for name,fields in FIELDS.items():
                with (Path(folder)/(name+".csv")).open("w",newline="",encoding="utf-8-sig") as f:
                    writer=csv.writer(f)
                    writer.writerow(fields)
                    writer.writerows(DEMO[name])
            self.assertEqual(audit(read(folder)),audit(DEMO))
            (Path(folder)/"wins.csv").write_text("wrong,headings\n",encoding="utf-8")
            with self.assertRaises(ValueError):
                read(folder)


if __name__=="__main__":
    unittest.main()
