#!/usr/bin/env bash
# Odoo's own till tests (shop, phone, restaurant) with the TecBase modules, compared with the failures known before run 7 (D4).
# Usage: dev/odoo-till-tests.sh               about 20 minutes, in a new database tecbase_till_test each time
#        dev/odoo-till-tests.sh --read <log>  compare the log of an earlier run again
# Exit 0: no failure that is not in the list below. Exit 1: a new failure (named), or a run that did not finish.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DB=tecbase_till_test
TAGS=/point_of_sale:TestUi,/point_of_sale:MobileTestUi,/pos_restaurant:TestFrontend
TESTS=174 # fewer tests than this is a broken run, not a pass
# Known on main 68f28cb. The product, payment and feedback (receipt) screen tours fail on plain Odoo too, at a simulated
# lost connection; test_01 needs Odoo's apps menu, which TecBase replaced (run 2).
KNOWN="MobileTestUi.test_feedback_screen_tour
MobileTestUi.test_payment_screen_tour
MobileTestUi.test_product_screen_tour
TestUi.test_01_point_of_sale_tour
TestUi.test_feedback_screen_tour
TestUi.test_payment_screen_tour
TestUi.test_product_screen_tour"
# Fail at times in the full run (main too), pass alone 10 of 10 (run 7 L7): a failure in the run is tried once alone.
# A real fault here fails alone too. Each line: the test name, then its tag.
FLAKY="TestFrontend.test_sync_lines_qty_update_ticket_screen /pos_restaurant:TestFrontend.test_sync_lines_qty_update_ticket_screen"
alone() { "$ROOT/dev/test.sh" tecbase,tecbase_theme --db "$DB" --tags "$1" > "$LOG.alone" 2>&1; }
case "$#${1-}" in
    0) LOG="$ROOT/.screens/odoo-till-tests.log" ;; # git-ignored
    2--read) LOG="$2"; [ -f "$LOG" ] || { echo "no log $LOG" >&2; exit 2; } ;;
    *) sed -n 's/^# \(Usage:.*\)/\1/p; s/^#  \( *dev.*\)/\1/p' "$0" >&2; exit 2 ;;
esac

if [ $# = 0 ]; then
    mkdir -p "$(dirname "$LOG")"
    # An interrupted run leaves its Odoo process in the container; dev/test.sh then makes the database again.
    container exec tecbase-dev-odoo pkill -f -- "-d $DB " >/dev/null 2>&1 || true
    echo "==> Odoo's till tests in $DB; log: $LOG"
    # Its exit code is 1 with the known failures, too: the log decides.
    "$ROOT/dev/test.sh" tecbase,tecbase_theme --db "$DB" --tags "$TAGS" > "$LOG" 2>&1 || true
fi

# The last line of a complete run: "8 failed, 0 error(s) of 174 tests when loading database".
RESULT="$(grep -oE "[0-9]+ failed, [0-9]+ error\(s\) of [0-9]+ tests" "$LOG" | tail -1 || true)"
[ -n "$RESULT" ] || { echo "the run did not finish: no result line in $LOG" >&2; tail -5 "$LOG" >&2; exit 1; }
echo "$RESULT"
read -r failed _ errors _ _ total _ <<< "$RESULT"
[ "$total" -ge "$TESTS" ] || { echo "only $total tests ran, not $TESTS" >&2; exit 1; }
FOUND="$(grep -E " ERROR .* (FAIL|ERROR): " "$LOG" | sed -E 's/.* (FAIL|ERROR): (Subtest )?//; s/ \[.*//' | sort -u || true)"
[ -n "$FOUND" ] || [ "$((failed + errors))" = 0 ] || { echo "$RESULT, but the log names none" >&2; exit 1; }
NEW="$(comm -13 <(sort <<< "$KNOWN") <(printf '%s\n' "$FOUND" | sed '/^$/d'))"
while read -r name tag; do
    grep -qxF "$name" <<< "$NEW" || continue
    if alone "$tag"; then
        echo "note: $name failed in the run, passed alone"
        NEW="$(grep -vxF "$name" <<< "$NEW" || true)"
    else
        echo "$name failed alone too: see $LOG.alone" >&2
    fi
done <<< "$FLAKY"
FIXED="$(comm -23 <(sort <<< "$KNOWN") <(printf '%s\n' "$FOUND"))"
[ -z "$FIXED" ] || printf 'known failures that pass now:\n%s\n' "$FIXED"
if [ -n "$NEW" ]; then
    printf 'NEW FAILURES:\n%s\n' "$NEW" >&2
    exit 1
fi
echo "OK: no new failure ($(comm -12 <(sort <<< "$KNOWN") <(printf '%s\n' "$FOUND") | grep -c . || true) known)"
