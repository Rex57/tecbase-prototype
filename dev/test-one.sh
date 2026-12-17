#!/usr/bin/env bash
# Run some tests on a database that has the module: the work loop and the mutants only, never a ticket's proof.
# Usage: dev/test-one.sh <db> <test tags>   e.g. dev/test-one.sh tecbase_test /tecbase:TestX.test_y
# dev/start.sh --no-restart runs first: it makes the Odoo container again when it mounts another checkout's addons/.
set -Eeuo pipefail
[ $# -eq 2 ] || { echo "usage: dev/test-one.sh <db> <test tags>" >&2; exit 2; }
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
"$ROOT/dev/probe.sh"
START_NO_DB=1 "$ROOT/dev/start.sh" --no-restart
# The module of each tag (/module:Class.method) is installed first when the database lacks it.
for m in $(printf %s "$2" | tr ',' '\n' | sed -n 's|^[^/-]*/\([a-z0-9_]*\).*|\1|p'); do
    [ "$(container exec tecbase-dev-db psql -U odoo -d "$1" -tAc "select state from ir_module_module where name='$m'")" = installed ] || {
        echo "==> install $m in $1"
        container exec tecbase-dev-odoo odoo -d "$1" -i "$m" --stop-after-init </dev/null
    }
done
# A reused database can serve old JS bundles: delete the cached ones, Odoo builds them again.
echo "==> delete the cached bundles of $1 (ir_attachment, /web/assets/%)"
container exec tecbase-dev-db psql -U odoo -d "$1" -c "delete from ir_attachment where url like '/web/assets/%'"
# shortcut: a random port in 8200-8899, so a browser test misses the dev server (8069) and dev/test.sh (8079+); a clash is rare
exec container exec -i tecbase-dev-odoo odoo -d "$1" --test-tags "$2" --stop-after-init --http-port "$((8200 + RANDOM % 700))" --log-level=test </dev/null
