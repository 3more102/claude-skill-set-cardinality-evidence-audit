# Input schema and CLI contract

Use one UTF-8 JSON object with exactly these four keys:

- `schema_version`: integer 1.
- `set_a`, `set_b`: arrays of up to 4,096 unique string IDs each. Empty arrays are valid and mean explicitly empty membership. IDs have 1–256 Unicode code points; control (Unicode category Cc) and surrogate (Cs) code points are rejected. IDs are compared exactly as decoded Unicode strings: no case folding, normalization, whitespace trimming or type coercion. Duplicates within either set are invalid; membership in both sets is ordinary intersection membership.
- `claims`: object with zero to five optional keys. Each supplied count must be an integer from 0 to 2^63−1. Numeric strings, booleans, decimals and exponent notation are invalid.
  - `union_count`: number in either set.
  - `intersection_count`: number in both sets.
  - `a_only_count`: number in A but not B.
  - `b_only_count`: number in B but not A.
  - `symmetric_difference_count`: number in exactly one set.

The file is capped at 65,536 bytes including whitespace. Duplicate JSON object keys, unexpected keys, invalid UTF-8, non-JSON constants and malformed types are rejected. The input must be a regular non-symlink file (special files/directories rejected); POSIX final-component replacement protections are used where available. Output is deterministic structured JSON to stdout; ID strings are not echoed. No output files are written.

Exit codes:
- 0 PASS: every claim supplied and equals its expected count.
- 1 FAIL: at least one supplied claim mismatches, even if other claims are absent.
- 2 INVALID: malformed or unsupported evidence; no results are asserted.
- 3 REVIEW: at least one claim missing, with no supplied mismatch.

Output shape for PASS, FAIL and REVIEW: `status`, `identity` (literal Unicode equality), `set_a_count`, `set_b_count`, and `checks`. Each check maps a declared field name to `status`, `expected`, and `claim` if supplied. For INVALID, output contains only `status` and an explanatory `error`.

A structurally valid but unreasonably large count within the stated integer range is a mismatch, not a coerced value. An absent claim has expected count and REVIEW without inventing a supplied count.

Examples: [pass](../examples/pass.json), [review](../examples/review.json), [fail](../examples/fail.json).
