import unittest
from survey import audit


class SurveyTests(unittest.TestCase):
    def test_same_text_different_ids(self):
        self.assertEqual(audit([("1", "A"), ("2", "a")])["themes"], {"a": 2})

    def test_repeated_answer(self):
        self.assertEqual(audit([("1", "A"), ("1", " a ")])["counted"], 1)

    def test_conflicting_answers(self):
        out = audit([("1", "A"), ("1", "B"), ("2", "B")])
        self.assertEqual(out["themes"], {"b": 1})
        self.assertEqual(len(out["review"]), 2)

    def test_empty_and_incomplete(self):
        self.assertEqual(audit([])["received"], 0)
        self.assertEqual(audit([(" ", "A"), ("1", " ")])["counted"], 0)

    def test_leading_zeros(self):
        self.assertEqual(audit([("01", "x"), ("1", "x")])["counted"], 2)

    def test_large_export(self):
        out = audit((str(i % 49000), "delivery") for i in range(50000))
        self.assertEqual((out["received"], out["counted"], len(out["review"])), (50000, 49000, 1000))


if __name__ == "__main__":
    unittest.main()
