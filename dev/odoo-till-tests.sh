#!/usr/bin/env bash
# Odoo's own till tests (shop, phone, restaurant) with the TecBase modules, compared with the failures known before run 7 (D4).
# Usage: dev/odoo-till-tests.sh               about 20 minutes, in a new database tecbase_till_test each time
#        dev/odoo-till-tests.sh --read <log>  compare the log of an earlier run again
#        dev/odoo-till-tests.sh --part <part> [--read <log>]  one part (a, b, rest; dev/tours.sh till_part_*) of the run, on the GitHub
#          runner (run 7 D21): its own new failures and its flaky tests are judged here, it must run its minimum of tests, and it
#          writes <log>.summary. The parts of one run are judged together by:
#        dev/odoo-till-tests.sh --join <summary>...  every part's summary: all parts there, the tests add up to TESTS, and the failures
#          of all parts are compared with the known list (known failures that pass now are reported from the sum, never from one part)
# Exit 0: no failure that is not in the list below. Exit 1: a new failure (named), or a run that did not finish.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/dev/tours.sh"
DB=tecbase_till_test
TAGS=/point_of_sale:TestUi,/point_of_sale:MobileTestUi,/pos_restaurant:TestFrontend
TESTS=174 # fewer tests than this is a broken run, not a pass
# Known on main 68f28cb. The product, payment and feedback (receipt) screen tours fail on plain Odoo too, at a simulated
# lost connection; test_01 needs Odoo's apps menu, which TecBase replaced (run 2). test_pos_session_statistics_display looks for
# Odoo's lines "Opening" and "Sold" on the till card: the owner's D6 of run 8a replaces them with the prototype's card.
# test_user_on_residual_order expects no number on a table with an unsent drink on a till with no printer: with the kitchen stations
# that drink waits for Order, so the number 1 is right (v1.0.1 D9). tecbase's TestResidualOrder runs it with the stations off.
KNOWN="MobileTestUi.test_feedback_screen_tour
MobileTestUi.test_payment_screen_tour
MobileTestUi.test_pos_session_statistics_display
MobileTestUi.test_product_screen_tour
TestFrontend.test_user_on_residual_order
TestUi.test_01_point_of_sale_tour
TestUi.test_feedback_screen_tour
TestUi.test_payment_screen_tour
TestUi.test_pos_session_statistics_display
TestUi.test_product_screen_tour"
# Fail at times in the full run (main too), pass alone 10 of 10 (run 7 L7): a failure in the run is tried alone, up to its tries.
# A real fault here fails alone every time. Each line: the test name, its tag, its tries. One pass counts; all tries failed = a new failure.
# test_01_pos_restaurant (D17) failed 27 of 75 and 33 of 75 tries on GitHub, with and without run 8a: Odoo removes a cancelled
# order in the browser only after the server's answer, and the table can open before. No other test gets a retry.
# It also expects the dishes to wait for Order again after a failed print; with the kitchen stations they count as sent (v1.0.1 D10).
# So its tries run it with the stations off: tecbase's TestRestaurantStationsOff, which has its own tag and is not in the normal run.
FLAKY="TestFrontend.test_sync_lines_qty_update_ticket_screen /pos_restaurant:TestFrontend.test_sync_lines_qty_update_ticket_screen 1
TestFrontend.test_01_pos_restaurant tecbase_stations_off/tecbase:TestRestaurantStationsOff.test_01_pos_restaurant 5"
PART=""
JOIN=""
case "${1-}" in
    --part) [ $# -ge 2 ] || { echo "usage: dev/odoo-till-tests.sh --part <part> [--read <log>]" >&2; exit 2; }
        PART="$2"; shift 2
        case " $(till_part_names) " in *" $PART "*) ;; *) echo "no part $PART" >&2; exit 2 ;; esac
        TAGS="$(till_part_tags "$PART" "$TAGS")" ;;
    --join) JOIN=1; shift ;;
