#!/usr/bin/env bash
# List each commit in <base>..<head> that changes addons/ or dev/ and has no PASS line for its sha in .kiss/proofs.log.
# Also the last such commit, when no PASS line of its sha is of a run with every tour (a dev/test.sh --commit line names
# its tours: "(tours: ...)"; run 7 D15).
# A "(image)" line (dev/test.sh --image: the shipped image has no Chromium, so no tour runs) counts for neither rule.
# Old lines have no mark and stay as they are.
# Usage: dev/proof-check.sh <base>..<head>
set -Eeuo pipefail
[ $# -eq 1 ] || { echo "usage: dev/proof-check.sh <base>..<head>" >&2; exit 2; }
ROOT="$(cd "$(dirname "$0")/.." && pwd)" # this script's checkout, never the caller's folder
LOG="$(cd "$(git -C "$ROOT" rev-parse --git-common-dir)/.." && pwd)/.kiss/proofs.log"
[ -f "$LOG" ] || : # no log: every commit is unproved
lines() { grep " at $1\$" "$LOG" 2>/dev/null | grep -vF '(image)' || true; } # the PASS lines of a sha that count
for sha in $(git -C "$ROOT" rev-list --reverse "$1" -- addons dev); do
    [ -n "$(lines "$sha")" ] || git -C "$ROOT" log -1 --format='%h %s (no PASS line)' "$sha"
done
last="$(git -C "$ROOT" rev-list -1 "$1" -- addons dev)"
if [ -n "$last" ] && [ -n "$(lines "$last")" ] && ! lines "$last" | grep -qv '(tours:'; then
    git -C "$ROOT" log -1 --format='%h %s (no PASS line of a run with every tour)' "$last"
fi
