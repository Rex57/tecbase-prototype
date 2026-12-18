#!/usr/bin/env bash
# The check of deploy/release.sh with fakes first on PATH (container, git): no build, no push. About a second: bash deploy/release.test.sh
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
case "$1" in run) echo "${FAKE_IMAGE:-amd64 1.2.3}" ;; esac
EOF
cat > "$T/bin/git" <<'EOF'
#!/bin/sh
case "$*" in *"tag --points-at HEAD") printf '%s\n' "${FAKE_TAGS-v1.2.3}" ;; *"status --porcelain") printf '%s' "${FAKE_DIRTY:-}" ;; esac
EOF
chmod +x "$T/bin/"*
release() { # release [<env>...] -- <arguments>: "<exit code>", output in $T/out
    local env=() rc=0; while [ "$1" != -- ]; do env+=("$1"); shift; done; shift
    rm -f "$T/calls"; : > "$T/calls"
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
is "dry run" 0 "$(release FAKE_TAGS= "FAKE_DIRTY= M x" -- --dry-run 1.2.3)"
is "dry run: the steps" "build run tag" "$(words)"
is "dry run: the build" "build --platform linux/amd64 --build-arg TECBASE_VERSION=1.2.3 -t $N:1.2.3 $ROOT" "$(sed -n 's/^build //p' "$T/calls")"
is "dry run: the second name" "tag $N:1.2.3 $N:latest" "$(grep '^tag' "$T/calls")"
has "dry run: says so" "not pushed"

# a release: the version first, then latest
is "release" 0 "$(release -- 1.2.3)"
is "release: the steps" "build run tag push push" "$(words)"
is "release: the pushes" "$N:1.2.3 $N:latest" "$(sed -n 's/^push .* //p; s/^push \([^ ]*\)$/\1/p' "$T/calls" | paste -sd' ' -)"

# an image that is not what was asked: no second name, no push
for got in "arm64 1.2.3" "amd64 dev" "amd64 1.2.4"; do
    is "an image with [$got]" 1 "$(release FAKE_IMAGE="$got" -- 1.2.3)"; is "an image with [$got]: the steps" "build run" "$(words)"; has "an image with [$got]" "$got"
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
