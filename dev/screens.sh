#!/usr/bin/env bash
# The side-by-side page of an app's screens: the prototype and Odoo, at 1440x900 and 390x844, in Light and Dark (run 6, D4).
# Usage: dev/screens.sh <app>   (crm; the rows are in dev/screens/<app>.tsv)
#        dev/screens.sh till    (the 16 till screens of dev/till_screens.py, on a copy of tecbase_demo: a visit to the till
#                                opens a session and sells; the copy tecbase_till is made again by each run and dropped at its end)
# Needs: dev/start.sh --demo (Odoo at 127.0.0.1:8069 with tecbase_demo), Google Chrome, uv.
# Writes .screens/<app>/index.html (git-ignored). Exit 1 when a row's prototype page or Odoo menu does not load.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
[ $# -eq 1 ] && { [ "$1" = till ] || [ -f "$ROOT/dev/screens/$1.tsv" ]; } || { echo "usage: dev/screens.sh <app>, one of: $(cd "$ROOT/dev/screens" && ls | sed 's/\.tsv$//' | paste -sd' ' -) till" >&2; exit 2; }
# The prototype is a git-ignored clone in the main checkout; a worktree shares it.
PROTO="$(cd "$(git -C "$ROOT" rev-parse --git-common-dir)/.." && pwd)/ui-reference/tecbase-crm-ui"
[ -d "$PROTO" ] || { echo "no prototype at $PROTO" >&2; exit 1; }
curl -fsS http://127.0.0.1:8069/web/health >/dev/null || { echo "Odoo does not answer at 127.0.0.1:8069: run dev/start.sh --demo" >&2; exit 1; }
# A reused database can serve old CSS: delete the cached bundles, Odoo builds them again (as dev/test-one.sh does).
container exec tecbase-dev-db psql -U odoo -d tecbase_demo -c "delete from ir_attachment where url like '/web/assets/%'"
if [ "$1" = till ]; then
    counts() { container exec tecbase-dev-db psql -U odoo -d tecbase_demo -tAc "select (select count(*) from pos_order), (select count(*) from pos_session)"; }
    drop() { container exec tecbase-dev-odoo odoo db drop tecbase_till </dev/null >/dev/null 2>&1 || true; }
    BEFORE="$(counts)"
    trap drop EXIT
    trap 'exit 130' INT TERM
    container exec tecbase-dev-odoo odoo db duplicate --force tecbase_demo tecbase_till </dev/null
    # It updates the copy and restarts Odoo, which keeps dead connections to the copy of an earlier run.
    "$ROOT/dev/start.sh" --db tecbase_till </dev/null
    rc=0
    uv run --no-project --with playwright python3 "$ROOT/dev/till_screens.py" "$PROTO" "$ROOT/.screens/till" tecbase_till || rc=$?
    AFTER="$(counts)"
    echo "tecbase_demo, orders|sessions: $BEFORE before, $AFTER after"
    [ "$AFTER" = "$BEFORE" ] || { echo "tecbase_demo changed" >&2; rc=1; }
    exit "$rc"
fi
exec uv run --no-project --with playwright python3 "$ROOT/dev/screens.py" "$1" "$ROOT/dev/screens/$1.tsv" "$PROTO" "$ROOT/.screens/$1"