esac
alone() { "$ROOT/dev/test.sh" tecbase,tecbase_theme --db "$DB" --tags "$1" > "$LOG.alone" 2>&1; }
if [ -n "$JOIN" ]; then
    [ $# -ge 1 ] || { echo "usage: dev/odoo-till-tests.sh --join <summary>..." >&2; exit 2; }
    failed=0; errors=0; total=0; FOUND=""
    for p in $(till_part_names); do
        n=0
        for f; do
            [ "$(sed -n 's/^PART //p' "$f")" = "$p" ] || continue
            n=$((n + 1))
            read -r _ pf pe pt < <(grep '^RESULT ' "$f")
            [ "$pt" -ge "$(till_part_min "$p")" ] || { echo "part $p: only $pt tests, not $(till_part_min "$p")" >&2; exit 1; }
            failed=$((failed + pf)); errors=$((errors + pe)); total=$((total + pt))
            FOUND="$FOUND$(sed -n 's/^FOUND //p' "$f")"$'\n'
        done
        [ "$n" = 1 ] || { echo "part $p: $n summaries, not 1" >&2; exit 1; }
    done
    [ "$total" -ge "$TESTS" ] || { echo "only $total tests ran, not $TESTS" >&2; exit 1; }
    echo "$failed failed, $errors error(s) of $total tests"
    FOUND="$(printf '%s\n' "$FOUND" | sed '/^$/d' | sort -u)"
    NEW="$(comm -13 <(sort <<< "$KNOWN") <(printf '%s\n' "$FOUND" | sed '/^$/d'))"
    FIXED="$(comm -23 <(sort <<< "$KNOWN") <(printf '%s\n' "$FOUND"))"
    [ -z "$FIXED" ] || printf 'known failures that pass now:\n%s\n' "$FIXED"
    if [ -n "$NEW" ]; then printf 'NEW FAILURES:\n%s\n' "$NEW" >&2; exit 1; fi
    echo "OK: no new failure ($(comm -12 <(sort <<< "$KNOWN") <(printf '%s\n' "$FOUND") | grep -c . || true) known)"
    exit 0
fi
case "$#${1-}" in
    0) LOG="$ROOT/.screens/odoo-till-tests${PART:+-$PART}.log" ;; # git-ignored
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
MIN="$TESTS"; [ -z "$PART" ] || MIN="$(till_part_min "$PART")"
[ "$total" -ge "$MIN" ] || { echo "only $total tests ran, not $MIN${PART:+ (part $PART)}" >&2; exit 1; }
FOUND="$(grep -E " ERROR .* (FAIL|ERROR): " "$LOG" | sed -E 's/.* (FAIL|ERROR): (Subtest )?//; s/ \[.*//' | sort -u || true)"
[ -n "$FOUND" ] || [ "$((failed + errors))" = 0 ] || { echo "$RESULT, but the log names none" >&2; exit 1; }
NEW="$(comm -13 <(sort <<< "$KNOWN") <(printf '%s\n' "$FOUND" | sed '/^$/d'))"
retry_flaky() { # sets NEW and FOUND; the line "RERUN" goes to the summary of the GitHub run (rerun_lines in dev/tours.sh)
    local name tag tries i
    while read -r name tag tries; do
        grep -qxF "$name" <<< "$NEW" || continue
        for ((i = 1; i <= tries; i++)); do
            if alone "$tag" < /dev/null; then # its container exec would read the next names
                echo "RERUN $name: passed alone, try $i of $tries"
                NEW="$(grep -vxF "$name" <<< "$NEW" || true)"
                FOUND="$(grep -vxF "$name" <<< "$FOUND" || true)" # a flaky name is in no list: the sum of the parts must not see it
                continue 2
            fi
        done
        echo "$name failed alone $tries time(s): see $LOG.alone" >&2
    done <<< "$FLAKY"
}
retry_flaky
FIXED="$(comm -23 <(sort <<< "$KNOWN") <(printf '%s\n' "$FOUND"))"
[ -z "$PART" ] || FIXED="" # one part sees only its share: --join reports what passes now
[ -z "$FIXED" ] || printf 'known failures that pass now:\n%s\n' "$FIXED"
if [ -n "$NEW" ]; then
    printf 'NEW FAILURES:\n%s\n' "$NEW" >&2
    exit 1
fi
if [ -n "$PART" ]; then # the summary of this part, for --join (a flaky test that passed alone is not in it)
    { echo "PART $PART"; echo "RESULT $failed $errors $total"; printf '%s\n' "$FOUND" | sed '/^$/d; s/^/FOUND /'; } > "$LOG.summary"
    echo "PART $PART OK: $total tests"
    exit 0
fi
echo "OK: no new failure ($(comm -12 <(sort <<< "$KNOWN") <(printf '%s\n' "$FOUND") | grep -c . || true) known)"
