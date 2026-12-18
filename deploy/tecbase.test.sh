#!/usr/bin/env bash
# The check of the tecbase command and its installer (run 10, D8 seam a). No server, no Docker: fakes first on PATH
# (docker, curl, getent, sleep, id, df, ss, fallocate, mkswap, swapon, chown) record their calls, and TECBASE_SYSROOT puts the server's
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
  login*) cat > /dev/null ;; # as docker does: with no reader, the pipe ends setup with 141 now and then
  *"image inspect"*) printf "PATH=/usr/bin\nTECBASE_VERSION=%s\n" "${FAKE_LATEST:-1.4.2}" ;;
  *"--entrypoint id"*) echo 101 ;;
  *"rename to tecbase_old"*) : > "'"$T"'/old" ;; # restore: the old database under its other name, while $T/old exists
  *"tecbase_old rename to tecbase"*|*"drop database "*"tecbase_old with"*) rm -f "'"$T"'/old" ;;
  *"count(*) from pg_database where datname in"*) if [ -e "'"$T"'/old" ]; then echo 2; else echo 0; fi ;; # what a cut restore left
  *datconnlimit*) if [ -e "'"$T"'/old" ]; then echo 1; else echo 0; fi ;;
  *"db dump"*) for a; do f="$a"; done; cp "'"$T"'/good.zip" "'"$T"'/sys/var/backups/tecbase/${f##*/}" ;;
  *"--name tecbase-restore"*) mkdir -p "'"$T"'/fs/tecbase_new"; : > "'"$T"'/fs/tecbase_new/restored" ;;
  *"cd /var/lib/odoo/filestore"*) for a; do :; done; mkdir -p "'"$T"'/fs"; sh -c "$(printf %s "$a" | sed "s|/var/lib/odoo/filestore|\"'"$T"'/fs\"|")" || exit 1 ;; # the files, for real
  *" stop caddy odoo") : > "'"$T"'/stopped" ;;
  *" up -d") rm -f "'"$T"'/stopped" ;;
  *"--entrypoint python3"*) for a; do case "$a" in *:/tmp/backup.zip:ro) f="${a%:/tmp/backup.zip:ro}" ;; esac; done # the check itself, on the given file
      PYTHONPATH="'"$T"'/image" python3 -c "$(printf %s "$a" | sed "s|/tmp/backup.zip|$f|; s|/mnt/extra-addons|'"$T"'/image|")" || exit 1 ;;
  *datname*) echo "${FAKE_DB_EXISTS:-0}" ;;
  *to_regclass*) echo t ;;
  *"exec -T caddy "*http://odoo:8069/web/login) [ -z "${FAKE_NO_LOGIN:-}" ] || exit 1 ;;
  *"exec -T caddy "*http://odoo:8069/web/health) [ -z "${FAKE_UNREACHABLE:-}${FAKE_STOPPED:-}" ] && [ ! -e "'"$T"'/stopped" ] || exit 1 ;;
  *printenv*) [ -z "${FAKE_STOPPED:-}" ] || exit 1; echo 1.4.2 ;;
  *ir_mail_server*) [ -z "${FAKE_DB_DOWN:-}" ] || exit 1; echo "${FAKE_MAIL:-0}" ;;
  *" logs "*) echo "odoo log line" ;;
  *user_admin*) echo "${FAKE_LOGIN:-ali@example.com}" ;;
  *"name = '"'"'base'"'"'"*) echo installed ;;
  *" shell "*) cat > "'"$T"'/shell.py" ;;
esac
case "$*" in *"${FAKE_SLEEP_AT:-none}"*) /bin/sleep 3 ;; esac
case "$*" in *"${FAKE_FAIL_AT:-none}"*) exit 1 ;; esac'
fake fallocate 'for a; do f="$a"; done; : > "$f"'
fake id 'echo "${FAKE_UID:-0}"'
fake df 'printf "Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/sda1 100000000 1000 %s 1%% /\n" "${FAKE_FREE_KB:-52428800}"'
# openssl: the certificate of port 443 (FAKE_CERT empty: none; FAKE_CERT_LEFT: the seconds it has left); the rest is the real one
real_openssl="$(command -v openssl)"
fake openssl 'case "$*" in
  s_client*) echo "${FAKE_CERT-PEM}" ;;
  "x509 -noout -enddate") echo "notAfter=Mar  1 12:00:00 2027 GMT" ;;
  "x509 -noout -checkend "*) [ "${FAKE_CERT_LEFT:-5000000}" -ge "$4" ] ;;
  x509) grep PEM ;;
  *) exec "'"$real_openssl"'" "$@" ;;
esac'
fake timeout 'shift; exec "$@"'
# getent: the domain's A records (FAKE_DNS, empty: none); sleep: no wait
fake getent '[ -z "${FAKE_DNS-203.0.113.10}" ] || echo "${FAKE_DNS-203.0.113.10}  STREAM $3"'
fake sleep 'exit 0'
# flock: the real one; the Mac has none, so there the same kernel lock by Python on the same open file
command -v flock > /dev/null || { printf '#!/bin/sh\nexec python3 -c "import fcntl; fcntl.flock(9, fcntl.LOCK_EX | fcntl.LOCK_NB)" 2> /dev/null\n' > "$T/bin/flock"; chmod +x "$T/bin/flock"; }
fake ss 'printf "%s\n" "${FAKE_LISTEN:-}"'
# curl: this server's public address (FAKE_IP), or the installer's download: a copy of the file of this checkout that the address names
fake curl 'case "$*" in *api.ipify.org*) echo "${FAKE_IP-203.0.113.10}"; exit 0 ;; esac; for a; do case "$a" in http*) f="$a" ;; esac; done; o=""; prev=""; for a; do [ "$prev" = -o ] && o="$a"; prev="$a"; done; cp "'"$ROOT"'/deploy/${f##*/}" "$o"'
export PATH="$T/bin:$PATH"
export TECBASE_SYSROOT="$T/sys"

