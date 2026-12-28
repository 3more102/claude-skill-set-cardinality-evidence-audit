#!/usr/bin/env python3
"""Read-only finite-set cardinality evidence audit."""
import argparse
import json
import os
import stat
import sys
import unicodedata
from pathlib import Path

MAX_BYTES = 65536
MAX_ITEMS = 4096
MAX_ID_LENGTH = 256
MAX_CLAIM = (1 << 63) - 1
CLAIMS = ("union_count", "intersection_count", "a_only_count",
          "b_only_count", "symmetric_difference_count")


def strict_pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON object key")
        out[key] = value
    return out


def bounded_int(token):
    if len(token.lstrip("-")) > 19:
        raise ValueError("JSON integer exceeds supported length")
    return int(token)


def reject_float(_):
    raise ValueError("JSON fractional/exponent numbers are unsupported")


def reject_constant(_):
    raise ValueError("non-JSON constant")


def require_keys(value, required=(), optional=()):
    if type(value) is not dict:
        raise ValueError("expected JSON object")
    if set(required) - value.keys() or value.keys() - set(required) - set(optional):
        raise ValueError("missing or unexpected object keys")
    return value


def declared_set(items):
    if type(items) is not list or len(items) > MAX_ITEMS:
        raise ValueError("expected array of at most 4096 string IDs")
    out = set()
    for item in items:
        if type(item) is not str or not 1 <= len(item) <= MAX_ID_LENGTH:
            raise ValueError("ID must be a nonempty string of at most 256 code points")
        if any(unicodedata.category(ch) in ("Cc", "Cs") for ch in item):
            raise ValueError("IDs cannot contain control or surrogate code points")
        if item in out:
            raise ValueError("duplicate ID in a declared set")
        out.add(item)
    return out


def audit(doc):
    require_keys(doc, ("schema_version", "set_a", "set_b", "claims"))
    if type(doc["schema_version"]) is not int or doc["schema_version"] != 1:
        raise ValueError("schema_version must equal integer 1")
    a = declared_set(doc["set_a"])
    b = declared_set(doc["set_b"])
    claims = require_keys(doc["claims"], optional=CLAIMS)
    for value in claims.values():
        if type(value) is not int or not 0 <= value <= MAX_CLAIM:
            raise ValueError("claims must be nonnegative integers up to 2^63-1")
    expected = {"union_count": len(a | b), "intersection_count": len(a & b),
                "a_only_count": len(a - b), "b_only_count": len(b - a),
                "symmetric_difference_count": len(a ^ b)}
    checks = {}
    for field in CLAIMS:
        if field not in claims:
            checks[field] = {"status": "REVIEW", "expected": expected[field]}
        else:
            checks[field] = {"status": "PASS" if claims[field] == expected[field] else "FAIL",
                             "expected": expected[field], "claim": claims[field]}
    statuses = {value["status"] for value in checks.values()}
    overall = "FAIL" if "FAIL" in statuses else "REVIEW" if "REVIEW" in statuses else "PASS"
    return {"status": overall, "identity": "literal Unicode equality",
            "set_a_count": len(a), "set_b_count": len(b), "checks": checks}


def read_input(path):
    # Reject special files/symlinks before opening. NOFOLLOW and NONBLOCK plus
    # fstat harden against final-component replacements on supported platforms.
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("input must be a regular non-symlink file")
    flags = (os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) |
             getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0))
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("input must be a regular file")
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("input exceeds 65536 bytes")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=strict_pairs,
                      parse_int=bounded_int, parse_float=reject_float,
                      parse_constant=reject_constant)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Local UTF-8 JSON file; never overwritten")
    args = parser.parse_args()
    try:
        result = audit(read_input(args.input))
    except OSError:
        result = {"status": "INVALID", "error": "could not read input file"}
    except (UnicodeError, RecursionError, json.JSONDecodeError):
        result = {"status": "INVALID", "error": "invalid UTF-8 or malformed JSON"}
    except ValueError as err:
        result = {"status": "INVALID", "error": str(err)}
    print(json.dumps(result, sort_keys=True, ensure_ascii=True, indent=2))
    return {"PASS": 0, "FAIL": 1, "INVALID": 2, "REVIEW": 3}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
