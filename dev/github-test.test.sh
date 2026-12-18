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
    "run view") # HELD: so many attempts get a server that holds the port; BESIDE: what else fails in them (a step, or "stopped": a job that ends with no failed step)
        n="$(cat "$T/attempt")"; [ "$3" = 7 ] || MODE_CONCLUSION=failure
        if [ "$5" = jobs ]; then
            step() { echo "{\"name\": \"$1\", \"conclusion\": \"$2\", \"steps\": [{\"name\": \"Set up job\", \"conclusion\": \"success\"}, {\"name\": \"$3\", \"conclusion\": \"$4\"}, {\"name\": \"The rest\", \"conclusion\": \"skipped\"}]}"; }
            held="$(step "deploy 24.04" failure "Ports 80 and 443 of this GitHub server are free" failure)"; [ "$n" -le "${HELD:-0}" ] || held="$(step "deploy 24.04" success x success)"
            case "${BESIDE-}" in "") beside="$(step "part a" success x success)" ;; stopped) beside="$(step "part a" cancelled x cancelled)" ;; *) beside="$(step "part a" failure "$BESIDE" failure)" ;; esac
            echo "{\"jobs\": [$held, $beside, $(step proof skipped x skipped)]}"; exit
        fi
        [ "$n" -gt "${HELD:-0}" ] || MODE_CONCLUSION=failure
        if [ -e "$T/lag" ]; then rm "$T/lag"; n=$((n - 1)); MODE_CONCLUSION=failure; fi # just after a rerun GitHub still shows the attempt before
        echo "{\"attempt\": $n, \"status\": \"completed\", \"conclusion\": \"$MODE_CONCLUSION\", \"url\": \"https://example/$3\"}" ;;
    "run rerun") [ "$*" = "run rerun 7 --failed" ] && [ "$GH_TOKEN" = tok ] || exit 1
        echo $(($(cat "$T/attempt") + 1)) > "$T/attempt"; touch "$T/lag"; echo rerun >> "$T/reruns" ;;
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
run() { rc=0; rm -f "$T/asked" "$T/lag"; echo 1 > "$T/attempt"; : > "$T/reruns"; MODE_CONCLUSION="$1" PROOF="$2" bash dev/github-test.sh "${@:3}" >"$T/out" 2>"$T/err" || rc=$?; }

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

reruns() { grep -c . "$T/reruns" || true; }
is "a failed run: no rerun" 0 "$(reruns)"

# A GitHub server that holds port 80 or 443 itself (run 10 F16): the failed jobs run again, up to 3 times; beside any other failure, none
for n in 1 3; do
    rm -f .kiss/proofs.log; HELD=$n run success "PASS m at $SHA"
    is "$n such server(s), then a free one" "0 $n PASS m at $SHA" "$rc $(reruns) $(cat .kiss/proofs.log)"
    is "$n such server(s): the RERUN lines" "$n of 3" "$(sed -n 's/^RERUN .* \([0-9] of 3\)$/\1/p' "$T/out" | tail -1)"; is "$n such server(s): a line for each" "$n" "$(grep -c '^RERUN ' "$T/out")"
done
rm -f .kiss/proofs.log; HELD=4 run success "PASS m at $SHA"
is "4 such servers in a row" "1 3 no" "$rc $(reruns) $([ -e .kiss/proofs.log ] && echo yes || echo no)"; is "4 such servers: branch deleted" 0 "$(remote_branches)"
grep -q "held port 80 or 443 itself" "$T/err" || is "4 such servers: the cause is named" yes no
for b in "dev/test.sh" stopped; do
    BESIDE="$b" HELD=1 run failure ""; is "such a server beside another failure [$b]: no rerun" "1 0" "$rc $(reruns)"
done
is "the step has the name that the workflow gives it" 1 "$(grep -cxF "      - name: $(sed -n 's/^PORTS_STEP="\([^"]*\)".*/\1/p' "$HERE/github-test.sh")" "$HERE/../.github/workflows/test.yml")"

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
