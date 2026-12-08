#!/usr/bin/env bash
# Run TecBase module tests in a fresh database tecbase_test.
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
STEP=""
step() { STEP="$1"; echo "==> $1"; }
trap 'echo "FAILED at step: $STEP" >&2' ERR

step "containers"
"$ROOT/dev/start.sh"

step "fresh database $DB"
container exec tecbase-dev-odoo odoo db init --force --country MY "$DB"

step "install and test $MODULES"
# Its own HTTP port: the dev server holds 8069.
container exec tecbase-dev-odoo odoo -d "$DB" -i "$MODULES" --test-tags "$TAGS" \
    --stop-after-init --http-port 8079 --log-level=test
echo "PASS: $MODULES"
