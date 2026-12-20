import unittest
from unittest.mock import patch
from io import BytesIO
import json
from contacts import fetch, FIELD


def response(items, cursor=None):
    data = {"results": [{"id": k, "properties": {FIELD: v}} for k, v in items]}
    if cursor:
        data["paging"] = {"next": {"after": cursor}}
    res = BytesIO(json.dumps(data).encode())
    res.status = 200
    return res


class Checks(unittest.TestCase):
    def test_refuse_token_on_localhost(self):
        with self.assertRaises(ValueError):
            fetch("http://127.0.0.1:80", "dummy")

    def test_incomplete_or_ambiguous_export(self):
        for pages in [
            [response([("1", "")])],
            [response([("1", "A"), ("2", "A")])],
            [response([("1", "A")], "B"), response([("1", "C")])],
            [response([], "B"), response([], "B")],
        ]:
            with self.subTest(pages=pages), patch("contacts.build_opener") as factory:
                factory.return_value.open.side_effect = pages
                with self.assertRaises(ValueError):
                    fetch("http://127.0.0.1:80")

    def test_overlapping_pages(self):
        with patch("contacts.build_opener") as factory:
            factory.return_value.open.side_effect = [
                response([("1", "A")], "B"), response([("1", "A"), ("2", "C")])]
            self.assertEqual(fetch("http://127.0.0.1:80"), (["A", "C"], [200, 200]))
