#!/usr/bin/env bash
# Run TecBase module tests in a fresh test database, then again after an upgrade of every module.
# Usage: dev/test.sh <module> | --all | --image  [--quick | --commit | --part <part>] [--db <name>_test] [--tags <test tags>]
#   <module>: starts from a saved copy of a database with only Odoo's own modules (core_copy); our modules install new
#   --commit: the proof of HEAD (run 7 D15): the tours of the areas that HEAD's own files touch, and the cross-app tour (dev/tours.sh)
#   --quick: install and tests only, no update pass: the red/green loop, never a ticket's proof (not with --all or --image)
#   The second pass runs every other test and each screen and till tour once, at 1440 in Light; --all runs both passes in full (D11)
#   --all: every module in addons/; --image: tecbase in a container of a fresh image, one pass, no upgrade (D13)
#   --part: one part of the normal run on GitHub (run 7 D21; tecbase,tecbase_form_dialog,tecbase_theme): a, b, c, d, e, f or rest = a share of
#     the first pass (no upgrade); upa, upb, upc, upd, uprest = install, the upgrade steps and a share of the second pass; uprest ends (with
#     tecbase_form_dialog) with its uninstall and the rollback test. The parts together are the run without --part; no PASS line (.github/workflows/test.yml writes it)
#     With --all: 1a, 1b, 1rest = the first pass; 2a, 2b, 2c, 2rest = install, the steps between, and the second pass (both in full); 2rest ends
#     with the uninstall of tecbase_form_dialog and the rollback test. Each part starts from an empty database.
#   A browser test that stopped before its first step (the tour never ready) runs once more alone, when it is the only kind of failure: run_tests
#   --tags: these tests in place of the modules' own (dev/odoo-till-tests.sh); it implies --quick
#   --db: the test database (default tecbase_test); it is deleted and made again, so its name must end in _test
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DB=tecbase_test
CT=tecbase-dev-odoo
IMAGE_CHECK=""
QUICK=""
COMMIT=""
PART=""
FROM_ZERO=""
MODULES=""
TAGS=""
usage() { echo "usage: dev/test.sh <module> | --all | --image  [--quick | --commit | --part <part>] [--db <name>_test] [--tags <test tags>]" >&2; exit 2; }
while [ $# -gt 0 ]; do
    case "$1" in
        --db) [ $# -ge 2 ] || usage; DB="$2"; shift 2 ;;
        --all) MODULES="$(cd "$ROOT/addons" && ls -d */ | tr -d / | paste -sd, -)"; FROM_ZERO=1; shift ;;
        --image) MODULES=tecbase; IMAGE_CHECK=1; FROM_ZERO=1; shift ;;
        --quick) QUICK=1; shift ;;
        --commit) COMMIT=1; shift ;;
        --part) [ $# -ge 2 ] || usage; PART="$2"; shift 2 ;;
        --tags) [ $# -ge 2 ] && [ -n "$2" ] || usage; TAGS="$2"; QUICK=1; shift 2 ;;
        ""|-*) usage ;;
        *) MODULES="$1"; shift ;;
    esac
done
[ -n "$MODULES" ] || usage
[ -z "$QUICK" ] || [ -z "$FROM_ZERO" ] || usage
[ -z "$COMMIT" ] || [ -z "$FROM_ZERO$QUICK" ] || usage # --tags implies --quick
[ -z "$PART" ] || [ -z "$QUICK$COMMIT$TAGS$IMAGE_CHECK" ] || usage
# The test database is deleted and made again: only a name that ends in _test, in plain characters.
case "$DB" in *[!a-z0-9_]* | _test) usage ;; *_test) ;; *) usage ;; esac
[ -n "$TAGS" ] || TAGS="$(echo "$MODULES" | sed 's|[^,]*|/&|g')"
BASE_TAGS="$TAGS"
LABEL="$MODULES"
source "$ROOT/dev/tours.sh"
P2="" # a part that goes on to the upgrade steps and the second pass
LAST=uprest # the part that ends with the uninstall of tecbase_form_dialog and the rollback test
if [ -n "$PART" ] && [ -z "$FROM_ZERO" ]; then
    case " $(part_names) $(up_part_names) " in *" $PART "*) ;; *) usage ;; esac
    case "$PART" in up*) P2=1; BASE_TAGS="$(up_part_tags "$PART" "$BASE_TAGS")" ;; *) TAGS="$(part_tags "$PART" "$BASE_TAGS")" ;; esac
