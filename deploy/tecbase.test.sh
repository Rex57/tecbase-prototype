#!/usr/bin/env bash
# The check of the tecbase command and its installer (run 10, D8 seam a). No server, no Docker: fakes first on PATH
# (docker, curl, id, df, ss, fallocate, mkswap, swapon) record their calls, and TECBASE_SYSROOT puts the server's
# files (/etc/os-release, /proc/meminfo, /etc/fstab, /opt/tecbase, /usr/local/bin) under a scratch folder.
# TECBASE_TEST_TTY=1 stands for a terminal. A few seconds: bash deploy/tecbase.test.sh
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
T="$(cd "$(mktemp -d)" && pwd -P)"; trap 'rm -rf "$T"' EXIT
fail=0
is() { # is <what> <expected> <got>
    [ "$2" = "$3" ] || { echo "FAIL $1: expected [$2], got [$3]" >&2; fail=1; }
}
has() { # has <what> <text> <file>: the file holds the text
    grep -qF -- "$2" "$3" || { echo "FAIL $1: no [$2] in:" >&2; sed 's/^/    /' "$3" >&2; fail=1; }
}
TECBASE="$ROOT/deploy/tecbase.sh"
mkdir "$T/bin"
fake() { # fake <command> <shell body>: records "<command> <args>" in $T/calls, then runs the body
    printf '#!/bin/sh\necho "%s $*" >> "%s/calls"\n%s\n' "$1" "$T" "$2" > "$T/bin/$1"; chmod +x "$T/bin/$1"
}
for c in mkswap swapon chown; do fake "$c" 'exit 0'; done
# docker: the answers setup reads; the shell step's stdin is kept in $T/shell.py; FAKE_SLEEP_AT holds the call that waits
fake docker 'case "$*" in
  *"image inspect"*) printf "PATH=/usr/bin\nTECBASE_VERSION=%s\n" "${FAKE_LATEST:-1.4.2}" ;;
  *"--entrypoint id"*) echo 101 ;;
  *datname*) echo "${FAKE_DB_EXISTS:-0}" ;;
  *to_regclass*) echo t ;;
  *"name = '"'"'base'"'"'"*) echo installed ;;
  *" shell "*) cat > "'"$T"'/shell.py" ;;
esac
case "$*" in *"${FAKE_SLEEP_AT:-none}"*) sleep 3 ;; esac'
fake fallocate 'for a; do f="$a"; done; : > "$f"'
fake id 'echo "${FAKE_UID:-0}"'
fake df 'printf "Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/sda1 100000000 1000 %s 1%% /\n" "${FAKE_FREE_KB:-52428800}"'
fake ss 'printf "%s\n" "${FAKE_LISTEN:-}"'
# curl: the installer's download; it copies the file of this checkout that the address names
fake curl 'for a; do case "$a" in http*) f="$a" ;; esac; done; o=""; prev=""; for a; do [ "$prev" = -o ] && o="$a"; prev="$a"; done; cp "'"$ROOT"'/deploy/${f##*/}" "$o"'
export PATH="$T/bin:$PATH"
export TECBASE_SYSROOT="$T/sys"

server() { # server [<os id> <version> <memory kB> <swap kB>]: a fresh server under $T/sys
    rm -rf "$T/sys" "$T/calls"; mkdir -p "$T/sys/etc" "$T/sys/proc" "$T/sys/usr/local/bin"
    printf 'PRETTY_NAME="X"\nID=%s\nVERSION_ID="%s"\n' "${1:-ubuntu}" "${2:-24.04}" > "$T/sys/etc/os-release"
    printf 'MemTotal:       %s kB\nSwapTotal:      %s kB\n' "${3:-8000000}" "${4:-0}" > "$T/sys/proc/meminfo"
    : > "$T/sys/etc/fstab"
}
snapshot() { (cd "$T/sys" && find . -type f -exec ls -l {} + | awk '{print $1, $5, $NF}' | sort); }
run() { # run <command line...>: "<exit code>", output in $T/out
    local rc=0; "$@" > "$T/out" 2>&1 < /dev/null || rc=$?; echo "$rc"
}
echo "tok-SECRET-123" > "$T/token"
ALL=(--name "Kedai Ali" --owner-name "Ali" --owner-email ali@example.com --domain erp.example.com --mode public --token-file "$T/token")

