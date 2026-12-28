# Set Cardinality Evidence Audit — Claude Code skill

Offline, deterministic standard-library Python audit of explicitly declared set membership and separately observed aggregate counts. Python 3.9+.

## Installation and invocation

Copy the complete hidden directory `.claude/skills/set-cardinality-evidence-audit` into a project without overwriting an existing skill of that name. Where supported by your Claude Code installation, invoke the skill by name using `/set-cardinality-evidence-audit` or naturally request a finite-set cardinality audit. No live Claude Code runtime was exercised here.

Safe local installation (run from the extracted archive and set the project path first):

```sh
set -eu
project="/absolute/path/to/your/project"
src="$PWD/.claude/skills/set-cardinality-evidence-audit"
dst="$project/.claude/skills/set-cardinality-evidence-audit"
mkdir -p "$(dirname "$dst")"
test ! -e "$dst" && test ! -L "$dst" || { echo "Destination already exists" >&2; exit 1; }
mkdir "$dst"                     # atomically reserve a new directory
cp -R "$src/." "$dst/"
```

This does not overwrite an existing destination; if copying is interrupted, inspect the new directory before retrying.

The independently runnable helper does not require Claude Code:

```sh
python3 .claude/skills/set-cardinality-evidence-audit/scripts/audit.py .claude/skills/set-cardinality-evidence-audit/examples/pass.json
```

See the [self-contained schema and exit-code contract](.claude/skills/set-cardinality-evidence-audit/references/schema.md).

Run tests:

```sh
python3 -m unittest discover -s .claude/skills/set-cardinality-evidence-audit/tests -v
```

It never modifies source evidence, infers missing membership, normalizes labels, aligns rows, or computes classification statistics. A passing result means arithmetic agreement for the supplied set declarations only, not real-world completeness or a measured result.