server() { # server [<os id> <version> <memory kB> <swap kB>]: a fresh server under $T/sys
    rm -rf "$T/sys" "$T/calls" "$T/old" "$T/stopped" "$T/fs"; mkdir -p "$T/sys/etc" "$T/sys/proc" "$T/sys/usr/local/bin"
    printf 'PRETTY_NAME="X"\nID=%s\nVERSION_ID="%s"\n' "${1:-ubuntu}" "${2:-24.04}" > "$T/sys/etc/os-release"
    printf 'MemTotal:       %s kB\nSwapTotal:      %s kB\n' "${3:-8000000}" "${4:-0}" > "$T/sys/proc/meminfo"
    : > "$T/sys/etc/fstab"
}
snapshot() { (cd "$T/sys" && { find . -path ./run -prune -o -type f -exec ls -l {} + | awk '{print $1, $5, $NF}'; find . -path ./run -prune -o -type f -exec cksum {} +; } | sort); }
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
            "docker login "*) echo login ;; *" pull "*) echo "pull ${line##*:}" ;; *"image inspect"*) echo inspect ;; *" tag "*) echo tag ;;
            *"--entrypoint id"*) echo uid ;; *"up -d db"*) echo up-db ;; *" stop caddy odoo") echo stop ;; *pg_isready*) echo pg-ready ;; *datname*) echo db-exists ;;
            *to_regclass*) echo db-tables ;; *user_admin*) echo owner ;; *"name = 'base'"*) echo db-base ;; *"db init"*) echo db-init ;;
            *"-i tecbase --stop-after-init"*) echo install ;; *" shell "*) echo shell ;; *"up -d") echo up ;; *web/health*) echo health ;;
            *) echo "other: $line" ;;
        esac
    done | paste -sd' ' -
}
server
is "setup: exit code" 0 "$(run bash "$TECBASE" setup "${ALL[@]}")"
cp "$T/out" "$T/out1"
is "setup: the docker calls in order" "login pull latest inspect tag uid up-db stop pg-ready db-exists db-init install shell up health owner" "$(calls)"
is "setup: the folder is root only" "drwx------" "$(mode "$O")"
for f in compose.yaml odoo.conf secrets settings Caddyfile; do is "setup: $f mode 600" "-rw-------" "$(mode "$O/$f")"; done
for line in "list_db = False" 'dbfilter = ^tecbase$' "proxy_mode = True" "db_name = tecbase" "http_interface = 0.0.0.0"; do has "odoo.conf: $line" "$line" "$O/odoo.conf"; done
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
# a re-run with no --version keeps the version of this server: only `tecbase update` goes to a newer release
is "setup again, a newer release is out: exit code" 0 "$(run env FAKE_DB_EXISTS=1 FAKE_LATEST=1.5.0 bash "$TECBASE" setup "${ALL[@]}")"
has "setup again, a newer release is out: the same version" "TecBase 1.4.2 is ready" "$T/out"
# no terminal and a file that differs: one line that names the files, exit 1, no change (also no swap file)
printf 'MemTotal: 2000000 kB\nSwapTotal: 0 kB\n' > "$T/sys/proc/meminfo"
differs() { # differs <what> <the files> <setup options...>
    local what="$1" files="$2" f before; shift 2
    before="$(snapshot)"; rm -f "$T/calls"
    is "$what: exit code" 1 "$(run env FAKE_DB_EXISTS=1 bash "$TECBASE" setup "${ALL[@]}" "$@")"
    is "$what: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"
    is "$what: the files" "$files" "$(grep -oE '(secrets|settings|odoo.conf|Caddyfile|compose.yaml)' "$T/out" | paste -sd' ' -)"
    is "$what: no change" "$before" "$(snapshot)"
    is "$what: no change call" "" "$(grep -E '^(docker|fallocate|chown) ' "$T/calls" || true)"
}
differs "another domain, no terminal" "settings Caddyfile" --domain new.example.com
differs "another mode, no terminal" "settings Caddyfile" --mode proxy
differs "another name, no terminal" "settings" --name "Kedai Abu"
differs "another version, no terminal" "compose.yaml" --version 1.2.3
cp -p "$O/odoo.conf" "$T/odoo.conf"; echo "workers = 2" >> "$O/odoo.conf"
differs "a file edited by hand, no terminal" "odoo.conf"
cp -p "$T/odoo.conf" "$O/odoo.conf"
printf 'MemTotal: 8000000 kB\nSwapTotal: 0 kB\n' > "$T/sys/proc/meminfo"
# the same name under another locale (an SSH session, then a script) is no change
cp -Rp "$T/sys" "$T/sys.keep"; server
run env LC_ALL=C.UTF-8 bash "$TECBASE" setup "${ALL[@]}" --name "王记" > /dev/null
is "setup again under another locale" 0 "$(run env LC_ALL=C FAKE_DB_EXISTS=1 bash "$TECBASE" setup "${ALL[@]}" --name "王记")"
rm -rf "$T/sys"; mv "$T/sys.keep" "$T/sys"
# a changed file at a terminal: overwritten only after "y", with a .bak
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
is "setup --version 1.2.3: the calls" "login pull 1.2.3 uid up-db stop pg-ready db-exists db-init install shell up health owner" "$(calls)"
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

