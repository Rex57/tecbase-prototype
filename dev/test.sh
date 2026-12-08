#!/usr/bin/env bash
# Run TecBase module tests in a fresh database tecbase_test, then again after an upgrade of every module.
# Usage: dev/test.sh <module> | --all | --image
#   --all: every module in addons/; --image: tecbase in a container of a fresh image, with no folder mounted
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DB=tecbase_test
CT=tecbase-dev-odoo
IMAGE_CHECK=""
case "${1:-}" in
    --all) MODULES="$(cd "$ROOT/addons" && ls -d */ | tr -d / | paste -sd, -)" ;;
    --image) MODULES=tecbase; IMAGE_CHECK=1 ;;
    ""|-*) echo "usage: dev/test.sh <module> | --all | --image" >&2; exit 2 ;;
    *) MODULES="$1" ;;
esac
TAGS="$(echo "$MODULES" | sed 's|[^,]*|/&|g')"
LOG="$(mktemp)"
STEP=""
step() { STEP="$1"; echo "==> $1"; }
trap 'rc=$?; [ "$rc" = 0 ] || echo "FAILED at step: $STEP" >&2
      rm -f "$LOG"; [ "$CT" = tecbase-dev-odoo ] || container rm -f "$CT" >/dev/null 2>&1 || true' EXIT

# The dev server's cron also runs on this database: a module step that meets a running cron job fails
# ("This cron task is currently being executed"), so it is tried again.
# shortcut: 3 tries 20 s apart; a test server without crons would remove this.
odoo_step() {
    for try in 1 2 3; do
        container exec "$CT" odoo "$@" && return 0
        [ "$try" = 3 ] || { echo "module step failed, try $((try + 1)) of 3 in 20 s" >&2; sleep 20; }
    done
    return 1
}

run_tests() {
    # Its own HTTP port: the dev server holds 8069.
    container exec "$CT" odoo -d "$DB" --test-tags "$TAGS" \
        --stop-after-init --http-port 8079 --log-level=test 2>&1 | tee "$LOG"
    # A registry that failed to load runs no test and still exits 0.
    if grep -q " of 0 tests " "$LOG"; then echo "no test ran" >&2; return 1; fi
}

step "containers"
"$ROOT/dev/start.sh" --no-restart

if [ -n "$IMAGE_CHECK" ]; then
    step "build image tecbase:dev"
    container build -t tecbase:dev "$ROOT"
    container builder stop >/dev/null 2>&1 || true
    step "start tecbase-image-check from the image alone, no folder mounted"
    CT=tecbase-image-check
    container rm -f "$CT" >/dev/null 2>&1 || true
    # The database port on the network gateway, as dev/start.sh publishes it.
    container run -d --name "$CT" -m 2g \
        -e PGHOST=192.168.64.1 -e PGPORT=5433 -e PGUSER=odoo -e PGPASSWORD=odoo tecbase:dev sleep infinity >/dev/null
fi

step "fresh database $DB"
container exec "$CT" odoo db init --force --country MY "$DB"

step "install $MODULES"
# Not `odoo module install`: its last step reads the module list through the registry from before the
# install, which fails once tecbase has removed base_import_module (column "imported" is gone).
odoo_step -d "$DB" -i "$MODULES" --stop-after-init

step "test $MODULES"
run_tests

step "the command line installs and uninstalls sale_product_matrix"
module_state() { container exec tecbase-dev-db psql -U odoo -d "$DB" -tAc "select state from ir_module_module where name='$1'"; }
odoo_step -d "$DB" -i sale_product_matrix --stop-after-init
[ "$(module_state sale_product_matrix)" = installed ]
# A fresh transaction first: the dev server's cron changes ir_cron, which the uninstall locks.
echo 'env.cr.rollback(); env["ir.module.module"].search([("name", "=", "sale_product_matrix")]).button_immediate_uninstall()' \
    | container exec -i "$CT" odoo shell -d "$DB" --no-http
[ "$(module_state sale_product_matrix)" = uninstalled ]

step "upgrade every module"
# -u base, as `odoo module upgrade base` does, without its lock on ir_cron that the dev server's cron holds.
odoo_step -d "$DB" -u base --stop-after-init

step "test $MODULES after the upgrade"
run_tests
echo "PASS: $MODULES"