elif [ -n "$PART" ]; then # --all: parts 1* are the first pass, parts 2* install, run the steps between, and are the second pass
    case " $(full_part_names) " in *" $PART "*) ;; *) usage ;; esac
    TAGS="$(full_part_tags "$PART" "$BASE_TAGS")"
    LAST="$(full_part_names | tr ' ' '\n' | tail -1)"
    case "$PART" in 2*) P2=1 ;; esac
fi
if [ -n "$COMMIT" ]; then
    # HEAD's own files; a first commit has no parent, so every tour runs.
    AREAS="$(tour_areas $(git -C "$ROOT" diff --name-only HEAD~1 HEAD 2>/dev/null || echo unknown))"
    TAGS="$BASE_TAGS$(tour_skip_tags "$AREAS")"
    [ "$AREAS" = all ] || LABEL="$MODULES (tours: $(echo "$AREAS" | tr ' ' ,))"
    echo "tours of this commit: $AREAS (and the cross-app tour)"
fi
LOG="$(mktemp)"
RAN=0 # tests that ran, for the PART line
STEP=""
step() { STEP="$1"; echo "==> $1 ($(date +%T))"; }
trap 'rc=$?; [ "$rc" = 0 ] || echo "FAILED at step: $STEP" >&2
      rm -f "$LOG"; [ "$CT" = tecbase-dev-odoo ] || container rm -f "$CT" >/dev/null 2>&1 || true' EXIT
# An interrupt stops the run (odoo_step would otherwise try its step again); the next run makes the database again.
trap 'exit 130' INT TERM

# The dev server's cron also runs on this database: a module step that meets a running cron job fails
# ("This cron task is currently being executed"), so it is tried again.
# shortcut: 3 tries 20 s apart; a test server without crons would remove this.
odoo_step() {
    for try in 1 2 3; do
        container exec -i "$CT" odoo "$@" <<<"${STDIN-}" && return 0
        [ "$try" = 3 ] || { echo "module step failed, try $((try + 1)) of 3 in 20 s" >&2; sleep 20; }
    done
    return 1
}

free_port() { # the first free port from 8079 up, inside the Odoo container
    container exec "$CT" python3 -c '
import socket
for port in range(8079, 8179):
    with socket.socket() as s:
        try:
            s.bind(("0.0.0.0", port))
        except OSError:
            continue
    print(port)
    break'
}