# Odoo answers itself, but Caddy cannot reach it (a visitor gets 502): setup does not say "ready", in every mode
for m in public proxy test; do
    server
    is "mode $m, Odoo out of Caddy's reach: exit code" 1 "$(run env FAKE_UNREACHABLE=1 bash "$TECBASE" setup "${ALL[@]}" --mode "$m")"
    is "mode $m, Odoo out of Caddy's reach: not ready" "" "$(grep 'is ready' "$T/out" || true)"
    has "mode $m, Odoo out of Caddy's reach: the line" "Odoo does not answer" "$T/out"
done

# a signal during setup, to its process group: a Ctrl-C (INT), a stop of the server (TERM), a lost SSH connection (HUP)
for s in "INT 130" "TERM 143" "HUP 129"; do
    server
    set -m
    FAKE_SLEEP_AT="db init" bash "$TECBASE" setup "${ALL[@]}" > "$T/out" 2>&1 < /dev/null &
    pid=$!
    for _ in $(seq 100); do grep -q 'db init' "$T/calls" 2>/dev/null && break; /bin/sleep 0.1; done
    kill "-${s% *}" -- -"$pid"; rc=0; { wait "$pid" || rc=$?; } 2>/dev/null
    set +m
    is "signal ${s% *}: exit code" "${s#* }" "$rc"
    is "signal ${s% *}: how to go on, once" 1 "$(grep -cF 'Run `tecbase setup` to continue.' "$T/out" || true)"
done

# the questions (T-3): one at a time, in the order of D2, at a terminal; a summary; "N" changes nothing
Q_NAME="Business name ("; Q_OWNER="Owner's full name: "; Q_EMAIL="Owner's email ("; Q_DOMAIN="Domain of this Business"; Q_MODE="Choose 1 or 2"
Q_LOGO="Logo file"; Q_DEMO="Add demo data"; Q_TOKEN="Registry token"
answers() { printf '%s\n' "$@" > "$T/answers"; }
ask_run() { # ask_run <setup options...>: setup at a fake terminal with $T/answers as the keyboard; "<exit code>"
    local rc=0; TECBASE_TEST_TTY=1 bash "$TECBASE" setup "$@" < "$T/answers" > "$T/out" 2>&1 || rc=$?; echo "$rc"
}
order() { # each text in $T/out after the one before it (the prompts share a line: an answer from a pipe shows no newline): "ok"
    local rest text
    rest="$(cat "$T/out")"
    for text; do
        case "$rest" in *"$text"*) rest="${rest#*"$text"}" ;; *) echo "[$text] not after the text before it"; return ;; esac
    done
    echo ok
}
server; before="$(snapshot)"
answers "Kedai Ali" "Ali bin Abu" ali@example.com erp.example.com 1 "" n TOK-HIDDEN-42 N
is "questions, N: exit code" 1 "$(ask_run)"
is "questions: in the order of D2, then the summary" ok "$(order "$Q_NAME" "$Q_OWNER" "$Q_EMAIL" "$Q_DOMAIN" "1) public" "2) proxy" "$Q_MODE" "$Q_LOGO" "$Q_DEMO" "$Q_TOKEN" "Kedai Ali" "Ali bin Abu <ali@example.com>" "erp.example.com" "Set up now? [y/N]")"
has "questions, N: nothing changed" "Nothing changed." "$T/out"
is "questions, N: no file changed" "$before" "$(snapshot)"
is "questions, N: no docker call" "" "$(grep '^docker ' "$T/calls" 2>/dev/null || true)"
is "questions: the token is not on the screen" 0 "$(grep -c TOK-HIDDEN-42 "$T/out" || true)"
# on a real terminal (a pty) the answers show as they are typed, and the token does not
server
python3 - "$TECBASE" > "$T/out" 2>&1 <<'EOF' || is "a real terminal: each question came" yes no
import os, pty, sys, termios, time
pid, fd = pty.fork()
if pid == 0:
    os.execvp("bash", ["bash", sys.argv[1], "setup"])
seen = b""
for prompt, answer in ((b"invoices): ", b"Kedai Ali"), (b"full name: ", b"Ali"), (b"with it): ", b"ali@example.com"), (b"example.com: ", b"erp.example.com"),
                       (b"1 or 2: ", b"2"), (b"for none): ", b""), (b"[y/N]: ", b"n"), (b"you type): ", b"TOK-HIDDEN-42"), (b"now? [y/N] ", b"N")):
    part = b""
    while prompt not in part:
        data = os.read(fd, 1024)
        if not data:  # macOS; Linux raises OSError
            sys.exit(f"the output ended before {prompt}")
        part += data
    seen += part
    end = time.monotonic() + 5  # the prompt shows just before read -s turns the echo off: type after that, as a person does
    while b"TOK" in answer and termios.tcgetattr(fd)[3] & termios.ECHO and time.monotonic() < end:
        time.sleep(0.01)
    os.write(fd, answer + b"\n")
try:
    while data := os.read(fd, 1024):
        seen += data
except OSError:
    pass
