# Offline verification

- Seven standard-library unit test methods passed.
- Exhaustive independent list-membership oracle across all 4,096 pairings of subsets of a six-ID Unicode universe: 4,096 complete correct claims plus 61,440 missing/mismatched/mismatch-with-missing controls, checking complete structured reports.
- 128 seeded larger set pairs and 128 order permutations, plus 32 actual CLI invocations checking complete expected JSON reports and exit codes.
- Deterministic CLI replays for PASS/FAIL/REVIEW examples; source input bytes and directory contents unchanged across all CLI tests.
- Literal Unicode/case/whitespace identities, empty sets, 256-codepoint IDs, both full 4,096-item sets, exact 65,536-byte cap, malformed UTF-8/JSON, duplicate keys/members, invalid claims and unsupported types, nonregular input rejection, and upper bound claim still treated as mismatch rather than invalid.
- Self-contained installed-folder replay and no-overwrite target check; skill-creator structural validator run.
- No live Claude Code runtime invocation, no external calls or remote publication, and no real-world set membership/completeness certification.
