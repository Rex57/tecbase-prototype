#!/usr/bin/env bash
# The check of deploy/release.sh with fakes first on PATH (container, git, gh, curl, sleep): no build, no push. About a second: bash deploy/release.test.sh
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
mkdir "$T/bin"; export T PATH="$T/bin:$PATH"
fail=0
is() { [ "$2" = "$3" ] || { echo "FAIL $1: expected [$2], got [$3]" >&2; fail=1; }; }
has() { grep -qF -- "$2" "$T/out" || { echo "FAIL $1: no [$2] in: $(cat "$T/out")" >&2; fail=1; }; }
cat > "$T/bin/container" <<'EOF'
#!/bin/sh
echo "$1 $2 $*" | sed -E 's/^(build|run) [^ ]+ /\1 /; s/^image ([a-z]+) image [a-z]+ /\1 /' >> "$T/calls"
case "$*" in run*) echo "${FAKE_IMAGE:-amd64 1.2.3}" ;; "image push "*:visibility-check) : > "$T/first" ;; esac
EOF
# ghcr.io with no login: FAKE_SEEN="<code of the token> <code of the tag list>", and FAKE_SEEN_AFTER once the tiny image is pushed
cat > "$T/bin/curl" <<'EOF'
#!/bin/sh
echo "ask" >> "$T/calls"
seen="${FAKE_SEEN:-403 403}"; [ ! -e "$T/first" ] || seen="${FAKE_SEEN_AFTER:-$seen}"
case "$*" in
    *"ghcr.io/token?"*"scope=repository:rex57/tecbase:pull"*) printf '{"token":"anon"}\n%s' "${seen% *}" ;;
    *"Authorization: Bearer anon"*"ghcr.io/v2/rex57/tecbase/tags/list"*) printf '%s' "${seen#* }" ;;
    *) echo "an unknown request: $*" >&2; exit 1 ;;
esac
[ "${seen% *}" != 000 ] || exit 6
EOF
cat > "$T/bin/gh" <<'EOF'
#!/bin/sh
case "$*" in "run list --workflow test.yml --commit c0ffee --status success "*) echo "${FAKE_RUNS-1}" ;; *) exit 1 ;; esac
EOF
printf '#!/bin/sh\n' > "$T/bin/sleep"
cat > "$T/bin/git" <<'EOF'
#!/bin/sh
case "$*" in *"tag --points-at HEAD") printf '%s\n' "${FAKE_TAGS-v1.2.3}" ;; *"status --porcelain") printf '%s' "${FAKE_DIRTY:-}" ;;
    *"rev-parse HEAD") echo c0ffee ;;
    *"ls-remote --tags origin") [ -z "${FAKE_NO_REMOTE:-}" ] || exit 128; for v in ${FAKE_REMOTE-v1.0.0 v1.2.3}; do printf 'abc\trefs/tags/%s\nabc\trefs/tags/%s^{}\n' "$v" "$v"; done ;; esac
EOF
chmod +x "$T/bin/"*
release() { # release [<env>...] -- <arguments>: "<exit code>", output in $T/out
    local env=() rc=0; while [ "$1" != -- ]; do env+=("$1"); shift; done; shift
    rm -f "$T/first"; : > "$T/calls"
    env X=1 ${env[@]+"${env[@]}"} bash "$ROOT/deploy/release.sh" "$@" > "$T/out" 2>&1 < /dev/null || rc=$?; echo "$rc"
}
words() { cut -d' ' -f1 "$T/calls" | paste -sd' ' -; }
one_line() { is "$1: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"; }
N=ghcr.io/rex57/tecbase

# a version that is not of the form 1.2.3, and other wrong calls: one line, before any build
for v in 1.2 v1.2.3 latest "" 1.2.3.4 "1.2.3; rm" 1.2.x --push; do
    is "release '$v'" 2 "$(release -- "$v")"; one_line "release '$v'"; has "release '$v'" "1.2.3"; is "release '$v': no build" "" "$(words)"
    is "release --dry-run '$v'" 2 "$(release -- --dry-run "$v")"; is "release --dry-run '$v': no build" "" "$(words)"
done
is "release with no version" 2 "$(release --)"; is "release with two versions" 2 "$(release -- 1.2.3 1.2.4)"; is "two versions: no build" "" "$(words)"

# --dry-run: the amd64 image with its version, the two names, no push; it needs no tag
is "dry run" 0 "$(release FAKE_TAGS= "FAKE_DIRTY= M x" FAKE_RUNS=0 "FAKE_SEEN=200 200" FAKE_REMOTE=v9.0.0 -- --dry-run 1.2.3)"
is "dry run: the steps" "build run tag" "$(words)"
is "dry run: the build" "build --platform linux/amd64 --build-arg TECBASE_VERSION=1.2.3 -t $N:1.2.3 $ROOT" "$(sed -n 's/^build //p' "$T/calls")"
is "dry run: the second name" "tag $N:1.2.3 $N:latest" "$(grep '^tag' "$T/calls")"
has "dry run: says so" "not pushed"