os.waitpid(pid, 0)
sys.stdout.buffer.write(seen)
EOF
has "a real terminal: a typed answer shows" "with it): ali@example.com" "$T/out"
has "a real terminal: N stops" "Nothing changed." "$T/out"
is "a real terminal: the token does not show" 0 "$(grep -c TOK-HIDDEN-42 "$T/out" || true)"
# "y": setup goes on with the answers; the token reaches docker login by its input, never the screen, the log or a command line
server
answers "Kedai Ali" "Ali bin Abu" ali@example.com erp.example.com 2 "" y TOK-HIDDEN-42 y
is "questions, y: exit code" 0 "$(ask_run)"
has "questions, y: the mode" "MODE=proxy" "$O/settings"
has "questions, y: the name" "NAME=Kedai\ Ali" "$O/settings"
has "questions, y: demo data" "--with-demo" "$T/calls"
has "questions, y: docker login" "docker login ghcr.io -u Rex57 --password-stdin" "$T/calls"
for f in "$T/out" "$T/sys/var/log/tecbase.log" "$T/calls"; do is "the token: not in ${f##*/}" 0 "$(grep -c TOK-HIDDEN-42 "$f" || true)"; done
# an empty answer to a needed question asks again; the end of the input stops with no change
server; answers "" "Kedai Ali"
is "an empty answer, then the end of the input" 1 "$(ask_run)"
is "an empty answer: asked again" 2 "$(grep -oF "$Q_NAME" "$T/out" | wc -l | tr -d ' ')"
is "the end of the input: no change" "" "$(ls "$T/sys/opt" 2>/dev/null || true)"
# an option given on the command line is not asked
server; answers ali@example.com 1 "" n TOK-HIDDEN-42 N
ask_run --name "Kedai Ali" --owner-name "Ali" --domain erp.example.com > /dev/null
is "options given: their questions not asked" "" "$(grep -F -e "$Q_NAME" -e "$Q_OWNER" -e "$Q_DOMAIN" "$T/out" || true)"
is "options given: the others asked" ok "$(order "$Q_EMAIL" "$Q_MODE" "$Q_LOGO" "$Q_DEMO" "$Q_TOKEN" "Set up now?")"
server; answers "n"
is "every needed option given: no question" 0 "$(ask_run "${ALL[@]}")"
is "every needed option given: no summary" "" "$(grep 'Set up now' "$T/out" || true)"

# the domain check (public mode, before any change): tries with a wait line, then the A record to add
for dns in 198.51.100.7 ""; do
    server; before="$(snapshot)"
    is "domain at [$dns]: exit code" 1 "$(run env FAKE_DNS="$dns" bash "$TECBASE" setup "${ALL[@]}")"
    has "domain at [$dns]: the A record" "erp.example.com  A  203.0.113.10" "$T/out"
    is "domain at [$dns]: 3 tries" 3 "$(grep -c '^getent ' "$T/calls")"
    is "domain at [$dns]: 2 waits" 2 "$(grep -c '^sleep ' "$T/calls")"
    has "domain at [$dns]: a wait line" "Waiting for erp.example.com to point at 203.0.113.10" "$T/out"
    is "domain at [$dns]: no file changed" "$before" "$(snapshot)"
    is "domain at [$dns]: no docker call" "" "$(grep '^docker ' "$T/calls" || true)"
done
server; is "domain with two addresses, one of them this server" 0 "$(run env "FAKE_DNS=198.51.100.7
203.0.113.10" bash "$TECBASE" setup "${ALL[@]}")"
server; is "no public address" 1 "$(run env FAKE_IP= bash "$TECBASE" setup "${ALL[@]}")"
has "no public address: the line" "Cannot find this server's public address" "$T/out"
for m in public proxy test; do # CADDYFILES: a folder that keeps the Caddyfile of each mode, for `caddy validate` in the GitHub deploy job
    server; is "mode $m: domain checks" "0 $([ "$m" = public ] && echo 1 || echo 0)" "$(run bash "$TECBASE" setup "${ALL[@]}" --mode "$m") $(grep -c '^getent ' "$T/calls" || true)"
    [ -z "${CADDYFILES:-}" ] || cp "$O/Caddyfile" "$CADDYFILES/$m"
done

# a change of the mode: the new Caddyfile goes in, and Caddy and Odoo start again after it (they read their files at the start)
server; run bash "$TECBASE" setup "${ALL[@]}" > /dev/null; rm -f "$T/calls"
printf 'y\ny\n' > "$T/answers"
is "public to proxy: exit code" 0 "$(FAKE_DB_EXISTS=1 ask_run "${ALL[@]}" --mode proxy)"
has "public to proxy: the Caddyfile" "http://erp.example.com {" "$O/Caddyfile"
has "public to proxy: the settings" "MODE=proxy" "$O/settings"
is "public to proxy: stop, then start" "login pull 1.4.2 uid up-db stop pg-ready db-exists db-tables db-base install shell up health owner" "$(calls)"
# the last lines say what this server has, from its files and its database, not the new answers
new() { # new <answers...>: setup again at a terminal with another domain, mode, name and owner's email
    server; run bash "$TECBASE" setup "${ALL[@]}" > /dev/null; rm -f "$T/calls"; answers "$@"
    is "new answers, $*: exit code" 0 "$(FAKE_DB_EXISTS=1 ask_run "${ALL[@]}" --domain new.example.com --mode proxy --name "Kedai Abu" --owner-email abu@example.com)"
}
new n n
has "all kept: the address and the mode" "TecBase 1.4.2 is ready: https://erp.example.com (public mode)" "$T/out"
has "all kept: the files" "Kept from the last setup, as you answered: $O/settings $O/Caddyfile" "$T/out"
is "all kept: no new answer on the screen" "" "$(grep -E 'new.example.com|abu@example.com|proxy' "$T/out" || true)"
has "all kept: the old name goes to Odoo" "TB_NAME=Kedai Ali" "$T/calls"
new n y
has "the Caddyfile written: the address Caddy serves" "is ready: https://new.example.com (proxy mode)" "$T/out"
has "the Caddyfile written: the kept file" "as you answered: $O/settings" "$T/out"
new y y
has "a new email: the login the database has" "Owner login: ali@example.com" "$T/out"
is "nothing kept: no line for it" "" "$(grep 'Kept from' "$T/out" || true)"