# help: the eight commands of D3, each with an example; an unknown command shows the help and exits 2
server
for h in help --help; do
    is "tecbase $h" 0 "$(run bash "$TECBASE" "$h")"
    for c in help setup status "update <version>" "install <module>" backup "restore <file>" logs; do
        has "tecbase $h lists $c" "  $c " "$T/out"
    done
    for c in "tecbase setup" "tecbase status" "tecbase update 1.0.1" "tecbase install " "tecbase backup" "tecbase restore /var/backups/tecbase/" "tecbase logs"; do
        has "tecbase $h shows the example $c" "$c" "$T/out"
    done
done
cp "$T/out" "$T/help"
for bad in frobnicate --frob SETUP; do
    is "tecbase $bad" 2 "$(run bash "$TECBASE" "$bad")"
    has "tecbase $bad names it" "unknown command: $bad" "$T/out"
    has "tecbase $bad shows the help" "tecbase update 1.0.1" "$T/out"
done

# the checks before any change: one plain line, exit 1, nothing changed (no file, no call)
check_fails() { # check_fails <what> <expected line> <env...>
    local what="$1" line="$2"; shift 2
    local before; before="$(snapshot)"
    is "$what: exit code" 1 "$(run env "$@" bash "$TECBASE" setup "${ALL[@]}")"
    has "$what: the line" "$line" "$T/out"
    is "$what: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"
    is "$what: no file changed" "$before" "$(snapshot)"
    is "$what: no change call" "" "$(grep -vE '^(id|df|ss) ' "$T/calls" 2>/dev/null || true)"
}
server; check_fails "not root" "tecbase must run as root" FAKE_UID=1000
server debian 12; check_fails "Debian 12" "TecBase needs Ubuntu 24.04" X=1
server ubuntu 22.04; check_fails "Ubuntu 22.04" "TecBase needs Ubuntu 24.04" X=1
server; check_fails "little disk" "TecBase needs 10 GB of free disk" FAKE_FREE_KB=5000000
server; check_fails "port 80 in use" "Port 80 is in use" "FAKE_LISTEN=LISTEN 0 4096 0.0.0.0:80 0.0.0.0:*"
server; check_fails "port 443 in use" "Port 443 is in use" "FAKE_LISTEN=LISTEN 0 4096 [::]:443 [::]:*"
server 1 1 1000000 0; rm -f "$T/sys/etc/os-release"; check_fails "no os-release" "TecBase needs Ubuntu 24.04" X=1
# not a false alarm: port 8080 and 4430 are not 80 and 443
server; is "ports 8080 and 4430 in use" 0 "$(run env "FAKE_LISTEN=LISTEN 0 1 0.0.0.0:8080 0.0.0.0:*
LISTEN 0 1 0.0.0.0:4430 0.0.0.0:*" bash "$TECBASE" setup "${ALL[@]}")"
has "ports 8080 and 4430: the checks pass" "==> Get the TecBase image" "$T/out"

# low memory: a swap file of 2 GB, once, in /etc/fstab
server ubuntu 24.04 2000000 0
run bash "$TECBASE" setup "${ALL[@]}" > /dev/null
has "low memory: a swap file" "fallocate -l 2G $T/sys/swapfile" "$T/calls"
has "low memory: mkswap" "mkswap $T/sys/swapfile" "$T/calls"
has "low memory: swapon" "swapon $T/sys/swapfile" "$T/calls"
is "low memory: fstab" "/swapfile none swap sw 0 0" "$(cat "$T/sys/etc/fstab")"
server; run bash "$TECBASE" setup "${ALL[@]}" > /dev/null
is "enough memory: no swap file" "" "$(grep -E '^(fallocate|mkswap|swapon) ' "$T/calls" || true)"

# no terminal: setup with an answer missing names the options in one line, and changes nothing
for args in "" "--name X" "--name X --owner-name Y --owner-email a@b.c --domain d.e --mode public"; do
    server; before="$(snapshot)"
    is "setup $args, no terminal" 2 "$(run bash "$TECBASE" setup $args)"
    has "setup $args, no terminal: the options" "--owner-email" "$T/out"
    has "setup $args, no terminal: the token option" "--token-file" "$T/out"
    is "setup $args, no terminal: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"
    is "setup $args, no terminal: no change" "$before" "$(snapshot)"
done
server; run env TECBASE_TEST_TTY=1 bash "$TECBASE" setup > /dev/null
is "setup, a fake terminal: no options line" "" "$(grep 'No terminal' "$T/out" || true)"

