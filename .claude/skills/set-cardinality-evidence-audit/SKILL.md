---
name: set-cardinality-evidence-audit
description: Reconcile separately reported union, intersection, A-only, B-only and symmetric-difference counts against two explicitly supplied finite ID sets using exact literal identity. Use for inventory, membership, or coverage cardinality audits; not for classification metrics, row alignment, or inferring missing membership.
---

# Set cardinality evidence audit

1. Obtain the two complete declared finite ID collections and the separately reported counts. Do not infer IDs, match rows by position, trim labels, apply normalization or silently deduplicate. An absent set is not an empty set. Duplicate IDs within a declared set require clarification.
2. Build the local JSON input as specified in [references/schema.md](references/schema.md). Include only claims actually provided; leave unknown claims absent. An empty set must be explicitly supplied as an empty array.
3. Run `python3 .claude/skills/set-cardinality-evidence-audit/scripts/audit.py INPUT.json` from the project root (or invoke the helper from its installed location). Interpret the output and exit status; do not silently coerce invalid evidence.
4. Explain each expected and supplied count, distinguishing PASS (all five match), FAIL (one or more mismatches), REVIEW (claims missing, none mismatch), and INVALID (unsupported/malformed input). A mismatch overrides missing claims.
5. The checker counts declared exact string identities only. It cannot establish real-world completeness, resolve aliases, establish row correspondence, or certify classification metrics. It reads a regular local JSON file and reports to stdout; it does not modify evidence or contact external services.
