#!/usr/bin/env bash
# The check of the rerun in dev/test.sh run_tests (run 8a D16): a browser test that stopped before its first step runs once more alone.
# No container: a fake "container" first on PATH serves short sample logs. About a second: bash dev/rerun.test.sh
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FAKE="$(mktemp -d)"; trap 'rm -rf "$FAKE"' EXIT
export FAKE
fail=0
is() { # is <what> <expected> <got>
    [ "$2" = "$3" ] || { echo "FAIL $1: expected [$2], got [$3]" >&2; fail=1; }
}
cat > "$FAKE/container" <<'EOF'
#!/bin/sh
echo "$*" >> "$FAKE/calls"
case "$*" in *python3*) echo 8079; exit 0 ;; esac
while [ $# -gt 0 ]; do [ "$1" != --test-tags ] || tags="$2"; shift; done
f="$FAKE/$(echo "$tags" | tr '/:,' '___').log"
cat "$f"
! grep -q ' ERROR ' "$f"
EOF
chmod +x "$FAKE/container"
# The functions under test, as they stand in dev/test.sh (the script runs on source, so they are cut out).
export FUNCS="$(sed -n '/^free_port() {/,/^}/p; /^stopped_before_first_step() {/,/^}/p; /^rerun_alone() {/,/^}/p; /^run_tests() {/,/^}/p' "$ROOT/dev/test.sh")"

rec() { echo "2026-12-15 22:59:04,511 65 $1 tecbase_test $2"; }
sum() { rec "$1" "odoo.tests.result: $2 failed, $3 error(s) of $4 tests when loading database 'tecbase_test'"; } # <level> <failed> <errors> <tests>
head_of() { rec ERROR "odoo.addons.$1.tests.test_x: ERROR: $2"; } # <module> <Class.test>
# The failure of GitHub run 49667794492: Chrome read nothing while the page loaded, the tour was never ready.
timeout_of() { head_of "$1" "$2"; cat <<'EOF'
Traceback (most recent call last):
  File "/usr/lib/python3/dist-packages/odoo/tests/common.py", line 2034, in _websocket_request
    return f.result(timeout=timeout)
TimeoutError

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/mnt/extra-addons/tecbase/tests/test_x.py", line 30, in test_a
    self.start_tour("/odoo/expenses", "tecbase_expense_flow", login="admin")
  File "/usr/lib/python3/dist-packages/odoo/tests/common.py", line 2242, in _wait_ready
    result = self._websocket_request('Runtime.evaluate', params={
TimeoutError: Runtime.evaluate({'expression': "try { odoo.isTourReady('tecbase_expense_flow') } catch {}", 'awaitPromise': True})

EOF
}
falsy_of() { head_of "$1" "$2"; cat <<'EOF'
Traceback (most recent call last):
  File "/usr/lib/python3/dist-packages/odoo/tests/common.py", line 2994, in browser_js
    self.assertTrue(browser._wait_ready(ready), 'The ready "%s" code was always falsy' % ready)
AssertionError: False is not true : The ready "odoo.isTourReady('x')" code was always falsy

EOF
}
assert_of() { head_of "$1" "$2"; cat <<'EOF'
Traceback (most recent call last):
  File "/mnt/extra-addons/tecbase/tests/test_x.py", line 9, in test_c
    self.assertEqual(total, 12)
AssertionError: 10 != 12

EOF
}
quote_of() { head_of "$1" "$2"; cat <<'EOF'
Traceback (most recent call last):
  File "/mnt/extra-addons/tecbase/tests/test_x.py", line 9, in test_c
    self.assertEqual(text, "x")  # _wait_ready TimeoutError: Runtime.evaluate( The ready "x" code was always falsy
AssertionError: 'TimeoutError: Runtime.evaluate(' != 'The ready "x" code was always falsy'

EOF
}
put() { cat > "$FAKE/$(echo "$1" | tr '/:,' '___').log"; } # <tags>: the log that the fake container prints for those tags
alone_ok() { { rec INFO "odoo.addons.$2.tests.test_x: Starting $1 ..."; sum INFO 0 0 1; } | put "/$2:$1"; } # <Class.test> <module>
alone_fails() { { timeout_of "$2" "$1"; sum ERROR 0 1 1; } | put "/$2:$1"; }
run() { # the log of the first pass is on stdin; sets rc, ran (the number of odoo calls) and leaves the output in $FAKE/out
    rm -f "$FAKE/calls"; put /tecbase
    rc=0; PATH="$FAKE:$PATH" bash -c 'set -Eeuo pipefail; CT=x; DB=t_test; TAGS=/tecbase; LOG="$FAKE/log"; RAN=0; eval "$FUNCS"; run_tests; echo "RAN=$RAN"' > "$FAKE/out" 2>&1 || rc=$?
    ran="$(grep -c -- --test-tags "$FAKE/calls" || true)"
}
LINE="the browser had stopped before its first step"

# 1. One such failure that passes alone: the pass counts, the line says it, the test runs once more, the 173 tests count once.
alone_ok TestA.test_a tecbase
run < <({ timeout_of tecbase TestA.test_a; sum ERROR 0 1 173; })
is "a stopped test that passes alone: ok" 0 "$rc"
grep -qxF "RERUN TestA.test_a: passed alone; $LINE" "$FAKE/out" || is "the RERUN line" yes no
is "the tests are counted once" "RAN=173" "$(grep '^RAN=' "$FAKE/out")"
is "one rerun, with its own tag" "2 /tecbase:TestA.test_a" "$ran $(grep -- --test-tags "$FAKE/calls" | sed -n '2s/.*--test-tags \([^ ]*\).*/\1/p')"

# 2. It fails alone too (a fault of our own start code): the run fails.
alone_fails TestA.test_a tecbase
run < <({ timeout_of tecbase TestA.test_a; sum ERROR 0 1 173; })
is "a stopped test that fails alone: fails" 1 "$rc"
grep -q "RERUN TestA.test_a: failed alone" "$FAKE/out" || is "the failure alone is said" yes no
! grep -q "passed alone" "$FAKE/out" || is "no word of a pass" silent said

# 3. Beside a real assertion failure: no rerun, the run fails as before.
alone_ok TestA.test_a tecbase
run < <({ timeout_of tecbase TestA.test_a; assert_of tecbase TestB.test_b; sum ERROR 0 2 173; })
is "a stopped test beside a real failure: fails" 1 "$rc"; is "and no rerun" 1 "$ran"

# 4. Three such failures: no rerun, fails. Two of them (the two kinds, a second module) that pass alone: ok.
alone_ok TestB.test_b tecbase; alone_ok TestC.test_c tecbase_form_dialog
run < <({ timeout_of tecbase TestA.test_a; falsy_of tecbase TestB.test_b; timeout_of tecbase_form_dialog TestC.test_c; sum ERROR 0 3 173; })
is "three stopped tests: fails" 1 "$rc"; is "and no rerun" 1 "$ran"
run < <({ falsy_of tecbase TestB.test_b; timeout_of tecbase_form_dialog TestC.test_c; sum ERROR 0 2 173; })
is "two stopped tests that pass alone: ok" 0 "$rc"; is "each ran once more" 3 "$ran"
is "both are said" 2 "$(grep -c "^RERUN .*: passed alone; $LINE" "$FAKE/out")"
is "the pass counts once" "RAN=173" "$(grep '^RAN=' "$FAKE/out")"

# 5. No failure: no rerun.
run < <(sum INFO 0 0 173)
is "no failure: ok" 0 "$rc"; is "and no rerun" 1 "$ran"
! grep -q RERUN "$FAKE/out" || is "no RERUN line" silent said

# 6. A real failure whose text only quotes the words: no rerun, fails.
run < <({ quote_of tecbase TestA.test_a; sum ERROR 0 1 173; })
is "a real failure that quotes the words: fails" 1 "$rc"; is "and no rerun" 1 "$ran"

# 6b. Each of the two marks alone is not enough: the TimeoutError of another call, and the frame with another end.
{ head_of tecbase TestA.test_a; printf '%s\n' 'Traceback (most recent call last):' '  File "/usr/lib/python3/dist-packages/odoo/tests/common.py", line 2200, in _wait_code_ok' "TimeoutError: Runtime.evaluate({'expression': 'x'})" ''; sum ERROR 0 1 173; } > "$FAKE/in6"
run < "$FAKE/in6"; is "the TimeoutError of another call: fails" 1 "$rc"; is "and no rerun" 1 "$ran"
{ head_of tecbase TestA.test_a; printf '%s\n' 'Traceback (most recent call last):' '  File "/usr/lib/python3/dist-packages/odoo/tests/common.py", line 2242, in _wait_ready' "AssertionError: 'TimeoutError: Runtime.evaluate(' != 'x'" ''; sum ERROR 0 1 173; } > "$FAKE/in6"
run < "$FAKE/in6"; is "the frame with a quoted TimeoutError: fails" 1 "$rc"; is "and no rerun" 1 "$ran"

# 7. A failure that is no test (the counts are not the failed tests of the log): no rerun, fails.
run < <({ timeout_of tecbase TestA.test_a; sum ERROR 0 2 173; })
is "an error outside a test: fails" 1 "$rc"; is "and no rerun" 1 "$ran"

[ "$fail" = 0 ] && echo "rerun check: ok"
exit "$fail"