# the installer (the one line): it puts the command in place, then starts setup; no terminal, no options: one line
server
is "install.sh, no terminal" 2 "$(run env TECBASE_TTY=/nonexistent bash "$ROOT/deploy/install.sh")"
has "install.sh: the command in place" "tecbase" <(ls "$T/sys/usr/local/bin")
is "install.sh: the command runs" 0 "$(run bash "$T/sys/usr/local/bin/tecbase" help)"
run env TECBASE_TTY=/nonexistent bash "$ROOT/deploy/install.sh" > /dev/null
has "install.sh, no terminal: the options" "--owner-email" "$T/out"
is "install.sh, no terminal: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"
has "install.sh: downloads from main" "raw.githubusercontent.com/Rex57/tecbase-prototype/main/deploy/tecbase.sh" "$T/calls"
server; run env TECBASE_TTY=/nonexistent TECBASE_REF=abc123 bash "$ROOT/deploy/install.sh" > /dev/null
has "install.sh: downloads the given commit" "tecbase-prototype/abc123/deploy/tecbase.sh" "$T/calls"
server; is "install.sh, not root" 1 "$(run env FAKE_UID=1000 bash "$ROOT/deploy/install.sh")"
has "install.sh, not root: the line" "must run as root" "$T/out"
is "install.sh, not root: no download" "" "$(grep '^curl ' "$T/calls" || true)"

# setup with options (T-2): the files of /opt/tecbase, the docker calls in order, no secret on the screen or in the log
O="$T/sys/opt/tecbase"
mode() { ls -ld "$1" | cut -c1-10; }
calls() { # the docker calls, one word each, in order
    grep '^docker ' "$T/calls" | while read -r line; do
        case "$line" in
            *" login "*) echo login ;; *" pull "*) echo "pull ${line##*:}" ;; *"image inspect"*) echo inspect ;; *" tag "*) echo tag ;;
            *"--entrypoint id"*) echo uid ;; *"up -d db"*) echo up-db ;; *pg_isready*) echo pg-ready ;; *datname*) echo db-exists ;;
            *to_regclass*) echo db-tables ;; *"name = 'base'"*) echo db-base ;; *"db init"*) echo db-init ;;
            *"-i tecbase --stop-after-init"*) echo install ;; *" shell "*) echo shell ;; *"up -d") echo up ;; *web/health*) echo health ;;
            *) echo "other: $line" ;;
        esac
    done | paste -sd' ' -
}
server
is "setup: exit code" 0 "$(run bash "$TECBASE" setup "${ALL[@]}")"
cp "$T/out" "$T/out1"
is "setup: the docker calls in order" "login pull latest inspect tag uid up-db pg-ready db-exists db-init install shell up health" "$(calls)"
is "setup: the folder is root only" "drwx------" "$(mode "$O")"
for f in compose.yaml odoo.conf secrets settings Caddyfile; do is "setup: $f mode 600" "-rw-------" "$(mode "$O/$f")"; done
for line in "list_db = False" 'dbfilter = ^tecbase$' "proxy_mode = True" "db_name = tecbase"; do has "odoo.conf: $line" "$line" "$O/odoo.conf"; done
has "compose: the exact version" "image: ghcr.io/rex57/tecbase:1.4.2" "$O/compose.yaml"
is "compose: never latest" "" "$(grep ':latest' "$O/compose.yaml" || true)"
has "compose: PostgreSQL 17" "image: postgres:17" "$O/compose.yaml"
is "compose: Odoo's port not published" "" "$(grep 8069: "$O/compose.yaml" || true)"
has "Caddyfile: the domain" "erp.example.com {" "$O/Caddyfile"
has "db init: Malaysia and the owner's login" "db init --force --country MY --username ali@example.com tecbase" "$T/calls"
is "no demo data without --demo" "" "$(grep -- --with-demo "$T/calls" || true)"
db_pw="$(sed -n 's/^PGPASSWORD=//p' "$O/secrets")"; master="$(sed -n 's/^admin_passwd = //p' "$O/odoo.conf")"
owner_pw="$(sed -n 's/^First password (shown once; change it after the first login): //p' "$T/out1")"
is "a database password" 32 "${#db_pw}"; is "a master password" 32 "${#master}"; is "a first password" 32 "${#owner_pw}"
for s in "$db_pw" "$master" tok-SECRET-123; do
    is "secret ${s:0:4}...: not on the screen" 0 "$(grep -cF -- "$s" "$T/out1" || true)"
    is "secret ${s:0:4}...: not in the log" 0 "$(grep -cF -- "$s" "$T/sys/var/log/tecbase.log" || true)"
