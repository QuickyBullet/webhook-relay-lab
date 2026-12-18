import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from contract_check import check_schema, load_json, main, validate

BASE = Path(__file__).parent / "examples"


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.contract = load_json(BASE / "order-contract.json")

    def test_healthy_and_new_optional_field(self):
        self.assertEqual(validate(self.contract, load_json(BASE / "healthy.json")), [])

    def test_nested_regression(self):
        result = validate(self.contract, load_json(BASE / "regression.json"))
        self.assertEqual({(r["path"], r["code"]) for r in result}, {
            ("/total_cents", "TYPE"), ("/status", "ENUM"), ("/items/0/sku", "MISSING")
        })

    def test_bool_is_not_integer(self):
        self.assertEqual(validate({"type": "integer"}, True)[0]["code"], "TYPE")

    def test_integer_is_number(self):
        self.assertFalse(validate({"type": "number"}, 1))

    def test_null_strict(self):
        self.assertFalse(validate({"type": "null"}, None))
        self.assertTrue(validate({"type": "string"}, None))

    def test_strict_unknown_field_and_escaped_pointer(self):
        schema = {"type": "object", "additionalProperties": False}
        result = validate(schema, {"a/~b": 1})
        self.assertEqual(result[0]["path"], "/a~1~0b")

    def test_array_checks_every_element(self):
        result = validate({"type": "array", "items": {"type": "string"}}, [1, "a", 2])
        self.assertEqual([r["path"] for r in result], ["/0", "/2"])

    def test_malformed_contract_is_rejected(self):
        for schema in ({"type": "object", "required": ["x"]},
                       {"type": "array"}, {"type": "string", "format": "email"},
                       {"type": "boolean", "enum": [1]}):
            with self.subTest(schema=schema), self.assertRaises(ValueError):
                check_schema(schema)

    def test_duplicate_json_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "data.json"
            p.write_text('{"x": 1, "x": 2}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_json(p)

    def test_non_finite_numbers_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "data.json"
            for value in ("NaN", "1e999"):
                p.write_text(value, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_json(p)

    def test_cli_exit_codes_and_json_report(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = main([str(BASE / "order-contract.json"),
                         str(BASE / "healthy.json"),
                         str(BASE / "regression.json"), "--format", "json"])
        self.assertEqual(code, 1)
        self.assertEqual([len(x["violations"]) for x in json.loads(out.getvalue())], [0, 3])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main([str(BASE / "order-contract.json"),
                                   str(BASE / "healthy.json")]), 0)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main([str(BASE / "missing.json"),
                                   str(BASE / "healthy.json")]), 2)


if __name__ == "__main__":
    unittest.main()