# A browser test that stopped before its first step (run 8a D16; GitHub run 49667794492): Chrome read nothing for 5 s while the page loaded,
# so the tour was never ready: the traceback holds _wait_ready and "TimeoutError: Runtime.evaluate(", or Odoo's "The ready ... code was
# always falsy". Reads the log of a pass on stdin; prints the --test-tags of each failed test and exits 0 only when EVERY failure is
# of that kind and there are 1 or 2 tests. A fault in our own start code fails alone too, so the rerun keeps it a failure.
# shortcut: reads Odoo's log shape (the line "ERROR: Class.test", then its traceback); another shape means no rerun, the run fails as before.
stopped_before_first_step() {
    python3 -c 'import re, sys
text = sys.stdin.read()
rec = re.compile(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,\d+ \d+ ")
head = re.compile(r"^\S+ \S+ \d+ ERROR \S+ odoo\.addons\.(\w+)\.tests\S*: (?:ERROR|FAIL): (\w+\.\w+)$")
fails, cur = [], None
for line in text.splitlines():
    if rec.match(line):
        h = head.match(line)
        cur = [h.groups(), []] if h else None
        if cur:
            fails.append(cur)
    elif cur:
        cur[1].append(line)
def stopped(body):
    timeout = any(re.match(r"^  File .*, in _wait_ready$", l) for l in body) and any(l.startswith("TimeoutError: Runtime.evaluate(") for l in body)
    return timeout or any(re.match(r"^AssertionError: (False is not true : )?The ready \".*\" code was always falsy$", l) for l in body)
counts = re.findall(r"(\d+) failed, (\d+) error\(s\) of \d+ tests", text)
if not (counts and 1 <= len(fails) <= 2 and sum(map(int, counts[-1])) == len(fails) and all(stopped(b) for _, b in fails)):
    sys.exit(1)
for (mod, name), _ in fails:
    print("/%s:%s" % (mod, name))'
}

rerun_alone() { # $1: the --test-tags of one test. Same database, its own log: the PART line counts the test once.
    local one rc=0 name
    name="${1#*:}"; one="$(mktemp)"
    container exec "$CT" odoo -d "$DB" --test-tags "$1" --stop-after-init --http-port "$(free_port)" --log-level=test 2>&1 | tee "$one" || rc=$?
    if [ "$rc" = 0 ] && ! grep -q " of 0 tests " "$one"; then
        echo "RERUN $name: passed alone; the browser had stopped before its first step"
    else
        echo "RERUN $name: failed alone too, so it is a failure" >&2; rc=1
    fi
    rm -f "$one"
    return "$rc"
}

run_tests() {
    # Its own HTTP port: the dev server holds 8069, and another test run may hold 8079.
    # shortcut: checked just before the run, so two runs that check in the same second can pick the same port.
    local port n rc=0 tag alone
    port="$(free_port)"
    container exec "$CT" odoo -d "$DB" --test-tags "$TAGS" \
        --stop-after-init --http-port "$port" --log-level=test 2>&1 | tee "$LOG" || rc=$?
    if [ "$rc" != 0 ]; then # a failed pass ends the run, unless every failure is of that one kind and passes alone
        alone="$(stopped_before_first_step < "$LOG")" || return "$rc"
        for tag in $alone; do rerun_alone "$tag" || return 1; done
    fi
    # A registry that failed to load runs no test and still exits 0.
    if grep -q " of 0 tests " "$LOG"; then echo "no test ran" >&2; return 1; fi
    n="$(sed -En 's/.* of ([0-9]+) tests.*/\1/p' "$LOG" | tail -1)"; RAN=$((RAN + ${n:-0}))
}

# A full pass is the proof of this commit: the log is in the main checkout, so every worktree shares it.
# Changes in addons/ or dev/ that are not committed mean the run does not prove HEAD: no PASS line then.
record_pass() {
    local dirty proofs
    dirty="$(git -C "$ROOT" status --porcelain -- addons dev)"
    if [ -n "$dirty" ]; then
        echo "tests passed, but no PASS line: addons/ or dev/ has changes that are not committed, so the run does not prove HEAD:" >&2
        echo "$dirty" >&2
        return 0
    fi
    [ -z "$IMAGE_CHECK" ] || LABEL="$LABEL (image)" # no Chromium in the shipped image: no tour ran, so proof-check.sh ignores it
    echo "PASS: $LABEL"
    proofs="$(cd "$(git -C "$ROOT" rev-parse --git-common-dir)/.." && pwd)/.kiss/proofs.log"
    mkdir -p "$(dirname "$proofs")"
    echo "PASS $LABEL at $(git -C "$ROOT" rev-parse HEAD)" >> "$proofs"
}

step "containers"
"$ROOT/dev/probe.sh"
START_NO_DB=1 "$ROOT/dev/start.sh" --no-restart # the run has its own database

if [ -n "$IMAGE_CHECK" ]; then
    step "build image tecbase:dev"
    container build -t tecbase:dev "$ROOT"
    container builder stop >/dev/null 2>&1 || true
    step "start tecbase-image-check-$DB from the image alone, no folder mounted"
    CT="tecbase-image-check-$DB"
    container rm -f "$CT" >/dev/null 2>&1 || true
    # The database port on the network gateway, as dev/start.sh publishes it.
    container run -d --init --name "$CT" -m 2g \
        -e PGHOST=192.168.64.1 -e PGPORT=5433 -e PGUSER=odoo -e PGPASSWORD=odoo tecbase:dev sleep infinity >/dev/null
    step "the shipped image has no Chromium"
    container exec "$CT" sh -c '! command -v chromium'
fi

# Odoo's own modules that $MODULES need (depends, from the manifests; never addons/ or oca/) are installed once in a
# saved database, named by the image digest and that list. A run copies it (db duplicate copies the filestore too).
# It is built under a temporary name and renamed when complete, so an interrupted build is never used.
core_copy() {
    local core digest tpl tmp
    core="$(container exec "$CT" python3 -c '
import ast, os, sys
local = ["/mnt/extra-addons", "/mnt/oca"]
core_dir = "/usr/lib/python3/dist-packages/odoo/addons"
seen, core, todo = set(), set(), sys.argv[1].split(",")
while todo:
    m = todo.pop()
    if m in seen:
        continue
    seen.add(m)
    for d in local + [core_dir]:
        f = os.path.join(d, m, "__manifest__.py")
        if os.path.exists(f):
            if d == core_dir:
                core.add(m)
            todo += ast.literal_eval(open(f).read()).get("depends", [])
            break
    else:
        sys.exit("module not found: " + m)
print(",".join(sorted(core)))' "$MODULES")"
    digest="$(container image inspect tecbase:dev | python3 -c 'import json,sys; print(json.load(sys.stdin)[0]["id"][:12])')"
    tpl="core_${digest}_$(printf %s "$core" | shasum | cut -c1-10)"
    # Drop the copies of other images, and the tmp of a run that is gone (not a live run: two runs may build at once).
    local name pid
    for name in $(container exec tecbase-dev-db psql -U odoo -d postgres -tAc "select datname from pg_database where datname like 'core\\_%'"); do
        pid="${name##*_tmp}"
        if [ "${name#core_"${digest}"_}" = "$name" ] || { [ "$pid" != "$name" ] && ! kill -0 "$pid" 2>/dev/null; }; then
            echo "drop the old saved database $name"
            container exec "$CT" odoo db drop "$name"
        fi
    done
    if [ "$(container exec tecbase-dev-db psql -U odoo -d postgres -tAc "select 1 from pg_database where datname='$tpl'")" != 1 ]; then
        tmp="${tpl}_tmp$$"
        step "build the saved database $tpl (Odoo's own modules only)"
        container exec "$CT" odoo db init --force --country MY "$tmp"
        odoo_step -d "$tmp" -i "$core" --stop-after-init
        container exec "$CT" odoo db rename "$tmp" "$tpl" || container exec "$CT" odoo db drop "$tmp"
    fi
    container exec "$CT" odoo db duplicate --force "$tpl" "$DB"
}

if [ -n "$FROM_ZERO" ]; then
    step "fresh database $DB"
    container exec "$CT" odoo db init --force --country MY "$DB"
else
    step "database $DB from the saved copy"
    core_copy
fi

step "install $MODULES"
# Not `odoo module install`: its last step reads the module list through the registry from before the
# install, which fails once tecbase has removed base_import_module (column "imported" is gone).
odoo_step -d "$DB" -i "$MODULES" --stop-after-init

if [ -z "$P2" ]; then
    step "test $MODULES"
    run_tests
fi
# A pass-1 part ends here; the parts upa, upb, upc and uprest go on to the upgrade (the workflow adds the numbers of the parts).
if [ -n "$PART" ] && [ -z "$P2" ]; then echo "PART $PART OK: $RAN tests"; exit 0; fi

if [ -n "$QUICK" ]; then
    echo "QUICK PASS: $MODULES (no update pass; not a ticket proof)"
    exit 0
fi

# --image: one pass, no upgrade of its own; --all tests the upgrade at the same commit (D13).
if [ -n "$IMAGE_CHECK" ]; then record_pass; exit 0; fi

step "the command line installs and uninstalls sale_product_matrix"
module_state() { container exec tecbase-dev-db psql -U odoo -d "$DB" -tAc "select state from ir_module_module where name='$1'"; }
odoo_step -d "$DB" -i sale_product_matrix --stop-after-init
[ "$(module_state sale_product_matrix)" = installed ]
# A fresh transaction first: the dev server's cron changes ir_cron, which the uninstall locks.
STDIN='env.cr.rollback(); env["ir.module.module"].search([("name", "=", "sale_product_matrix")]).button_immediate_uninstall()' \
    odoo_step shell -d "$DB" --no-http
[ "$(module_state sale_product_matrix)" = uninstalled ]

HAS_TECBASE=""; [[ ",$MODULES," != *,tecbase,* ]] || HAS_TECBASE=1
if [ -n "$HAS_TECBASE" ]; then
    step "switch Point of Sale off in Settings, TecBase apps"
    STDIN='env.cr.rollback(); env["res.config.settings"].create({"tecbase_app_point_of_sale": False}).execute(); env.cr.commit()' \
        odoo_step shell -d "$DB" --no-http
fi

step "upgrade every module"
# -u base, as `odoo module upgrade base` does, without its lock on ir_cron that the dev server's cron holds.
odoo_step -d "$DB" -u base --stop-after-init

if [ -n "$HAS_TECBASE" ]; then
    step "Point of Sale is still off after the upgrade (T-4); switch it on again for the tests"
    pos_active="$(container exec tecbase-dev-db psql -U odoo -d "$DB" -tAc "select m.active from ir_ui_menu m join ir_model_data d on d.res_id = m.id and d.model = 'ir.ui.menu' where d.module = 'point_of_sale' and d.name = 'menu_point_root'")"
    [ "$pos_active" = f ] || { echo "the app Point of Sale is on again after the upgrade of every module (it was switched off in Settings, TecBase apps)" >&2; exit 1; }
    STDIN='env.cr.rollback(); env["res.config.settings"].create({"tecbase_app_point_of_sale": True}).execute(); env.cr.commit()' \
        odoo_step shell -d "$DB" --no-http
fi

step "test $MODULES after the upgrade"
# The second pass (D11): every other test, and each screen and till tour once; --all keeps both passes in full.
[ -n "$FROM_ZERO" ] || TAGS="$BASE_TAGS$(tour_light_tags)"
run_tests

# The rollback switch (run 4, T-2): the Host uninstalls the pop-up module, and Odoo's full-page forms return.
# Last, as it changes the database; tecbase does not depend on the module (D10), so tecbase stays.
if [[ ",$MODULES," == *,tecbase_form_dialog,* ]] && { [ -z "$PART" ] || [ "$PART" = "$LAST" ]; }; then
    step "the command line uninstalls tecbase_form_dialog"
    # A quotation made before the uninstall, for the rollback test; again on a retry only when missing.
    STDIN='env.cr.rollback()
if not env["sale.order"].search([("client_order_ref", "=", "ROLLBACK-1")]):
    partner = env["res.partner"].create({"name": "Rollback Customer"})
    product = env["product.product"].create({"name": "Rollback Product", "list_price": 7})
    env["sale.order"].create({"partner_id": partner.id, "client_order_ref": "ROLLBACK-1", "user_id": env.ref("base.user_admin").id,
                              "order_line": [(0, 0, {"product_id": product.id, "product_uom_qty": 3})]})
    env.cr.commit()' odoo_step shell -d "$DB" --no-http
    # The rollback test lives in tecbase_theme, which stays installed.
    odoo_step -d "$DB" -i tecbase_theme --stop-after-init
    STDIN='env.cr.rollback(); env["ir.module.module"].search([("name", "=", "tecbase_form_dialog")]).button_immediate_uninstall()' \
        odoo_step shell -d "$DB" --no-http
    [ "$(module_state tecbase_form_dialog)" = uninstalled ]
    if [[ ",$MODULES," == *,tecbase,* ]]; then
        step "tecbase and its backup schedule stay after the uninstall (D10)"
        [ "$(module_state tecbase)" = installed ] || { echo "tecbase is not installed after the uninstall of tecbase_form_dialog" >&2; exit 1; }
        backups="$(container exec tecbase-dev-db psql -U odoo -d "$DB" -tAc "select count(*) from ir_model_data d join db_backup b on b.id = d.res_id where d.module = 'tecbase' and d.name = 'db_backup_daily'")"
        [ "$backups" = 1 ] || { echo "the backup schedule tecbase.db_backup_daily is gone after the uninstall of tecbase_form_dialog" >&2; exit 1; }
        step "an update of tecbase leaves tecbase_form_dialog uninstalled"
        odoo_step -d "$DB" -u tecbase --stop-after-init
        [ "$(module_state tecbase_form_dialog)" = uninstalled ] || { echo "-u tecbase installed tecbase_form_dialog again" >&2; exit 1; }
    fi

    step "rollback test after the uninstall"
    TAGS=tecbase_rollback run_tests
fi
if [ -n "$PART" ]; then echo "PART $PART OK: $RAN tests"; exit 0; fi
record_pass
