#!/usr/bin/env bash
# List each commit in <base>..<head> that changes addons/ or dev/ and has no PASS line for its sha in .kiss/proofs.log.
# Usage: dev/proof-check.sh <base>..<head>
set -Eeuo pipefail
[ $# -eq 1 ] || { echo "usage: dev/proof-check.sh <base>..<head>" >&2; exit 2; }
LOG="$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.kiss/proofs.log"
[ -f "$LOG" ] || : # no log: every commit is unproved
for sha in $(git rev-list --reverse "$1" -- addons dev); do
    grep -q " at $sha\$" "$LOG" 2>/dev/null || git log -1 --format='%h %s (no PASS line)' "$sha"
done