# status (T-4): one line for each part, ok or a warning; exit 1 only when Odoo does not answer
line() { grep -E "^(ok|warning) +$1 " "$T/out" | tr -s ' '; }
server; is "status before setup" 1 "$(run bash "$TECBASE" status)"
has "status before setup: the line" "not set up" "$T/out"
run bash "$TECBASE" setup "${ALL[@]}" > /dev/null
has "compose: the backups folder of the server" "$T/sys/var/backups/tecbase:/var/lib/odoo/backups" "$O/compose.yaml"
is "the backups folder: root and Odoo only" "drwx------" "$(mode "$T/sys/var/backups/tecbase")"
has "the backups folder: Odoo can write" "chown 101 $T/sys/var/backups/tecbase" "$T/calls"
is "status: exit code" 0 "$(run bash "$TECBASE" status)"
is "status: the version" "ok Version TecBase 1.4.2" "$(line Version)"
is "status: Odoo" "ok Odoo answers" "$(line Odoo)"
is "status: the address" "ok Address https://erp.example.com (public mode)" "$(line Address)"
is "status: the certificate" "ok Certificate ends Mar 1 12:00:00 2027 GMT" "$(line Certificate)"
is "status: no backup" "warning Backup no backup yet" "$(line Backup)"
is "status: the disk" "ok Disk 50 GB free" "$(line Disk)"
is "status: no email server" "warning Email no outgoing email server: set one in Odoo's Settings" "$(line Email)"
is "status, Odoo stopped: exit code" 1 "$(run env FAKE_STOPPED=1 bash "$TECBASE" status)"
is "status, Odoo stopped: Odoo" "warning Odoo does not answer: see tecbase logs" "$(line Odoo)"
is "status, Odoo stopped: the version" "warning Version TecBase 1.4.2 (stopped)" "$(line Version)"
run env FAKE_CERT= FAKE_FREE_KB=5000000 FAKE_MAIL=1 bash "$TECBASE" status > /dev/null
is "status: no certificate" "warning Certificate none yet: see docker compose -f $O/compose.yaml logs caddy" "$(line Certificate)"
is "status: little disk" "warning Disk 4 GB free: an update needs 10 GB" "$(line Disk)"
is "status: an email server" "ok Email an outgoing email server is set" "$(line Email)"
run env FAKE_CERT_LEFT=500000 FAKE_DB_DOWN=1 bash "$TECBASE" status > /dev/null
is "status: a certificate near its end" "warning Certificate ends Mar 1 12:00:00 2027 GMT: its renewal is late" "$(line Certificate)"
is "status: no database" "warning Email unknown: the database does not answer" "$(line Email)"
B="$T/sys/var/backups/tecbase/tecbase"; mkdir -p "$B"
zip_file() { printf 'PK\003\004data PK\005\006\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0' > "$B/$1"; } # ends as a whole zip does
zip_file 2026_01_01_02_00_00.dump.zip; touch -t 202601010200 "$B/2026_01_01_02_00_00.dump.zip"
run bash "$TECBASE" status > /dev/null
is "status: an old backup" yes "$(line Backup | grep -qE '^warning Backup 2026_01_01_02_00_00.dump.zip, [0-9]+ hours old: no backup in the last 2 days$' && echo yes || line Backup)"
zip_file 2026_01_02_02_00_00.dump.zip; echo "note" > "$B/zzz.txt"
run bash "$TECBASE" status > /dev/null
is "status: the newest backup" "ok Backup 2026_01_02_02_00_00.dump.zip, 0 hours old" "$(line Backup)"
for half in '' 'PK half' 'PK\003\004 a dump that stopped here, with PK in its last bytes'; do # empty, short, long
    printf "$half" > "$B/2026_01_03_02_00_00.dump.zip"
    run bash "$TECBASE" status > /dev/null
    is "status: a broken newest backup [$half]" "warning Backup 2026_01_03_02_00_00.dump.zip is not whole: a backup runs now, or it failed" "$(line Backup)"
done
server; run bash "$TECBASE" setup "${ALL[@]}" --mode proxy > /dev/null
run env FAKE_CERT= bash "$TECBASE" status > /dev/null
is "status, proxy mode: the certificate" "ok Certificate the proxy in front of this server has it" "$(line Certificate)"

# backup (T-5): one whole zip in the daily backup's form, with the version and the architecture beside it
python3 - "$T" <<'EOF'
import json, os, sys, zipfile
def make(name, files):
    with zipfile.ZipFile(f"{sys.argv[1]}/{name}.zip", "w", zipfile.ZIP_DEFLATED if name == "big" else zipfile.ZIP_STORED) as z:
        for f, text in files.items():
            z.writestr(f, text)
sql = {"dump.sql": "select 1;" * 99}
def manifest(odoo="20.0-20261203", **modules):
    return {"manifest.json": json.dumps({"version": odoo, "modules": {"base": "20.0.1.3", **modules}})}
