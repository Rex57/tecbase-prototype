#!/usr/bin/env bash
# Start TecBase on the Mac: PostgreSQL and Odoo in Apple containers from the TecBase image.
# Usage: dev/start.sh [--demo] [--db <name>] [--no-restart]
#   database: tecbase; with --demo: tecbase_demo, with Odoo's demo data; a checkout that is not the main one must name its own (--db)
#   --no-restart: leave a running Odoo server as it is (dev/test.sh uses it); it also skips the module update
#   modules: each addons/ module the database lacks is installed
# The image (the Dockerfile's dev-test stage, with Chromium) is built when the Odoo container does not exist;
# later runs reuse both containers.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DB=""
DEMO=""
NO_RESTART=""
while [ $# -gt 0 ]; do
    case "$1" in
        --db) DB="$2"; shift 2 ;;
        --demo) DEMO=--with-demo; shift ;;
        --no-restart) NO_RESTART=1; shift ;;
        *) echo "usage: dev/start.sh [--demo] [--db <name>] [--no-restart]" >&2; exit 2 ;;
    esac
done
# The owner's databases tecbase and tecbase_demo belong to the main checkout: a git worktree or a checkout under .kiss/ would update them (run 8 N12).
if [ -z "$DB${START_NO_DB-}" ]; then
    case "$ROOT" in */.kiss/*) OTHER=1 ;; *) OTHER="" ;; esac
    [ "$(git -C "$ROOT" rev-parse --git-dir 2>/dev/null)" = "$(git -C "$ROOT" rev-parse --git-common-dir 2>/dev/null)" ] || OTHER=1
    [ -z "$OTHER" ] || { echo "$ROOT is not the main checkout: give your own database, dev/start.sh --db <name> (or START_NO_DB=1 for the servers alone)" >&2; exit 2; }
fi
[ -n "$DB" ] || DB="tecbase${DEMO:+_demo}"
IMAGE=tecbase:dev
# The DB port is published on the network gateway: the DB container's own address changes when it restarts.
# shortcut: the gateway of Apple's default network (192.168.64.0/24), read it from `container network` if that changes
GW=192.168.64.1
STEP=""
step() { STEP="$1"; echo "==> $1"; }
trap 'rc=$?; [ "$rc" = 0 ] || echo "FAILED at step: $STEP" >&2' EXIT

state() { # missing | running | stopped
    container inspect "$1" 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)[0]["status"]["state"])' 2>/dev/null || echo missing
}
start_container() { # name, then the run arguments for a new container
    local name="$1"; shift
    case "$(state "$name")" in
        missing) container run -d --init --name "$name" "$@" >/dev/null ;;
        running) ;;
        *) container start "$name" >/dev/null ;;
    esac
}
# Errors stop the script: an empty answer must never mean "make the database again".
psql_q() { container exec tecbase-dev-db psql -U odoo -d "$1" -tAc "$2"; }
module_state() { # empty when the database has no module table yet
    psql_q "$DB" "select case when to_regclass('ir_module_module') is not null then (select state from ir_module_module where name='$1') end"
}

step "container system"
container system status >/dev/null 2>&1 || container system start

# The mounts are fixed when a container is made: one that mounts another checkout's addons/ is made again.
# The volume tecbase-dev-data keeps the files.
MOUNTED="$(container inspect tecbase-dev-odoo 2>/dev/null | python3 -c 'import json,sys; print(*[m["source"] for m in json.load(sys.stdin)[0]["configuration"]["mounts"] if m["destination"]=="/mnt/extra-addons"])' 2>/dev/null || true)"
if [ -n "$MOUNTED" ] && [ "$MOUNTED" != "$ROOT/addons" ]; then
    echo "tecbase-dev-odoo mounts $MOUNTED: making it again from $ROOT"
    container rm -f tecbase-dev-odoo >/dev/null
fi

# A server that already runs keeps the Python code it loaded: restart it at the end.
RESTART=""
[ -n "$NO_RESTART" ] || [ "$(state tecbase-dev-odoo)" != running ] || RESTART=1

if [ "$(state tecbase-dev-odoo)" = missing ]; then
    step "build image $IMAGE (dev-test stage, with Chromium)"
    container build --target dev-test -t "$IMAGE" "$ROOT"
    container builder stop >/dev/null 2>&1 || true
    # Odoo's data folder (filestore, backups) lives in a volume, so a new Odoo container keeps it.
    step "volume tecbase-dev-data"
    container volume inspect tecbase-dev-data >/dev/null 2>&1 || container volume create tecbase-dev-data >/dev/null
    # A new volume belongs to root; Odoo runs as the user odoo.
    container run --rm -u root -v tecbase-dev-data:/var/lib/odoo "$IMAGE" chown odoo:odoo /var/lib/odoo
fi

step "start tecbase-dev-db"
start_container tecbase-dev-db -p "$GW:5433:5432" \
    -e POSTGRES_USER=odoo -e POSTGRES_PASSWORD=odoo -e POSTGRES_DB=postgres postgres:17

step "wait for PostgreSQL"
for _ in $(seq 60); do container exec tecbase-dev-db pg_isready -q -U odoo && break; sleep 1; done
container exec tecbase-dev-db pg_isready -q -U odoo

step "start tecbase-dev-odoo"
start_container tecbase-dev-odoo -m 2g -p 127.0.0.1:8069:8069 \
    -v "$ROOT/addons:/mnt/extra-addons" -v "$ROOT/oca:/mnt/oca" -v tecbase-dev-data:/var/lib/odoo \
    -e PGHOST="$GW" -e PGPORT=5433 -e PGUSER=odoo -e PGPASSWORD=odoo "$IMAGE"

wait_odoo() {
    for _ in $(seq 120); do curl -fsS http://127.0.0.1:8069/web/health >/dev/null 2>&1 && break; sleep 1; done
    curl -fsS http://127.0.0.1:8069/web/health; echo
}
step "wait for Odoo"
wait_odoo

[ -z "${START_NO_DB-}" ] || { echo "START_NO_DB: no dev database"; exit 0; } # the GitHub run needs only the servers
step "database $DB"
# A database whose base module is not installed holds no data: an interrupted init, made again.
EXISTS="$(psql_q postgres "select 1 from pg_database where datname='$DB'")"
BASE=""
[ "$EXISTS" != 1 ] || BASE="$(module_state base)"
if [ "$BASE" != installed ]; then
    container exec tecbase-dev-odoo odoo db init --force --country MY $DEMO "$DB"
fi
TECBASE="$(module_state tecbase)"
# Every addons/ module the database lacks is installed (a module added by a merge, or a new database).
MISSING=""
for f in "$ROOT"/addons/*/__manifest__.py; do
    m="$(basename "$(dirname "$f")")"
    [ "$(module_state "$m")" = installed ] || MISSING="${MISSING:+$MISSING,}$m"
done
if [ -n "$MISSING" ]; then
    # Not `odoo module install`: see dev/test.sh.
    step "install $MISSING"
    container exec tecbase-dev-odoo odoo -d "$DB" -i "$MISSING" --stop-after-init
fi
if [ "$TECBASE" = installed ] && [ -z "$NO_RESTART" ]; then
    # A merge can add fields: update every TecBase module of $DB (from addons/) before the server loads them.
    MODS=""
    for m in $(psql_q "$DB" "select name from ir_module_module where state='installed' order by name"); do
        [ ! -f "$ROOT/addons/$m/__manifest__.py" ] || MODS="${MODS:+$MODS,}$m"
    done
    step "update modules $MODS"
    container exec tecbase-dev-odoo odoo -d "$DB" -u "$MODS" --stop-after-init
fi
if [ -n "$RESTART" ]; then
    step "restart tecbase-dev-odoo"
    container stop tecbase-dev-odoo >/dev/null
    container start tecbase-dev-odoo >/dev/null
    wait_odoo
fi
echo "TecBase runs at http://127.0.0.1:8069 (database $DB, login admin/admin)"
