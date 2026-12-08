#!/usr/bin/env bash
# Run TecBase module tests in a fresh database tecbase_test, then again after an upgrade of every module.
# Usage: dev/test.sh <module> | --all   (--all: every module in addons/)
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DB=tecbase_test
case "${1:-}" in
    --all) MODULES="$(cd "$ROOT/addons" && ls -d */ | tr -d / | paste -sd, -)" ;;
    ""|-*) echo "usage: dev/test.sh <module> | --all" >&2; exit 2 ;;
    *) MODULES="$1" ;;
esac
TAGS="$(echo "$MODULES" | sed 's|[^,]*|/&|g')"
LOG="$(mktemp)"
trap 'rm -f "$LOG"' EXIT
STEP=""
step() { STEP="$1"; echo "==> $1"; }
trap 'echo "FAILED at step: $STEP" >&2' ERR

run_tests() {
    # Its own HTTP port: the dev server holds 8069.
    container exec tecbase-dev-odoo odoo -d "$DB" --test-tags "$TAGS" \
        --stop-after-init --http-port 8079 --log-level=test 2>&1 | tee "$LOG"
    # A registry that failed to load runs no test and still exits 0.
    if grep -q " of 0 tests " "$LOG"; then echo "no test ran" >&2; return 1; fi
}

step "containers"
"$ROOT/dev/start.sh"

step "fresh database $DB"
container exec tecbase-dev-odoo odoo db init --force --country MY "$DB"

step "install $MODULES"
# Not `odoo module install`: its last step reads the module list through the registry from before the
# install, which fails once tecbase has removed base_import_module (column "imported" is gone).
container exec tecbase-dev-odoo odoo -d "$DB" -i "$MODULES" --stop-after-init

step "test $MODULES"
run_tests

step "the command line installs and uninstalls sale_product_matrix"
module_state() { container exec tecbase-dev-db psql -U odoo -d "$DB" -tAc "select state from ir_module_module where name='$1'"; }
container exec tecbase-dev-odoo odoo -d "$DB" -i sale_product_matrix --stop-after-init
[ "$(module_state sale_product_matrix)" = installed ]
# A fresh transaction first: the dev server's cron changes ir_cron, which the uninstall locks.
echo 'env.cr.rollback(); env["ir.module.module"].search([("name", "=", "sale_product_matrix")]).button_immediate_uninstall()' \
    | container exec -i tecbase-dev-odoo odoo shell -d "$DB" --no-http
[ "$(module_state sale_product_matrix)" = uninstalled ]

step "upgrade every module"
# -u base, as `odoo module upgrade base` does, without its lock on ir_cron that the dev server's cron holds.
container exec tecbase-dev-odoo odoo -d "$DB" -u base --stop-after-init

step "test $MODULES after the upgrade"
run_tests
echo "PASS: $MODULES"
