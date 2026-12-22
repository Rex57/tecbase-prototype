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
        m="${c%%:*}"; [ "$m" != "$c" ] || m=tecbase # a bare name is a class of tecbase
        grep -qE "^class ${c##*:}\(" "$ROOT"/addons/$m/tests/*.py || is "class $c exists" yes no
        case " $named " in *" $c "*) is "class $c in one part" once twice ;; esac
        named="$named $c"
    done
done
is "rest names no class" "" "$(part_classes rest)"

# 2. The tags: a part with a list runs only its classes; rest is the whole pass 1 minus every listed class, by exclusion.
base="/tecbase,/tecbase_form_dialog,/tecbase_kitchen,/tecbase_theme"
for p in $(part_names); do
    [ "$p" != rest ] || continue
    want="$(for c in $(part_classes "$p"); do part_tag "$c"; done | paste -sd, -)"
    is "tags of part $p" "$want" "$(part_tags "$p" "$base")"
done
want="$base$(for c in $named; do printf ',-%s' "$(part_tag "$c")"; done)"
is "tags of rest" "$want" "$(part_tags rest "$base")"
# A bare class name is a class of tecbase; module:Class names another module's class (the pop-up tests of the normal run, run 8a D16).
is "a bare class is tecbase's" /tecbase:TestX "$(part_tag TestX)"
is "the pop-up class has its own module" /tecbase_form_dialog:TestPopup "$(part_tag tecbase_form_dialog:TestPopup)"
case " $(for p in $(part_names); do part_classes "$p"; done | tr '\n' ' ') " in *" tecbase_form_dialog:TestPopup "*) ;; *) is "TestPopup stands in a part" yes no ;; esac

# The second pass in five parts (run 8 T-1, N2; run 8b T-5; run 9 T-1): upa to upe hold every class that a first-pass part names, each class once; uprest holds every other test, by exclusion.
is "the parts of the first pass" "a b c d e f g rest" "$(part_names)"
is "the parts of the second pass" "upa upb upc upd upe uprest" "$(up_part_names)"
is "upa to upe hold each named class once" "$(for c in $named; do part_tag "$c"; done | sort)" "$(for p in upa upb upc upd upe; do up_part_tags "$p" "$base" | tr , '\n'; done | sort)"
for p in upa upb upc upd upe; do [ -n "$(up_part_tags "$p" "$base")" ] || is "$p has classes" yes no; done
is "tags of uprest" "$(part_tags rest "$base")" "$(up_part_tags uprest "$base")"

# 3. The matrices of the workflow list the same parts (the proof of a commit, then the run of the close: --all and the till tests).
matrix() { sed -n "s/^ *$1: \\[\\(.*\\)\\].*/\\1/p" "$ROOT/.github/workflows/test.yml" | head -1 | tr -d ' ' | tr ',' ' '; }
is "workflow matrix" "$(part_names) $(up_part_names)" "$(matrix part)"
# The normal run holds every module of addons/, named as the first PASS line of --full names them (run 8a D16).
is "workflow MODULES" "$(cd "$ROOT/addons" && ls -d */ | tr -d / | paste -sd, -)" "$(sed -n 's/^  MODULES: \([a-z_,]*\).*/\1/p' "$ROOT/.github/workflows/test.yml")"
is "workflow matrix of --all" "$(full_part_names)" "$(matrix fpart)"
is "the systems of the deploy job: those that tecbase setup takes" "$(grep -oE '"ubuntu [0-9.]+"' "$ROOT/deploy/tecbase.sh" | tr -d '"' | tr ' ' - | sort -u | paste -sd' ' -)" "$(matrix os)"
is "workflow matrix of the till tests" "$(till_part_names)" "$(matrix tpart)"

# 4. dev/test.sh refuses what it cannot do, before any container call. A fake `container` that records its calls and
# fails is first on PATH: a broken refusal (or a mutant of it) never reaches the real program or the shared containers.
FAKE="$(mktemp -d)"; trap 'rm -rf "$FAKE"' EXIT
printf '#!/bin/sh\necho "$*" >> "%s/calls"\nexit 1\n' "$FAKE" > "$FAKE/container"; chmod +x "$FAKE/container"
for args in "x --part zzz" "x --part" "x --part up" "--all --part a" "--all --part upa" "--all --part" "x --part 1a" "--image --part 1a" "--all --quick --part 1a" "x --quick --part a" "x --commit --part a"; do
    rc=0; PATH="$FAKE:$PATH" "$ROOT/dev/test.sh" $args >/dev/null 2>&1 || rc=$?
    is "dev/test.sh $args" 2 "$rc"