make("good", {**sql, **manifest(tecbase="20.0.1.9.0")})
make("other", {**sql, **manifest()})
make("nosql", manifest(tecbase="20.0.1.9.0"))
make("newmodule", {**sql, **manifest(tecbase="20.0.1.10.0")}) # 10 is after 9
make("newodoo", {**sql, **manifest(odoo="20.0-20270105", tecbase="20.0.1.9.0")})
make("big", {"dump.sql": bytes(360 << 20), **manifest(tecbase="20.0.1.9.0")}) # 360 MB unpacked, small as a file
# the image of this server: its Odoo and its modules
os.makedirs(f"{sys.argv[1]}/image/odoo"); os.makedirs(f"{sys.argv[1]}/image/tecbase")
open(f"{sys.argv[1]}/image/odoo/release.py", "w").write('version = "20.0-20261203"\n')
open(f"{sys.argv[1]}/image/tecbase/__manifest__.py", "w").write('{"name": "TecBase", "version": "20.0.1.9.0"}\n')
make("photos", {"a.jpg": "x"})
good = open(f"{sys.argv[1]}/good.zip", "rb").read()
open(f"{sys.argv[1]}/changed.zip", "wb").write(good.replace(b"select 1;", b"select 2;", 1)) # damaged on the way: its checksum is wrong
EOF
head -c 300 "$T/good.zip" > "$T/cut.zip"; echo "not a zip" > "$T/text.zip"; : > "$T/empty.zip"
BK="$T/sys/var/backups/tecbase"
backups() { ls "$BK" | grep -v '^tecbase$' || true; }
server; is "backup before setup" 1 "$(run bash "$TECBASE" backup)"; has "backup before setup: the line" "not set up" "$T/out"
run bash "$TECBASE" setup "${ALL[@]}" > /dev/null; rm -f "$T/calls"
is "backup: exit code" 0 "$(run bash "$TECBASE" backup)"
zip="$(backups | grep 'zip$' || true)"
is "backup: the daily backup's name form" yes "$([[ "$zip" =~ ^[0-9]{4}(_[0-9]{2}){5}\.dump\.zip$ ]] && echo yes || echo "[$zip]")"
is "backup: the zip and its info file, nothing else" "$zip $zip.info" "$(backups | paste -sd' ' -)"
is "backup: the version and the architecture" "VERSION=1.4.2 ARCHITECTURE=$(uname -m)" "$(paste -sd' ' "$BK/$zip.info")"
has "backup: says where" "$BK/$zip" "$T/out"
is "backup: Odoo runs on" "" "$(grep -E ' (stop|down|restart) ' "$T/calls" || true)"
mkdir -p "$BK/tecbase"; cp "$T/good.zip" "$BK/tecbase/2026_01_01_02_00_00.dump.zip"; cp "$T/good.zip" "$BK/my copy.dump.zip"
run bash "$TECBASE" status > /dev/null
is "status: the operator's backup is the newest" "ok Backup $zip, 0 hours old" "$(line Backup)"
cp "$T/good.zip" "$BK/tecbase/2099_01_01_02_00_00.dump.zip"; run bash "$TECBASE" status > /dev/null
is "status: the daily backup is the newest" "ok Backup 2099_01_01_02_00_00.dump.zip, 0 hours old" "$(line Backup)"
for at in "db dump" "--entrypoint python3"; do
    server; run bash "$TECBASE" setup "${ALL[@]}" > /dev/null
    is "a backup that fails at [$at]: exit code" 1 "$(run env FAKE_FAIL_AT="$at" bash "$TECBASE" backup)"
    has "a backup that fails at [$at]: the line" "The backup failed" "$T/out"
    is "a backup that fails at [$at]: no file stays" "" "$(backups)"
done
is "backup with an argument" 2 "$(run bash "$TECBASE" backup x)"

# restore (T-5): the steps in order; the old database stays, under another name, until the restored one answers
data() { mkdir -p "$T/fs/$1"; : > "$T/fs/$1/$2"; } # data <database> <file>: its files
in_place() { ls "$T/fs/tecbase" | paste -sd' ' -; } # the files of the database tecbase
restore() { # restore <answer> <file> [<env>...]: "<exit code>"
    local rc=0 a="$1" f="$2"; shift 2; rm -f "$T/calls"
    echo "$a" | env TECBASE_TEST_TTY=1 "$@" bash "$TECBASE" restore "$f" > "$T/out" 2>&1 || rc=$?; echo "$rc"
}
rcalls() { # the docker calls of a restore that change something, one word each, in order
    { grep '^docker ' "$T/calls" 2>/dev/null || true; } | while IFS= read -r line; do
        case "$line" in
            *" stop caddy odoo") echo stop ;; *"drop database if exists tecbase_new "*) echo drop-new ;; *"drop database "*"tecbase_old with"*) echo drop-old ;;
            *"rename to tecbase_old"*) echo swap ;; *"tecbase_old rename to tecbase"*) echo swap-back ;; *" tecbase-restore "*"/tmp/backup.zip:ro"*) echo load ;;
            *"-u base"*) echo update ;; *"up -d") echo up ;; *"/web/login") echo login ;;
        esac
    done | paste -sd' ' -
}
server; is "restore before setup" 1 "$(restore y "$T/good.zip")"; has "restore before setup: the line" "not set up" "$T/out"
run bash "$TECBASE" setup "${ALL[@]}" > /dev/null
cp "$T/good.zip" "$T/b 1.zip"; echo "VERSION=1.4.2" > "$T/b 1.zip.info"
files_now() { snapshot | grep -v tecbase.log; }
data tecbase before
before="$(files_now)"
for a in N "" yes; do
    is "restore, answer [$a]: exit code" 1 "$(restore "$a" "$T/b 1.zip")"
    has "restore, answer [$a]: nothing changed" "Nothing changed." "$T/out"
    is "restore, answer [$a]: no change call" "" "$(rcalls)"
done
has "restore: names the Business" "Kedai Ali (https://erp.example.com)" "$T/out"
has "restore: names the backup" "$T/b 1.zip" "$T/out"
is "restore, no terminal" 1 "$(run bash "$TECBASE" restore "$T/b 1.zip")"
for f in text empty cut changed other nosql photos none; do
    is "restore of $f.zip: exit code" 1 "$(restore y "$T/$f.zip")"
    has "restore of $f.zip: nothing changed" "Nothing changed." "$T/out"
    is "restore of $f.zip: Odoo not stopped" "" "$(rcalls)"
