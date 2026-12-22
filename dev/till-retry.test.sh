#!/usr/bin/env bash
# The check of retry_flaky in dev/odoo-till-tests.sh (D17): pass at try 1, pass at try 3, 5 failures = fail, a name outside FLAKY = no retry.
# No container: "alone" is faked. About a second: bash dev/till-retry.test.sh
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
fail=0
is() { [ "$2" = "$3" ] || { echo "FAIL $1: expected [$2], got [$3]" >&2; fail=1; }; }
FLAKY="$(sed -n '/^FLAKY="/,/^TestFrontend.test_01[^"]*"$/p' "$ROOT/dev/odoo-till-tests.sh" | sed 's/^FLAKY="//; s/"$//')"
eval "$(sed -n '/^retry_flaky() {/,/^}/p' "$ROOT/dev/odoo-till-tests.sh")"
LOG=/dev/null; F="$(mktemp)"; trap 'rm -f "$F"' EXIT
T=TestFrontend.test_01_pos_restaurant
alone() { cat > /dev/null; TAG="$1"; N=$((N + 1)); [ "$N" -ge "$PASS_AT" ]; } # passes from try PASS_AT on; reads stdin, as container exec does
try() { # <name> <PASS_AT>: sets out, N, NEW
    N=0; PASS_AT=$2; NEW="$1"; FOUND="$1"; retry_flaky > "$F" 2>&1; out="$(cat "$F")"
}
try $T 1; is "pass at try 1" "RERUN $T: passed alone, try 1 of 5|1|" "$out|$N|$NEW"
is "it runs with the kitchen stations off (v1.0.1 D10)" "tecbase_stations_off/tecbase:TestRestaurantStationsOff.test_01_pos_restaurant" "$TAG"
try $T 3; is "pass at try 3" "RERUN $T: passed alone, try 3 of 5|3|" "$out|$N|$NEW"
try $T 99; is "5 failures" "5|$T" "$N|$NEW"
try TestUi.test_other 1; is "a name outside FLAKY: no retry" "0|TestUi.test_other" "$N|$NEW"
try TestFrontend.test_sync_lines_qty_update_ticket_screen 99; is "the other name keeps 1 try" 1 "$N"
S=TestFrontend.test_sync_lines_qty_update_ticket_screen
try "$S"$'\n'"$T" 99; is "both names: each gets its tries" "6|$S"$'\n'"$T" "$N|$NEW"
[ "$fail" = 0 ] && echo "till retry check: ok"
exit "$fail"