done
is "no container call" "" "$(cat "$FAKE/calls" 2>/dev/null || true)"
# 5. The parts of --all: each class exists in its module, none is in two parts of one pass, the tags add up.
named=""
for p in $(full_part_names); do
    for c in $(full_part_classes "$p"); do
        grep -qE "^class ${c#*:}\\(" "$ROOT"/addons/${c%%:*}/tests/*.py || is "class $c exists" yes no
        case " $named " in *" ${p:0:1}$c "*) is "class $c in one part of pass ${p:0:1}" once twice ;; esac
        named="$named ${p:0:1}$c"
    done
done
for p in $(full_part_names); do
    case "$p" in
        *rest) is "$p names no class" "" "$(full_part_classes "$p")"
            want="$base"
            for q in $(full_part_names); do
                [ "${q:0:1}" = "${p:0:1}" ] && [ "$q" != "$p" ] || continue
                for c in $(full_part_classes "$q"); do want="$want,-/${c%%:*}:${c#*:}"; done
            done ;;
        *) want="$(for c in $(full_part_classes "$p"); do printf '/%s:%s\n' "${c%%:*}" "${c#*:}"; done | paste -sd, -)" ;;
    esac
    is "tags of part $p" "$want" "$(full_part_tags "$p" "$base")"
done
is "the last part is a second-pass part" 2 "$(full_part_names | tr ' ' '\n' | tail -1 | cut -c1)"
for pass in 1 2; do
    case " $(full_part_names) " in *" ${pass}rest "*) ;; *) is "pass $pass has a rest part" yes no ;; esac
done

# 6. Odoo's till tests in parts: the minima add up to the run's TESTS; each part and the sum are judged on logs, never by a container.
till="$ROOT/dev/odoo-till-tests.sh"
sum=0; for p in $(till_part_names); do sum=$((sum + $(till_part_min "$p"))); done
is "till part minima add up to TESTS" "$(sed -n 's/^TESTS=\([0-9]*\).*/\1/p' "$till")" "$sum"
is "till tags of part a" /point_of_sale:TestUi "$(till_part_tags a W)"
is "till tags of part b" /point_of_sale:MobileTestUi "$(till_part_tags b W)"
is "till tags of rest" "W,-/point_of_sale:TestUi,-/point_of_sale:MobileTestUi" "$(till_part_tags rest W)"
T="$FAKE/till"; mkdir -p "$T"
mklog() { # <file> <failed> <tests> <failing test>...
    local f="$1" n="$2" tests="$3"; shift 3
    { echo "start"; for x; do echo "2026 ERROR db odoo.tests: FAIL: $x"; done; echo "$n failed, 0 error(s) of $tests tests when loading database"; } > "$f"
}
UI="TestUi.test_01_point_of_sale_tour TestUi.test_feedback_screen_tour TestUi.test_payment_screen_tour TestUi.test_product_screen_tour"
MOB="MobileTestUi.test_feedback_screen_tour MobileTestUi.test_payment_screen_tour MobileTestUi.test_product_screen_tour"
till_rc() { rc=0; PATH="$FAKE:$PATH" "$till" "$@" >"$T/out" 2>"$T/err" || rc=$?; }
mklog "$T/a.log" 4 67 $UI; mklog "$T/b.log" 3 66 $MOB; mklog "$T/r.log" 0 41
till_rc --part a --read "$T/a.log"; is "till part a" 0 "$rc"
till_rc --part b --read "$T/b.log"; is "till part b" 0 "$rc"
till_rc --part rest --read "$T/r.log"; is "till part rest" 0 "$rc"
till_rc --join "$T/a.log.summary" "$T/b.log.summary" "$T/r.log.summary"
is "till join of the three parts" 0 "$rc"
grep -q "OK: no new failure (7 known)" "$T/out" && grep -q "of 174 tests" "$T/out" || is "the join counts the sum and the known" yes no
mklog "$T/a66.log" 4 66 $UI
till_rc --part a --read "$T/a66.log"; is "a till part with too few tests" 1 "$rc"
mklog "$T/anew.log" 5 67 $UI TestUi.test_brand_new
till_rc --part a --read "$T/anew.log"; is "a new failure in a till part" 1 "$rc"
till_rc --join "$T/a.log.summary" "$T/b.log.summary"; is "a join with a part missing" 1 "$rc"
sed 's/ 41$/ 40/' "$T/r.log.summary" > "$T/r40.summary"
till_rc --join "$T/a.log.summary" "$T/b.log.summary" "$T/r40.summary"; is "a join with a part short of tests" 1 "$rc"
mklog "$T/b2.log" 2 66 MobileTestUi.test_feedback_screen_tour MobileTestUi.test_payment_screen_tour
till_rc --part b --read "$T/b2.log"; is "a part where a known failure passes: no word yet" 0 "$rc"
grep -q "pass now" "$T/out" && is "one part never reports a known failure that passes" silent reported
till_rc --join "$T/a.log.summary" "$T/b2.log.summary" "$T/r.log.summary"
is "the join after it" 0 "$rc"; grep -q "pass now" "$T/out" && grep -q "MobileTestUi.test_product_screen_tour" "$T/out" || is "the join reports the sum's known failure that passes" yes no
mklog "$T/all.log" 7 174 $UI $MOB
till_rc --read "$T/all.log"; is "the undivided run: ok" 0 "$rc"
grep -q "OK: no new failure (7 known)" "$T/out" || is "the undivided run: 7 known" yes no
mklog "$T/all9.log" 9 174 $UI $MOB TestUi.test_pos_session_statistics_display MobileTestUi.test_pos_session_statistics_display
till_rc --read "$T/all9.log"; is "the till card's lines that run 8a D6 replaced are known" 0 "$rc"
mklog "$T/all8.log" 8 174 $UI $MOB TestFrontend.test_user_on_residual_order
till_rc --read "$T/all8.log"; is "the number on a table with an unsent drink is known (v1.0.1 D9)" 0 "$rc"
mklog "$T/all173.log" 7 173 $UI $MOB
till_rc --read "$T/all173.log"; is "the undivided run: 173 tests" 1 "$rc"
# A part short of tests while the sum is enough, a part missing while the sum is enough, and a part twice.
sedr() { sed "s/^RESULT .*/RESULT $2/" "$1"; }
sedr "$T/a.log.summary" "4 0 100" > "$T/a100.summary"; sedr "$T/b.log.summary" "3 0 74" > "$T/b74.summary"
till_rc --join "$T/a100.summary" "$T/b74.summary"; is "a join without the part rest, though the sum is 174" 1 "$rc"
sedr "$T/r.log.summary" "0 0 40" > "$T/r40b.summary"; sedr "$T/a.log.summary" "4 0 68" > "$T/a68.summary"
till_rc --join "$T/a68.summary" "$T/b.log.summary" "$T/r40b.summary"; is "a part short of its minimum, though the sum is 174" 1 "$rc"
till_rc --join "$T/a.log.summary" "$T/a.log.summary" "$T/b.log.summary" "$T/r.log.summary"; is "a part twice" 1 "$rc"
# A flaky test that fails in the run and passes alone is no failure of the sum; one that fails alone too is. A fake dev/test.sh stands for the rerun.
FR="$T/root"; mkdir -p "$FR/dev"; cp "$till" "$ROOT/dev/tours.sh" "$FR/dev/"
printf '#!/bin/sh\nexit 0\n' > "$FR/dev/test.sh"; chmod +x "$FR/dev/test.sh"
FLK=TestFrontend.test_sync_lines_qty_update_ticket_screen
mklog "$T/rf.log" 1 41 $FLK
rc=0; PATH="$FAKE:$PATH" "$FR/dev/odoo-till-tests.sh" --part rest --read "$T/rf.log" >"$T/out" 2>&1 || rc=$?
is "a flaky test that passes alone: the part is ok" 0 "$rc"
grep -q "FOUND" "$T/rf.log.summary" && is "the flaky name is not in the summary" absent present
till_rc --join "$T/a.log.summary" "$T/b.log.summary" "$T/rf.log.summary"; is "the join after a flaky test passed alone" 0 "$rc"
printf '#!/bin/sh\nexit 1\n' > "$FR/dev/test.sh"
rc=0; PATH="$FAKE:$PATH" "$FR/dev/odoo-till-tests.sh" --part rest --read "$T/rf.log" >"$T/out" 2>&1 || rc=$?
is "a flaky test that fails alone too: the part fails" 1 "$rc"
is "no container call by the till checks" "" "$(cat "$FAKE/calls" 2>/dev/null || true)"

