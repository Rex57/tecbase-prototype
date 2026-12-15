#!/usr/bin/env bash
# List each commit in <base>..<head> that changes addons/ or dev/ and has no PASS line for its sha in .kiss/proofs.log.
# Also the last such commit, when no PASS line of its sha is of a run with every tour (a dev/test.sh --commit line names
# its tours: "(tours: ...)"; run 7 D15).
# Usage: dev/proof-check.sh <base>..<head>
set -Eeuo pipefail
[ $# -eq 1 ] || { echo "usage: dev/proof-check.sh <base>..<head>" >&2; exit 2; }
ROOT="$(cd "$(dirname "$0")/.." && pwd)" # this script's checkout, never the caller's folder
LOG="$(cd "$(git -C "$ROOT" rev-parse --git-common-dir)/.." && pwd)/.kiss/proofs.log"
[ -f "$LOG" ] || : # no log: every commit is unproved
for sha in $(git -C "$ROOT" rev-list --reverse "$1" -- addons dev); do
    grep -q " at $sha\$" "$LOG" 2>/dev/null || git -C "$ROOT" log -1 --format='%h %s (no PASS line)' "$sha"
done
last="$(git -C "$ROOT" rev-list -1 "$1" -- addons dev)"
if [ -n "$last" ] && grep -q " at $last\$" "$LOG" 2>/dev/null && ! grep " at $last\$" "$LOG" | grep -qv '(tours:'; then
    git -C "$ROOT" log -1 --format='%h %s (no PASS line of a run with every tour)' "$last"
fi
