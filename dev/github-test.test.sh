#!/usr/bin/env bash
# The check of dev/github-test.sh with a fake gh and a local folder as the remote. No GitHub, no push to GitHub; a few seconds:
# bash dev/github-test.test.sh
set -Eeuo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
git init -q --bare "$T/remote.git"
git clone -q "$T/remote.git" "$T/main" 2>/dev/null
cd "$T/main"; git config user.email t@t; git config user.name t
mkdir dev; cp "$HERE/github-test.sh" dev/
echo a > f; git add .; git commit -qm "no workflow"; NOWF="$(git rev-parse HEAD)"
mkdir -p .github/workflows; echo "on: push" > .github/workflows/test.yml; git add .; git commit -qm "workflow"; SHA="$(git rev-parse HEAD)"
mkdir "$T/bin"
cat > "$T/bin/gh" <<'EOF'
#!/usr/bin/env bash
echo "gh $*" >> "$T/gh.log"
case "$1 $2" in
    "auth token") echo tok ;;
    "auth switch") exit 1 ;;
    "run list") # an old failed run 3 of the same commit when OLD is set; the new run 7 shows from the second ask after the push
        runs=""; [ -z "${OLD-}" ] || runs="{\"databaseId\": 3, \"headSha\": \"$SHA\"}"
        if git --git-dir="$T/remote.git" rev-parse --verify -q "refs/heads/$(echo "$*" | sed -E 's/.*--branch ([^ ]+).*/\1/')" >/dev/null; then
            [ ! -e "$T/asked" ] || runs="{\"databaseId\": 7, \"headSha\": \"$SHA\"}${runs:+, $runs}"
            touch "$T/asked"
        fi
        echo "[$runs]" ;;
    "run view") [ "$3" = 7 ] || MODE_CONCLUSION=failure
        echo "{\"status\": \"completed\", \"conclusion\": \"$MODE_CONCLUSION\", \"url\": \"https://example/$3\"}" ;;
    "run download")
        while [ $# -gt 0 ]; do [ "$1" != -D ] || d="$2"; shift; done
        if [ "$MODE_CONCLUSION" = success ]; then printf '%s\n' "$PROOF" > "$d/proofs.log"
        else mkdir -p "$d/part-a"; echo "12:00:00 ERROR: TestShopTill1440.test_x" > "$d/part-a/test.log"; fi ;;
    *) exit 1 ;;
esac
EOF
chmod +x "$T/bin/gh"; export T SHA PATH="$T/bin:$PATH" GT_POLL=0 GT_WAIT=5
fail=0
is() { [ "$2" = "$3" ] || { echo "FAIL $1: expected [$2], got [$3]" >&2; fail=1; }; }
remote_branches() { git --git-dir="$T/remote.git" branch --list | wc -l | tr -d ' '; }
run() { rc=0; rm -f "$T/asked"; MODE_CONCLUSION="$1" PROOF="$2" bash dev/github-test.sh "${@:3}" >"$T/out" 2>"$T/err" || rc=$?; }

run success "PASS m at $SHA" "$NOWF"
is "a commit without the workflow is refused" 2 "$rc"; is "nothing pushed" 0 "$(remote_branches)"

run success "PASS m at $SHA"
is "success" 0 "$rc"
is "the PASS line is in the log" "PASS m at $SHA" "$(cat .kiss/proofs.log)"
is "the branch is deleted" 0 "$(remote_branches)"
is "the push was seen by the run list" yes "$(grep -q 'run list.*ci/' "$T/gh.log" && echo yes)"
run success "PASS m at $SHA"
is "the same line twice" 1 "$(grep -c . .kiss/proofs.log)"

OLD=1 run success "PASS m at $SHA"
is "a second call for one commit reads the new run" "0 run: https://example/7" "$rc $(tail -1 "$T/out")"

rm .kiss/proofs.log
run success "PASS m at ${SHA:0:7}"
is "a PASS line of another sha fails" 1 "$rc"; is "and is not added" no "$([ -e .kiss/proofs.log ] && echo yes || echo no)"; is "branch deleted" 0 "$(remote_branches)"

run failure ""
is "a failed run" 1 "$rc"
grep -q "TestShopTill1440.test_x" "$T/err" || is "the failing test is named" yes no
is "branch deleted after a failure" 0 "$(remote_branches)"

run success "PASS m at $SHA" --full
is "--full wants two lines" 1 "$rc"
run success "$(printf 'PASS m at %s\nPASS tecbase (image) at %s' "$SHA" "$SHA")" --full
is "--full with two lines" 0 "$rc"; is "two lines added" 2 "$(grep -c . .kiss/proofs.log)"
# The two runs of one commit go side by side: neither takes the other's results away.
run success "PASS m at $SHA"
is "the results of the normal run and of --full" "1 2" "$(grep -c . ".kiss/github/${SHA:0:7}/proofs.log") $(grep -c . ".kiss/github/${SHA:0:7}-full/proofs.log" 2>/dev/null)"
is "the branch of --full" yes "$(grep -q 'ci-full/' "$T/gh.log" && echo yes)"
is "Rex57 pushes, no switch" 0 "$(grep -c 'auth switch' "$T/gh.log")"
grep -q 'auth token --user Rex57' "$T/gh.log" || is "the token of Rex57 is used" yes no
[ "$fail" = 0 ] && echo "github-test check: ok"
exit "$fail"
