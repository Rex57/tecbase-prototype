#!/usr/bin/env bash
# The proof of a commit on GitHub Actions (run 7 D21): push it, wait for the run, bring the PASS line back.
# Usage: dev/github-test.sh [--full] [<commit>]   (default HEAD)
#   Pushes the commit to the branch ci/<short sha> (--full: ci-full/<short sha>, the run of the close: --all, --image and
#   Odoo's till tests), waits for its run, downloads the PASS line (--full: two), checks that each is for the full sha of
#   the commit, adds it to .kiss/proofs.log of the main checkout (where dev/test.sh writes it) and deletes the remote branch.
#   Exit 0: the PASS line is in the log. Exit 1: the run failed (the failing tests are printed; the logs are in
#   .kiss/github/<short sha>/ (--full: <short sha>-full/) and at the run's address) or a PASS line is wrong. Exit 2: the call cannot start.
#   The push and the delete run as the account Rex57; everything else as the active gh account. No gh auth switch.
#   GT_POLL (seconds between two asks, default 20) and GT_WAIT (give up after, default 7200) are for the check script.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FULL=""
COMMIT=HEAD
for a; do
    case "$a" in
        --full) FULL=1 ;;
        -*) echo "usage: dev/github-test.sh [--full] [<commit>]" >&2; exit 2 ;;
        *) COMMIT="$a" ;;
    esac
done
sha="$(git -C "$ROOT" rev-parse --verify -q "$COMMIT^{commit}")" || { echo "no commit $COMMIT" >&2; exit 2; }
short="${sha:0:7}"
git -C "$ROOT" cat-file -e "$sha:.github/workflows/test.yml" 2>/dev/null ||
    { echo "refused: the tree of $short has no .github/workflows/test.yml, so a push would run nothing" >&2; exit 2; }
branch="ci/$short"; [ -z "$FULL" ] || branch="ci-full/$short"
want=1; [ -z "$FULL" ] || want=2
main="$(cd "$(git -C "$ROOT" rev-parse --path-format=absolute --git-common-dir)/.." && pwd)"
export GH_REPO="$(git -C "$ROOT" remote get-url origin | sed -E 's#\.git$##; s#^.*github\.com[:/]##')"
poll="${GT_POLL:-20}"

rex() { GH_TOKEN="$(gh auth token --user Rex57)" "$@"; }
push() { rex git -C "$ROOT" -c credential.helper= -c 'credential.helper=!gh auth git-credential' push -q origin "$@"; }
pushed=""
trap 'rc=$?; [ -z "$pushed" ] || push --delete "$branch" || echo "could not delete the branch $branch on GitHub: delete it by hand" >&2; exit $rc' EXIT

runs() { # the runs of the commit on the branch, the newest first
    gh run list --workflow test.yml --branch "$branch" --event push --json databaseId,headSha |
        python3 -c 'import json,sys; print(*(r["databaseId"] for r in json.load(sys.stdin) if r["headSha"] == sys.argv[1]), sep="\n")' "$sha"
}
old="$(runs)" # an earlier call for this commit: its runs are not this push's

echo "==> push $short to $branch"
push "$sha:refs/heads/$branch"
pushed=1

echo "==> wait for the run"
id=""
while [ -z "$id" ]; do
    id="$(runs)"
    id="$(grep -vxF "$old" <<< "$id" | head -1 || true)"
    [ -n "$id" ] || { [ "$SECONDS" -lt "${GT_WAIT:-7200}" ] || { echo "no run for $branch" >&2; exit 1; }; sleep "$poll"; }
done
while :; do
    read -r status conclusion url < <(gh run view "$id" --json status,conclusion,url |
        python3 -c 'import json,sys; d = json.load(sys.stdin); print(d["status"], d["conclusion"] or "-", d["url"])')
    [ "$status" != completed ] || break
    [ "$SECONDS" -lt "${GT_WAIT:-7200}" ] || { echo "the run does not finish: $url" >&2; exit 1; }
    sleep "$poll"
done

dir="$main/.kiss/github/$short${FULL:+-full}"
rm -rf "$dir"; mkdir -p "$dir"
if [ "$conclusion" != success ]; then
    gh run download "$id" -D "$dir" >/dev/null 2>&1 || true
    echo "the run $conclusion: $url" >&2
    echo "the failing tests:" >&2
    grep -rhE ' (FAIL|ERROR): |FAILED at step|NEW FAILURES' "$dir" 2>/dev/null | sed -E 's/^[0-9:]+ //' | sort -u | head -40 >&2 || true
    echo "the logs: $dir" >&2
    exit 1
fi
gh run download "$id" -n proofs -D "$dir"
lines="$(cat "$dir/proofs.log" 2>/dev/null || true)"
[ "$(printf '%s\n' "$lines" | grep -c .)" = "$want" ] || { echo "$dir/proofs.log has not $want PASS line(s)" >&2; exit 1; }
while IFS= read -r line; do
    case "$line" in "PASS "*) [ "${line##* at }" = "$sha" ] || { echo "a PASS line is not for $sha: $line" >&2; exit 1; } ;; *) echo "not a PASS line: $line" >&2; exit 1 ;; esac
done <<< "$lines"
mkdir -p "$main/.kiss"
while IFS= read -r line; do
    grep -qxF "$line" "$main/.kiss/proofs.log" 2>/dev/null || echo "$line" >> "$main/.kiss/proofs.log"
    echo "$line"
done <<< "$lines"
echo "run: $url"
