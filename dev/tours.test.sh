#!/usr/bin/env bash
# The check of dev/tours.sh and of dev/proof-check.sh's second rule (run 7 D15). No container; about a second: bash dev/tours.test.sh
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/dev/tours.sh"
fail=0
is() { # is <what> <expected> <got>
    [ "$2" = "$3" ] || { echo "FAIL $1: expected [$2], got [$3]" >&2; fail=1; }
}

# 1. The areas of a commit's files.
is "a Sales-only file" sales "$(tour_areas addons/tecbase/tests/test_sales_flow.py)"
is "a till style file" till "$(tour_areas addons/tecbase_theme/static/src/scss/till_order.scss)"
is "records.scss" all "$(tour_areas addons/tecbase_theme/static/src/scss/records.scss)"
is "an unknown file" all "$(tour_areas addons/tecbase/models/unknown.py)"
is "a dev/ file" all "$(tour_areas dev/test.sh)"
is "two areas at once" "sales till" "$(tour_areas addons/tecbase/tests/test_till.py addons/tecbase/static/tests/tours/sales_flow_tour.js)"
is "one shared file among area files" all "$(tour_areas addons/tecbase/tests/test_till.py addons/tecbase/static/tests/tours/screens_tour.js)"
is "docs only" none "$(tour_areas docs/design/x.md)"

# 2. The exclusions: a Sales commit skips the others' tours, never its own and never the cross-app tour.
skip="$(tour_skip_tags sales)"
case "$skip" in *-/tecbase:TestSalesScreens*) is "Sales tours kept" kept skipped ;; esac
case "$skip" in *-/tecbase:TestTillSwitch*) ;; *) is "till tours skipped" skipped kept ;; esac
case "$skip" in *CrossApp*) is "cross-app tour kept" kept skipped ;; esac
is "every tour runs" "" "$(tour_skip_tags all)"
light="$(tour_light_tags)"
case "$light" in *-/tecbase:TestCrmScreens390,*|*-/tecbase:TestCrmScreens390) ;; *) is "390 skipped" skipped kept ;; esac
case "$light" in *-/tecbase:TestCrossAppScreens1440.test_dark*) ;; *) is "Dark skipped at 1440" skipped kept ;; esac
case "$light" in *-/tecbase:TestCrmLists,*) ;; *) is "the measurement of the lists skipped: the screen tours check them at 1440" skipped kept ;; esac
case "$light" in *TestTillSwitch*|*TestOverviewStar*) is "one-mode tours kept" kept skipped ;; esac

# 3. Every class the lists name is still in the test files (a rename must not make a tour run less).
for a in $TOUR_AREAS cross; do
    for c in $(tour_classes "$a"); do
        grep -q "^class $c(" "$ROOT"/addons/tecbase/tests/test_screens.py "$ROOT"/addons/tecbase/tests/test_till.py "$ROOT"/addons/tecbase/tests/test_profile.py || is "class $c exists" yes no
    done
done

# 4. proof-check.sh: the last commit that changes dev/ or addons/ needs a PASS line of a run with every tour.
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
git init -q "$tmp"; mkdir -p "$tmp/dev" "$tmp/.kiss"; cp "$ROOT/dev/proof-check.sh" "$tmp/dev/"
git -C "$tmp" -c user.name=t -c user.email=t@t commit -q --allow-empty -m base
echo a > "$tmp/dev/a"; git -C "$tmp" add dev; git -C "$tmp" -c user.name=t -c user.email=t@t commit -q -m one
sha="$(git -C "$tmp" rev-parse HEAD)"
check() { (cd "$tmp" && bash dev/proof-check.sh HEAD~1..HEAD); }
is "no PASS line: one line" 1 "$(check | wc -l | tr -d ' ')"
echo "PASS tecbase,tecbase_form_dialog,tecbase_theme (tours: sales) at $sha" > "$tmp/.kiss/proofs.log"
case "$(check)" in *"every tour"*) ;; *) is "a partial run is named" yes no ;; esac
echo "PASS tecbase,tecbase_form_dialog,tecbase_theme at $sha" >> "$tmp/.kiss/proofs.log"
is "a run with every tour: nothing" "" "$(check)"

# 5. An image run (dev/test.sh --image: the shipped image has no Chromium, so no tour runs) is no proof of a commit and no run of every tour.
echo "PASS tecbase (image) at $sha" > "$tmp/.kiss/proofs.log"
case "$(check)" in *"(no PASS line)"*) ;; *) is "an image line alone is no proof" reported silent ;; esac
echo "PASS tecbase,tecbase_form_dialog,tecbase_theme (tours: sales) at $sha" >> "$tmp/.kiss/proofs.log"
case "$(check)" in *"every tour"*) ;; *) is "an image line and a partial run: not every tour" reported silent ;; esac
echo "PASS tecbase,tecbase_form_dialog,tecbase_theme at $sha" >> "$tmp/.kiss/proofs.log"
is "an image line beside a run with every tour: nothing" "" "$(check)"
# dev/test.sh marks the line of --image; github-test.sh and the job proof-full take that line as it is.
sed -n '/^record_pass() {/,/^}/p' "$ROOT/dev/test.sh" | grep -q '(image)' || is "record_pass marks the image line" yes no

[ "$fail" = 0 ] && echo "tours check: ok"
exit "$fail"