# a release: nobody can read the package; the tiny image, asked again, then the version, then latest
pushes() { sed -n "s|^push $N:||p" "$T/calls" | paste -sd' ' -; }
is "release" 0 "$(release -- 1.2.3)"
is "release: the steps" "ask build run build push ask push tag push" "$(words)"
is "release: the pushes" "visibility-check 1.2.3 latest" "$(pushes)"
has "release: says so" "also as latest"
is "release: a private package that answers 404 goes on" 0 "$(release "FAKE_SEEN=200 404" -- 1.2.3)"; is "release, 404: the pushes" "visibility-check 1.2.3 latest" "$(pushes)"

# anyone can read the package: nothing of TecBase is pushed
is "a public package" 1 "$(release "FAKE_SEEN=200 200" -- 1.2.3)"; one_line "a public package"; is "a public package: no build, no push" "ask ask" "$(words)"
has "a public package: why" "Anyone can read $N"; has "a public package: what to do" "The owner must delete the package"
is "a package that the first push makes public" 1 "$(release "FAKE_SEEN_AFTER=200 200" -- 1.2.3)"; is "made public: only the tiny image" "visibility-check" "$(pushes)"
has "made public: what to do" "The owner must delete the package"
# no clear answer is not a "no"
for seen in "000 000" "500 500" "429 429" "200 500" "200 000" "302 302"; do
    is "ghcr.io answers [$seen]" 1 "$(release "FAKE_SEEN=$seen" -- 1.2.3)"; is "ghcr.io answers [$seen]: no push" "" "$(pushes)"; has "ghcr.io answers [$seen]" "does not say whether anyone can read"
    is "then [$seen]" 1 "$(release "FAKE_SEEN_AFTER=$seen" -- 1.2.3)"; is "then [$seen]: only the tiny image" "visibility-check" "$(pushes)"
done

# latest goes only to the highest version tag of the repo
for higher in v1.2.4 v1.10.0 v2.0.0; do
    is "release under $higher" 0 "$(release "FAKE_REMOTE=v1.0.0 $higher v1.2.3" -- 1.2.3)"; is "release under $higher: the pushes" "visibility-check 1.2.3" "$(pushes)"
    has "release under $higher: says so" "latest stays: ${higher#v} is a higher version"; is "release under $higher: no name latest" "" "$(grep '^tag' "$T/calls" || true)"
done
is "other tags do not count" 0 "$(release "FAKE_REMOTE=v1.2.3 v9.9 v9.9.9-rc1 nightly-9.9.9 run9" -- 1.2.3)"; is "other tags do not count: the pushes" "visibility-check 1.2.3 latest" "$(pushes)"
is "a tag that is only on this checkout" 0 "$(release "FAKE_REMOTE=v1.0.0" -- 1.2.3)"; is "a tag that is only on this checkout: latest" "visibility-check 1.2.3 latest" "$(pushes)"
is "the repo does not answer" yes "$([ "$(release FAKE_NO_REMOTE=1 -- 1.2.3)" != 0 ] && echo yes)"; is "the repo does not answer: no build" "" "$(words)"

# a release needs a passed run of test.yml for its commit
for runs in 0 "" x; do
    is "passed runs [$runs]" 1 "$(release FAKE_RUNS="$runs" -- 1.2.3)"; one_line "passed runs [$runs]"; has "passed runs [$runs]" "dev/github-test.sh c0ffee"; is "passed runs [$runs]: no build" "" "$(words)"
done
is "two passed runs" 0 "$(release FAKE_RUNS=2 -- 1.2.3)"

# an image that is not what was asked: no second name, no push
for got in "arm64 1.2.3" "amd64 dev" "amd64 1.2.4"; do
    is "an image with [$got]" 1 "$(release FAKE_IMAGE="$got" -- 1.2.3)"; is "an image with [$got]: the steps" "ask build run" "$(words)"; has "an image with [$got]" "$got"
done
# a push needs the version's tag on this commit, and no local change
for tags in "" v1.2.2 "v1.2.30" "1.2.3"; do
    is "tags [$tags]" 1 "$(release FAKE_TAGS="$tags" -- 1.2.3)"; one_line "tags [$tags]"; has "tags [$tags]" "v1.2.3"; is "tags [$tags]: no build" "" "$(words)"
done
is "a commit with two tags" 0 "$(release "FAKE_TAGS=v1.2.3
other" -- 1.2.3)"
is "a local change" 1 "$(release "FAKE_DIRTY= M addons/x.py" -- 1.2.3)"; one_line "a local change"; is "a local change: no build" "" "$(words)"

[ "$fail" = 0 ] && echo "release check: ok"
exit "$fail"