done
is "the first password: once on the screen" 1 "$(grep -cF -- "$owner_pw" "$T/out1")"
is "the first password: not in the log" 0 "$(grep -cF -- "$owner_pw" "$T/sys/var/log/tecbase.log" || true)"
is "the first password: not in a command line" 0 "$(grep -cF -- "$owner_pw" "$T/calls" || true)"
has "the first password: set through the shell's input" "$owner_pw" "$T/shell.py"
is "the first password: not kept after it was shown" no "$([ -e "$O/first-password" ] && echo yes || echo no)"
has "the address" "https://erp.example.com" "$T/out1"

# a re-run keeps the passwords and the database, writes no .bak when nothing changed, and shows no new password
before="$(cat "$O/secrets" "$O/odoo.conf")"; rm -f "$T/calls"
is "setup again: exit code" 0 "$(run env FAKE_DB_EXISTS=1 bash "$TECBASE" setup "${ALL[@]}")"
is "setup again: the same passwords" "$before" "$(cat "$O/secrets" "$O/odoo.conf")"
is "setup again: no db init" "" "$(grep 'db init' "$T/calls" || true)"
is "setup again: no .bak" "" "$(ls "$O" | grep '\.bak$' || true)"
has "setup again: no new password" "First password: shown at the first setup." "$T/out"
# a changed file: overwritten only after "y", with a .bak
run sh -c 'echo n | TECBASE_TEST_TTY=1 FAKE_DB_EXISTS=1 bash "$0" setup "$@" --version 1.2.3' "$TECBASE" "${ALL[@]}" > /dev/null
has "a changed file, answer n: kept" "image: ghcr.io/rex57/tecbase:1.4.2" "$O/compose.yaml"
has "a changed file, answer n: said" "Kept $O/compose.yaml as it is." "$T/out"
run sh -c 'echo y | TECBASE_TEST_TTY=1 FAKE_DB_EXISTS=1 bash "$0" setup "$@" --version 1.2.3' "$TECBASE" "${ALL[@]}" > /dev/null
has "a changed file, answer y: written" "image: ghcr.io/rex57/tecbase:1.2.3" "$O/compose.yaml"
has "a changed file, answer y: the .bak" "image: ghcr.io/rex57/tecbase:1.4.2" "$O/compose.yaml.bak"

# --version names that version and pulls it, not latest (D16)
server; rm -f "$T/calls"
is "setup --version 1.2.3" 0 "$(run bash "$TECBASE" setup "${ALL[@]}" --version 1.2.3)"
has "setup --version 1.2.3: compose" "image: ghcr.io/rex57/tecbase:1.2.3" "$O/compose.yaml"
is "setup --version 1.2.3: the calls" "login pull 1.2.3 uid up-db pg-ready db-exists db-init install shell up health" "$(calls)"
for v in 1.2 v1.2.3 latest "1.2.3; rm" ""; do
    server; is "setup --version '$v'" 2 "$(run bash "$TECBASE" setup "${ALL[@]}" --version "$v")"
    is "setup --version '$v': no change" "" "$(ls "$T/sys/opt" 2>/dev/null || true)"
done

# bad options: one line, exit 2, no change
for bad in "--mode foo" "--mode PUBLIC" "--mode ''" "--token-file /nonexistent" "--logo /nonexistent" "--frob"; do
    server; eval "extra=($bad)"
    is "setup $bad" 2 "$(run bash "$TECBASE" setup "${ALL[@]}" "${extra[@]}")"
    is "setup $bad: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"
    is "setup $bad: no change" "" "$(ls "$T/sys/opt" 2>/dev/null || true)"
done

# a failure after the first write: the files stay, and the line says how to go on
server
is "a failed database step" 1 "$(run env TECBASE_TEST_FAIL=db bash "$TECBASE" setup "${ALL[@]}")"
has "a failed database step: how to go on" 'Run `tecbase setup` to continue.' "$T/out"
has "a failed database step: the files stay" "PGPASSWORD=" "$O/secrets"

# an interrupt during setup (a Ctrl-C to its process group, as a terminal sends it)
server
set -m
FAKE_SLEEP_AT="db init" bash "$TECBASE" setup "${ALL[@]}" > "$T/out" 2>&1 < /dev/null &
pid=$!
for _ in $(seq 100); do grep -q 'db init' "$T/calls" 2>/dev/null && break; sleep 0.1; done
kill -INT -- -"$pid"; rc=0; wait "$pid" || rc=$?
set +m
is "an interrupt: exit code not 0" yes "$([ "$rc" != 0 ] && echo yes || echo no)"
has "an interrupt: how to go on" 'Run `tecbase setup` to continue.' "$T/out"

[ "$fail" = 0 ] && echo "tecbase check: ok"
exit "$fail"