done
has "restore of no file: says it" "There is no file $T/none.zip" "$T/out"
is "restore of a folder" 1 "$(restore y "$T/sys")"; has "restore of a folder: says it" "There is no file" "$T/out"
is "restore refused: the server's files" "$before" "$(files_now)"
for args in "" "a b"; do is "restore $args" 2 "$(run bash "$TECBASE" restore $args)"; has "restore $args: the usage" "Usage: tecbase restore <file>" "$T/out"; done
is "restore, y: exit code" 0 "$(restore y "$T/b 1.zip")"
is "restore, y: the calls in order" "login drop-old stop drop-new drop-old load swap up login drop-old" "$(rcalls)"
has "restore, y: says so" "Restored" "$T/out"
is "restore, y: the files" "restored" "$(in_place)"
is "restore, y: no other database's files stay" "tecbase" "$(ls "$T/fs")"
is "restore with a relative name" 0 "$(cd "$T" && restore y "b 1.zip")"
has "restore with a relative name: the mount" "$T/b 1.zip:/tmp/backup.zip:ro" "$T/calls"
# a backup of another version, or of no known one (the daily backup), gets its modules updated before it goes in place
is "restore of a daily backup" 0 "$(restore y "$T/good.zip")"
is "restore of a daily backup: update, then swap" "login drop-old stop drop-new drop-old load update swap up login drop-old" "$(rcalls)"
echo "VERSION=1.3.0" > "$T/good.zip.info"; restore y "$T/good.zip" > /dev/null; rm "$T/good.zip.info"
has "restore of another version: says it" "TecBase 1.3.0" "$T/out"
is "restore of another version: update" 1 "$(grep -c -- '-d tecbase_new -u base' "$T/calls")"
# a failure at each step: the old database is back, Odoo starts, and the line says so
fails() { # fails <what> <the calls after the stop> <env...>
    local what="$1" want="$2"; shift 2
    rm -rf "$T/fs"; data tecbase before
    is "$what: exit code" 1 "$(restore y "$T/good.zip" "$@")"
    is "$what: the files of before" "before" "$(in_place)"
    has "$what: the old data is back" "The data from before the restore is back" "$T/out"
    is "$what: the calls" "login drop-old stop $want" "$(rcalls)"
    is "$what: not restored" "" "$(grep '^Restored' "$T/out" || true)"
}
fails "the load fails" "drop-new drop-old load stop up login drop-new" FAKE_FAIL_AT="name tecbase-restore"
fails "the update fails" "drop-new drop-old load update stop up login drop-new" FAKE_FAIL_AT="-u base"
fails "the swap of the databases fails" "drop-new drop-old load update swap stop swap-back up login drop-new" FAKE_FAIL_AT="rename to tecbase_old"
fails "the move of the files fails" "drop-new drop-old load update swap stop swap-back up login drop-new" FAKE_FAIL_AT="mkdir -p tecbase "
fails "a stop between the databases and the files" "drop-new drop-old load update swap stop swap-back up login drop-new" TECBASE_TEST_FAIL=swap
# the restored Odoo is up, but its login page fails
is "no login page: exit code" 1 "$(restore y "$T/good.zip" FAKE_NO_LOGIN=1)"
is "no login page: the old database goes back" "login stop drop-new drop-old load update swap up login stop swap-back up login" "$(rcalls)"
has "no login page: what to run" "tecbase restore $T/good.zip" "$T/out"
is "no login page: the old data is not said to answer" "" "$(grep 'is back and' "$T/out" || true)"
# an earlier restore was cut after the swap (a power loss): the old database goes back first, unless the restored one answers
cut() { # cut <the folder of the old files> [<that of the restored ones>]: the state after a cut at that point of the swap
    rm -rf "$T/fs"; : > "$T/old"; : > "$T/stopped"; data "$1" before; [ -z "${2:-}" ] || data "$2" restored
}
for at in "tecbase tecbase_new" "tecbase_old tecbase_new" "tecbase_old tecbase"; do
    cut $at; is "a restore cut at [$at], run again" 0 "$(restore y "$T/b 1.zip")"
    is "a restore cut at [$at], run again: the old one back first" "stop swap-back drop-new drop-old load swap up login drop-old" "$(rcalls)"
    is "a restore cut at [$at], run again: the files" "restored" "$(in_place)"
    cut $at; is "a restore cut at [$at], then a load that fails" 1 "$(restore y "$T/b 1.zip" FAKE_FAIL_AT="--name tecbase-restore")"
    is "a restore cut at [$at], then a load that fails: the files of before" "before" "$(in_place)"
done
# the server started by itself (restart: always) between the databases and the files: it answers, but with mixed data
cut tecbase tecbase_new; rm "$T/stopped"; restore y "$T/b 1.zip" FAKE_FAIL_AT="--name tecbase-restore" > /dev/null
is "a cut restore whose files did not move, Odoo up: the old one back" "login stop swap-back drop-new drop-old load stop up login drop-new" "$(rcalls)"
cut tecbase_old tecbase; rm "$T/stopped"; is "a restore cut after its health check, run again" 0 "$(restore y "$T/b 1.zip")"
is "a restore cut after its health check: the data in use stays" "login drop-old stop drop-new drop-old load swap up login drop-old" "$(rcalls)"
# a backup from a newer TecBase: no change, and what to do
newer() { # newer <what> <file> <text>
    is "$1: exit code" 1 "$(restore y "$2")"; has "$1: the line" "$3" "$T/out"; has "$1: what to do" "Update first: tecbase update" "$T/out"
    is "$1: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"; is "$1: Odoo not stopped" "" "$(rcalls)"
}
rm -rf "$T/fs"; data tecbase before
for v in 1.4.3 1.10.0 2.0.0; do
    echo "VERSION=$v" > "$T/good.zip.info"; newer "a backup of TecBase $v" "$T/good.zip" "TecBase $v"
done
rm "$T/good.zip.info"
newer "no .info, a newer module" "$T/newmodule.zip" "newer than this server's TecBase 1.4.2"
newer "no .info, a newer Odoo" "$T/newodoo.zip" "newer than this server's TecBase 1.4.2"
for v in "" "VERSION=" "VERSION=new" "VERSION=1.9"; do # no version that can be compared
    echo "$v" > "$T/good.zip.info"; is "an .info with [$v]" 1 "$(restore N "$T/good.zip")"
    has "an .info with [$v]: the question" "made with an unknown TecBase version" "$T/out"
