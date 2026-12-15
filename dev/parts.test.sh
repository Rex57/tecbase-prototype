#!/usr/bin/env bash
# The check of the parts of the GitHub run (run 7 D21): dev/tours.sh part_*, dev/test.sh --part, the matrix in the workflow.
# No container; about a second: bash dev/parts.test.sh
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/dev/tours.sh"
fail=0
is() { # is <what> <expected> <got>
    [ "$2" = "$3" ] || { echo "FAIL $1: expected [$2], got [$3]" >&2; fail=1; }
}

# 1. Each named class is a test class of tecbase, and no class is in two parts.
named=""
for p in $(part_names); do
    for c in $(part_classes "$p"); do
        grep -qE "^class $c\(" "$ROOT"/addons/tecbase/tests/*.py || is "class $c exists" yes no
        case " $named " in *" $c "*) is "class $c in one part" once twice ;; esac
        named="$named $c"
    done
done
is "rest names no class" "" "$(part_classes rest)"

# 2. The tags: a part with a list runs only its classes; rest is the whole pass 1 minus every listed class, by exclusion.
base="/tecbase,/tecbase_theme"
for p in $(part_names); do
    [ "$p" != rest ] || continue
    want="$(for c in $(part_classes "$p"); do printf '/tecbase:%s\n' "$c"; done | paste -sd, -)"
    is "tags of part $p" "$want" "$(part_tags "$p" "$base")"
done
want="$base$(for c in $named; do printf ',-/tecbase:%s' "$c"; done)"
is "tags of rest" "$want" "$(part_tags rest "$base")"

# 3. The matrix of the workflow lists the same parts, and up.
matrix="$(sed -n 's/^ *part: \[\(.*\)\].*/\1/p' "$ROOT/.github/workflows/test.yml" | head -1 | tr -d ' ' | tr ',' ' ')"
is "workflow matrix" "$(part_names) up" "$matrix"

# 4. dev/test.sh refuses what it cannot do, before any container call. A fake `container` that records its calls and
# fails is first on PATH: a broken refusal (or a mutant of it) never reaches the real program or the shared containers.
FAKE="$(mktemp -d)"; trap 'rm -rf "$FAKE"' EXIT
printf '#!/bin/sh\necho "$*" >> "%s/calls"\nexit 1\n' "$FAKE" > "$FAKE/container"; chmod +x "$FAKE/container"
for args in "x --part zzz" "x --part" "--all --part a" "x --quick --part a" "x --commit --part a"; do
    rc=0; PATH="$FAKE:$PATH" "$ROOT/dev/test.sh" $args >/dev/null 2>&1 || rc=$?
    is "dev/test.sh $args" 2 "$rc"
done
is "no container call" "" "$(cat "$FAKE/calls" 2>/dev/null || true)"
[ "$fail" = 0 ] && echo "parts check: ok"
exit "$fail"