# 7. The run's page names each test that passed only alone (run 8a F39): the RERUN lines of the logs of all parts, wherever the artifact holds the log.
R="$FAKE/reruns"; mkdir -p "$R/part-a" "$R/part-b" "$R/full-till-a/.kiss"
echo "10:00:00 2026-12-16 01:59:58,1 65 INFO t odoo: no RERUN here" | tee "$R/part-a/test.log" > "$R/part-b/test.log"
is "no test ran again" "reruns: none" "$(rerun_lines "$R")"
echo "10:01:02 RERUN TestA.test_a: passed alone; the browser had stopped before its first step" >> "$R/part-b/test.log"
echo "10:03:04 RERUN TestB.test_b: passed alone; the browser had stopped before its first step" > "$R/full-till-a/.kiss/test.log"
is "two tests ran again" "- RERUN TestA.test_a: passed alone; the browser had stopped before its first step
- RERUN TestB.test_b: passed alone; the browser had stopped before its first step" "$(rerun_lines "$R" | sort)"
# The jobs proof and proof-full both write them into the summary.
is "the jobs that show the reruns" 2 "$(grep -cF '{ echo; rerun_lines parts; } >> summary.md' "$ROOT/.github/workflows/test.yml")"

# 8. The job proof, run on made-up logs (run 8 T-1): with every part a PASS line; with a part missing or failed, none.
P="$FAKE/proof"; mkdir -p "$P/dev"; cp "$ROOT/dev/tours.sh" "$P/dev/"
sed -n '/^  proof:/,/^  full-all:/p' "$ROOT/.github/workflows/test.yml" > "$P/job.yml"
is "proof waits for every part and the deploy job" 1 "$(grep -c '^    needs: \[test, deploy\]$' "$P/job.yml")"
sed -n '/^        run: |$/,/^      - uses:/p' "$P/job.yml" | sed -e '1d' -e '$d' -e 's/^          //' > "$P/step.sh"
proof() { # proof <what> <exit code>: runs the step in $P; the PASS line must be there only with exit code 0
    local rc=0 lines; rm -rf "$P/.kiss"; : > "$P/page.md"
    (cd "$P" && GIT_DIR="$(git -C "$ROOT" rev-parse --absolute-git-dir)" MODULES=m GITHUB_STEP_SUMMARY="$P/page.md" bash step.sh >/dev/null 2>&1) || rc=$?
    is "proof, $1: exit code" "$2" "$rc"
    lines="$(cat "$P/.kiss/proofs.log" 2>/dev/null | grep -c '^PASS m at ' || true)"
    is "proof, $1: PASS lines" "$((1 - $2))" "$lines"
}
parts_ok() { local p; rm -rf "$P/parts"; for p in $(part_names) $(up_part_names); do mkdir -p "$P/parts/part-$p"; echo "10:00:00 PART $p OK: 7 tests" > "$P/parts/part-$p/test.log"; done; }
parts_ok; proof "every part passed" 0
for p in $(part_names) $(up_part_names); do is "the page lists part $p" 1 "$(grep -cx "| $p | 7 |" "$P/page.md")"; done
is "the page holds the sum" 1 "$(grep -cx '| sum | 98 |' "$P/page.md")"
for p in d e f g upa upb upc upd upe uprest; do
    parts_ok; rm -r "$P/parts/part-$p"; proof "part $p is missing" 1
    parts_ok; echo "10:00:00 FAILED at step: test" > "$P/parts/part-$p/test.log"; proof "part $p failed" 1
done

[ "$fail" = 0 ] && echo "parts check: ok"
exit "$fail"
