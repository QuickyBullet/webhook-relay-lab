"""Validate representative API responses against a small, explicit contract."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

TYPES = {"object", "array", "string", "integer", "number", "boolean", "null"}
KEYS = {"type", "properties", "required", "items", "enum", "additionalProperties"}
MAX_BYTES = 2_000_000


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key!r}")
        result[key] = value
    return result


def finite(value):
    raise ValueError(f"Non-finite JSON number: {value}")


def load_json(path):
    with Path(path).open("rb") as source:
        raw = source.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("JSON input exceeds 2 MB")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique,
                      parse_constant=finite, parse_float=checked_float)


def checked_float(token):
    value = float(token)
    if not math.isfinite(value):
        raise ValueError("JSON number exceeds finite floating-point range")
    return value


def json_type(value):
    if value is None:
        return "null"
    if type(value) is bool:
        return "boolean"
    if type(value) is int:
        return "integer"
    if type(value) is float:
        return "number"
    if type(value) is str:
        return "string"
    if type(value) is list:
        return "array"
    return "object"


def check_schema(s, path="#"):
    if not isinstance(s, dict) or set(s) - KEYS:
        raise ValueError(f"{path}: unsupported or malformed contract")
    if not isinstance(s.get("type"), str) or s["type"] not in TYPES:
        raise ValueError(f"{path}: type must be one supported JSON type")
    t = s["type"]
    if "enum" in s:
        if not isinstance(s["enum"], list) or not s["enum"]:
            raise ValueError(f"{path}: enum must be a nonempty list")
        if t in {"array", "object"}:
            raise ValueError(f"{path}: enum supports scalar types only")
        if any(not type_matches(x, t) for x in s["enum"]):
            raise ValueError(f"{path}: enum value does not match type")
    if t == "object":
        props = s.get("properties", {})
        required = s.get("required", [])
        if not isinstance(props, dict) or not isinstance(required, list):
            raise ValueError(f"{path}: invalid properties or required")
        if any(not isinstance(k, str) or k not in props for k in required):
            raise ValueError(f"{path}: required fields must be declared")
        if len(set(required)) != len(required):
            raise ValueError(f"{path}: duplicate required field")
        if type(s.get("additionalProperties", True)) is not bool:
            raise ValueError(f"{path}: additionalProperties must be boolean")
        if "items" in s:
            raise ValueError(f"{path}: items only applies to arrays")
        for k, child in props.items():
            check_schema(child, pointer(path, k))
    elif t == "array":
        if "items" not in s:
            raise ValueError(f"{path}: arrays require an items contract")
        if any(k in s for k in ("properties", "required", "additionalProperties")):
            raise ValueError(f"{path}: object-only keyword on array")
        check_schema(s["items"], pointer(path, "items"))
    elif any(k in s for k in ("items", "properties", "required", "additionalProperties")):
        raise ValueError(f"{path}: object/array keyword on scalar")


def pointer(path, key):
    return path + "/" + str(key).replace("~", "~0").replace("/", "~1")


def type_matches(value, expected):
    actual = json_type(value)
    return actual == expected or (expected == "number" and actual == "integer")


def validate(schema, data):
    check_schema(schema)
    errors = []

    def add(path, code, message):
        errors.append({"path": path, "code": code, "message": message})

    def visit(rule, value, path):
        expected = rule["type"]
        if not type_matches(value, expected):
            add(path, "TYPE", f"Expected {expected}, got {json_type(value)}")
            return
        if "enum" in rule and value not in rule["enum"]:
            add(path, "ENUM", "Value is outside the contract's allowed set")
        if expected == "object":
            props = rule.get("properties", {})
            for key in sorted(rule.get("required", [])):
                if key not in value:
                    add(pointer(path, key), "MISSING", "Required property is missing")
            for key in sorted(value):
                if key in props:
                    visit(props[key], value[key], pointer(path, key))
                elif not rule.get("additionalProperties", True):
                    add(pointer(path, key), "UNKNOWN", "Unexpected property")
        elif expected == "array":
            for i, item in enumerate(value):
                visit(rule["items"], item, pointer(path, i))

    visit(schema, data, "")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    parser.add_argument("responses", nargs="+", type=Path)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)
    try:
        schema = load_json(args.contract)
        check_schema(schema)
        rows = []
        for path in args.responses:
            violations = validate(schema, load_json(path))
            rows.append({"file": path.as_posix(), "violations": violations})
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Cannot check input: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(rows, indent=2, ensure_ascii=True))
    else:
        for row in rows:
            errors = row["violations"]
            print(f"{'FAIL' if errors else 'PASS'}  {row['file']}  ({len(errors)} violations)")
            for item in errors:
                print(f"  {item['code']:7} {item['path'] or '/'}: {item['message']}")
    return 1 if any(r["violations"] for r in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