done
rm "$T/good.zip.info"; restore N "$T/good.zip" > /dev/null; has "no .info: the question" "made with an unknown TecBase version" "$T/out"
# the disk: 3 times the unpacked backup, and 1 GB
for c in "good 1500000 2 1" "big 2500000 3 2"; do
    set -- $c
    is "restore of $1.zip, little disk: exit code" 1 "$(restore y "$T/$1.zip" FAKE_FREE_KB="$2")"
    has "restore of $1.zip, little disk: the numbers" "needs $3 GB of free disk on /; this server has $4 GB" "$T/out"
    is "restore of $1.zip, little disk: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"
    is "restore of $1.zip, little disk: Odoo not stopped" "" "$(rcalls)"
done
is "restore of big.zip, enough disk" 0 "$(restore y "$T/big.zip" FAKE_FREE_KB=3200000)"
# a cut restore fills the disk itself: the old data goes back first, then the disk is checked
cut tecbase_old tecbase
is "a cut restore, little disk" 1 "$(restore y "$T/b 1.zip" FAKE_FREE_KB=1500000)"
has "a cut restore, little disk: the numbers" "needs 2 GB of free disk" "$T/out"
has "a cut restore, little disk: the old data is back" "The data from before the restore is back" "$T/out"
is "a cut restore, little disk: the calls" "stop swap-back drop-new drop-old stop up login drop-new" "$(rcalls)"
is "a cut restore, little disk: the files" "before" "$(in_place)"

# a signal during the load, to the process group
for s in "INT 130" "TERM 143" "HUP 129"; do
    rm -rf "$T/calls" "$T/fs"; data tecbase before; echo y > "$T/answers"
    set -m
    TECBASE_TEST_TTY=1 FAKE_SLEEP_AT="--name tecbase-restore" bash "$TECBASE" restore "$T/b 1.zip" > "$T/out" 2>&1 < "$T/answers" &
    pid=$!; set +m
    for _ in $(seq 100); do grep -q -- "--name tecbase-restore" "$T/calls" 2>/dev/null && break; /bin/sleep 0.1; done
    kill -"${s% *}" -- "-$pid"; rc=0; wait "$pid" 2>/dev/null || rc=$?
    is "restore, signal ${s% *}: exit code" "${s#* }" "$rc"
    is "restore, signal ${s% *}: the old data is back, once" 1 "$(grep -c 'The data from before the restore is back' "$T/out" || true)"
    is "restore, signal ${s% *}: Odoo starts again" "login drop-old stop drop-new drop-old load stop up login drop-new" "$(rcalls)"
done

# one command at a time changes the server; status and logs are free; the lock goes with its process, also after a kill -9
for first in setup backup restore; do
    rm -rf "$T/calls" "$T/old" "$T/stopped" "$T/fs"; data tecbase before; echo y > "$T/answers"
    case "$first" in setup) at="pull ghcr" args=("${ALL[@]}") ;; backup) at="db dump" args=() ;; *) at="--name tecbase-restore" args=("$T/b 1.zip") ;; esac
    set -m
    TECBASE_TEST_TTY=1 FAKE_DB_EXISTS=1 FAKE_SLEEP_AT="$at" bash "$TECBASE" "$first" ${args[@]+"${args[@]}"} > "$T/first" 2>&1 < "$T/answers" &
    pid=$!; set +m
    for _ in $(seq 100); do grep -q -- "$at" "$T/calls" 2>/dev/null && break; /bin/sleep 0.1; done
    for second in setup backup "restore x"; do
        is "$second while $first runs" 1 "$(run bash "$TECBASE" $second)"
        has "$second while $first runs: names it" "tecbase $first is running" "$T/out"
        is "$second while $first runs: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"
    done
    for free in status logs help; do run bash "$TECBASE" "$free" > /dev/null; is "$free while $first runs" "" "$(grep 'is running' "$T/out" || true)"; done
    kill -KILL -- "-$pid"; wait "$pid" 2>/dev/null || true
    is "after a kill -9 of $first: the lock is free" 0 "$(run bash "$TECBASE" backup)"
done

# logs: Odoo's latest lines, 100 or the number given
rm -f "$T/calls"; is "logs" 0 "$(run bash "$TECBASE" logs)"
has "logs: Odoo's lines" "odoo log line" "$T/out"
has "logs: 100 lines" "logs --no-log-prefix --tail 100 odoo" "$T/calls"
run bash "$TECBASE" logs --lines 500 > /dev/null; has "logs --lines 500" "--tail 500 odoo" "$T/calls"
for bad in "--lines" "--lines x" "--lines -5" "500"; do is "logs $bad" 2 "$(run bash "$TECBASE" logs $bad)"; done
for c in status logs backup "restore x"; do is "$c, not root" 1 "$(run env FAKE_UID=1000 bash "$TECBASE" $c)"; has "$c, not root: the line" "must run as root" "$T/out"; done

# TECBASE_TEST_LOCAL_IMAGE (the GitHub deploy job): proxy mode with the image of this server, no token, no registry
server; is "proxy mode with a local image" 0 "$(run env TECBASE_TEST_LOCAL_IMAGE=1 bash "$TECBASE" setup --name X --owner-name Y --owner-email a@b.c --domain d.e --mode proxy)"
is "proxy mode with a local image: no registry" "" "$(grep -E '^docker (login|pull) ' "$T/calls" || true)"

[ "$fail" = 0 ] && echo "tecbase check: ok"
exit "$fail"
