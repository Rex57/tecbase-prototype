#!/usr/bin/env bash
# The check of the database that dev/start.sh opens (run 8 N12): in a checkout that is not the main one it needs --db, so it never updates
# the owner's tecbase or tecbase_demo; dev/test.sh and dev/test-one.sh start it without a dev database.
# No container: a fake "container" first on PATH records its calls and fails. About a second: bash dev/start.test.sh
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
T="$(cd "$(mktemp -d)" && pwd -P)"; trap 'rm -rf "$T"' EXIT
fail=0
is() { # is <what> <expected> <got>
    [ "$2" = "$3" ] || { echo "FAIL $1: expected [$2], got [$3]" >&2; fail=1; }
}
mkdir "$T/bin"
printf '#!/bin/sh\necho "$*" >> "%s/calls"\nexit 1\n' "$T" > "$T/bin/container"; chmod +x "$T/bin/container"
export PATH="$T/bin:$PATH"
unset START_NO_DB

# A main checkout, a git worktree of it, and a clone under .kiss/ (a reviewer's).
main="$T/main"; mkdir -p "$main/dev"
cp "$ROOT"/dev/*.sh "$main/dev/"
git init -q "$main"; git -C "$main" add dev; git -C "$main" -c user.name=t -c user.email=t@t commit -q -m one
git -C "$main" worktree add -q "$T/tree" -b tree
git clone -q "$main" "$main/.kiss/scratch/clone"

start() { # start <checkout> <arguments>: "<exit code> <container calls: yes or no>"; a start that goes on stops at the fake container, with 1
    local rc=0 root="$1"; shift
    rm -f "$T/calls"
    "$root/dev/start.sh" "$@" > "$T/out" 2>&1 || rc=$?
    echo "$rc $([ -e "$T/calls" ] && echo yes || echo no)"
}
for root in "$T/tree" "$main/.kiss/scratch/clone"; do
    for args in "" "--demo" "--no-restart"; do
        is "$root: start.sh $args" "2 no" "$(start "$root" $args)"
        grep -q -- "--db <name>" "$T/out" || is "$root: start.sh $args says what to give" yes no
    done
    is "$root: with --db" "1 yes" "$(start "$root" --db x_test)"
    is "$root: with --demo --db" "1 yes" "$(start "$root" --demo --db x_test)"
    is "$root: with START_NO_DB" "1 yes" "$(START_NO_DB=1 start "$root" --no-restart)"
done
for args in "" "--demo" "--no-restart" "--db x_test"; do
    is "the main checkout: start.sh $args" "1 yes" "$(start "$main" $args)"
done

# dev/test.sh and dev/test-one.sh have their own database. A start.sh that records the setting and fails stands for the real one.
printf '#!/bin/sh\necho "$* START_NO_DB=$START_NO_DB" > "%s/started"\nexit 1\n' "$T" > "$main/dev/start.sh"
for command in "test.sh tecbase --quick" "test-one.sh x_test /tecbase:TestX"; do
    rm -f "$T/started"
    "$main/dev/"$command > /dev/null 2>&1 || true
    is "dev/$command starts without a dev database" "--no-restart START_NO_DB=1" "$(cat "$T/started" 2>/dev/null || true)"
done

[ "$fail" = 0 ] && echo "start check: ok"
exit "$fail"
