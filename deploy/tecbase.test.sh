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
fake docker '[ -z "${FAKE_DOCKER_DOWN:-}" ] || exit 1
try() { [ -z "${FAKE_TRY:-}" ] || /bin/sleep "$FAKE_TRY"; } # FAKE_TRY: each look at Odoo takes so many seconds
case "$*" in *"${FAKE_DEAD_AT:-none}"*) exit 1 ;; esac # FAKE_DEAD_AT: the call with this text does nothing; FAKE_FAIL_AT: it fails after its work
case "$*" in
  login*) cat > "'"$T"'/token.in" # as docker does: with no reader, the pipe ends setup with 141 now and then
      [ "$(grep -c "^docker login" "'"$T"'/calls")" -gt "${FAKE_REFUSED:-0}" ] || { printf "Trying\n%s\n" "${FAKE_LOGIN_SAYS:-Error response from daemon: denied: denied}" >&2; exit 1; } ;; # FAKE_REFUSED: the first logins fail
  *"image inspect"*":latest") printf "PATH=/usr/bin\nTECBASE_VERSION=%s\n" "${FAKE_LATEST:-1.4.2}" ;;
  *"image inspect"*) printf "PATH=/usr/bin\nTECBASE_VERSION=%s\n" "${FAKE_TAG_VERSION-${5##*:}}" ;;
  *"image ls -q --filter dangling=true"*) printf "%s\n" ${FAKE_NO_NAME-} ;;
  *"image ls"*) printf "%s\n" ${FAKE_TAGS-} ;;
  "pull caddy:2") [ -z "${FAKE_NO_CADDY:-}" ] || { echo "toomanyrequests" >&2; exit 1; } ;;
  pull*) [ -z "${FAKE_PULL:-}" ] || { printf "Pulling\n%s\n" "$FAKE_PULL" >&2; exit 1; } ;;
  *pg_database_size*) echo "${FAKE_SIZE-1000}" ;;
  *"du -sb"*) echo "${FAKE_FILES-1000}" ;;
  *"select state from ir_module_module where name = "*hr_holidays*) echo "${FAKE_STATE-uninstalled}" ;;
  *"to install"*) echo "${FAKE_PENDING:-0}" ;;
  # an update or install: the new version (compose.next.yaml) changes the second copy, then answers with it
  *compose.next.yaml*"-d tecbase_new "*" --stop-after-init") case "$*" in *" -i "*) m=installed ;; *) m=updated ;; esac
      mv "'"$T"'/fs/tecbase_new/restored" "'"$T"'/fs/tecbase_new/$m" && printf $m > "'"$T"'/dbs/tecbase_new" ;;
  *compose.next.yaml*" run -d "*"--name tecbase-restore"*) [ -z "${FAKE_NEW_DEAD:-}" ] && : > "'"$T"'/trying" ;;
  "exec tecbase-restore "*) [ -e "'"$T"'/trying" ] || exit 1; case "$*" in *python3*) try; [ "$(grep -c "exec tecbase-restore python3" "'"$T"'/calls")" -gt "${FAKE_NEW_SLOW:-0}" ] && [ -z "${FAKE_NEW_BROKEN:-}" ] || exit 1 ;; esac ;; # FAKE_NEW_SLOW: the first tries get no answer
  "logs tecbase-restore") echo "the log of the new version" ;;
  *"--entrypoint id"*) echo 101 ;;
  "run --rm --entrypoint cat "*" /usr/local/share/tecbase/tecbase.sh") cat "'"$T"'/command" || exit 1 ;; # the command in the image
  *"datname = "?tecbase?) echo "${FAKE_DB_EXISTS:-0}" ;;
  *" -d postgres -tAc "*) [ ! -e "'"$T"'/db-down" ] || exit 1; for a; do :; done; python3 "'"$T"'/pg.py" "$a" || exit 1 ;; # the databases: a file each in $T/dbs, which says whose data it holds
  *"from res_company"*) [ -z "${FAKE_DB_DOWN:-}" ] || exit 1; echo "${FAKE_COMPANY-Kedai Ali}" ;;
  *"db dump"*) [ ! -e "'"$T"'/dumping" ] || exit 1; for a; do f="$a"; done; echo "${f##*/}" > "'"$T"'/dumping"; cp "'"$T"'/good.zip" "'"$T"'/sys/var/backups/tecbase/${f##*/}" ;; # dumping: its container, until its end
  "rm -f tecbase-backup") [ ! -e "'"$T"'/dumping" ] || { cp "'"$T"'/good.zip" "'"$T"'/sys/var/backups/tecbase/$(cat "'"$T"'/dumping")"; rm "'"$T"'/dumping"; } ;; # it wrote on until now
  "rm -f tecbase-restore") rm -f "'"$T"'/loading" "'"$T"'/trying" ;;
  *"--name tecbase-restore"*) [ ! -e "'"$T"'/loading" ] && [ ! -e "'"$T"'/dbs/tecbase_new" ] && mkdir -p "'"$T"'/fs" && mkdir "'"$T"'/fs/tecbase_new" || exit 1 # a name in use
      : > "'"$T"'/fs/tecbase_new/restored"; printf restored > "'"$T"'/dbs/tecbase_new" ;;
  *"cd /var/lib/odoo/filestore"*) for a; do :; done; mkdir -p "'"$T"'/fs"; sh -c "$(printf %s "$a" | sed "s|/var/lib/odoo/filestore|\"'"$T"'/fs\"|")" || exit 1 ;; # the files, for real
  *" stop caddy odoo") : > "'"$T"'/stopped" ;;
  *" up -d") rm -f "'"$T"'/stopped"; [ ! -e "'"$T"'/dbs/tecbase" ] || echo "$(cat "'"$T"'/dbs/tecbase")/$(ls "'"$T"'/fs/tecbase")" >> "'"$T"'/served"
      echo "$(cat "'"$T"'/dbs/tecbase" 2> /dev/null) $(sed -n "s|^    image: ghcr.io/rex57/tecbase:||p" "'"$T"'/sys/opt/tecbase/compose.yaml")" >> "'"$T"'/versions" ;;
  *"--entrypoint python3"*) python3 "'"$T"'/run.py" "$@" || exit 1 ;; # the code itself, on the files of $T
  *datname*) echo "${FAKE_DB_EXISTS:-0}" ;;
  *to_regclass*) echo t ;;
  *"exec -T caddy "*http://odoo:8069/web/login) [ -z "${FAKE_NO_LOGIN:-}" ] && [ "$(cat "'"$T"'/dbs/tecbase" 2> /dev/null)" != "${FAKE_BROKEN:-none}" ] || exit 1 ;;
  *pg_isready*) cat > /dev/null; [ ! -e "'"$T"'/db-down" ] || { grep -q " up -d db" "'"$T"'/calls" && [ "$(grep -c pg_isready "'"$T"'/calls")" -gt 2 ] && rm "'"$T"'/db-down"; } || exit 1 ;; # db-down: PostgreSQL is stopped; once started, it answers at the third try
  *"exec -T caddy "*http://odoo:8069/web/health) cat > /dev/null; try; [ "$(grep -c web/health "'"$T"'/calls")" -gt "${FAKE_SLOW:-0}" ] || exit 1 # FAKE_SLOW: the first tries get no answer
      [ -z "${FAKE_UNREACHABLE:-}${FAKE_STOPPED:-}" ] && [ ! -e "'"$T"'/stopped" ] || exit 1 ;;
  *printenv*) [ -z "${FAKE_STOPPED:-}" ] || exit 1; sed -n "s|^    image: ghcr.io/rex57/tecbase:||p" "'"$T"'/sys/opt/tecbase/compose.yaml" ;;
  *ir_mail_server*) [ -z "${FAKE_DB_DOWN:-}" ] || exit 1; echo "${FAKE_MAIL:-0}" ;;
  *" logs "*) echo "odoo log line" ;;
  *user_admin*) echo "${FAKE_LOGIN:-ali@example.com}" ;;
  *"name = '"'"'base'"'"'"*) echo "${FAKE_BASE-installed}" ;;
  *" shell "*) cat > "'"$T"'/shell.py" ;;
esac
case "$*" in *"${FAKE_SLEEP_AT:-none}"*) python3 -c "import signal, time; signal.signal(signal.SIGINT, signal.SIG_DFL); time.sleep(3)" || exit 1 ;; esac # docker heeds a Ctrl-C that our shell ignores
case "$*" in *"${FAKE_FAIL_AT:-none}"*) exit "${FAKE_FAIL_CODE:-1}" ;; *"db dump"*) [ "$(grep -c "db dump" "'"$T"'/calls")" -gt "${FAKE_DUMP_FAILS:-0}" ] || exit 1 ;; esac # FAKE_DUMP_FAILS: the first dumps fail
[ -z "${FAKE_KILL_AT:-}" ] || case "#$(grep -c "^docker " "'"$T"'/calls")# $*" in *"$FAKE_KILL_AT"*) while [ ! -s "'"$T"'/pid" ]; do /bin/sleep 0.01; done; kill -s KILL -- "-$(cat "'"$T"'/pid")"; kill -s KILL 0 ;; esac # also when docker runs in a session of its own
case "$*" in *"db dump"*) rm -f "'"$T"'/dumping" ;; esac' # FAKE_KILL_AT: a power loss after that call: the whole process group ends
cat > "$T/pg.py" <<'EOF'
import os, re, sys
root = os.path.dirname(os.path.abspath(__file__)) + "/dbs"
os.makedirs(root, exist_ok=True)
dbs = {d: open(f"{root}/{d}").read() for d in os.listdir(root)}
alone = False  # no other connection is open
for s in (" ".join(s.split()) for s in sys.argv[1].split(";")):
    if m := re.fullmatch(r"alter database (\w+) rename to (\w+)", s):
        if not alone or m[1] not in dbs or m[2] in dbs:
            sys.exit(f"cannot run: {s}")  # one transaction: nothing is written
        dbs[m[2]] = dbs.pop(m[1])
    elif m := re.fullmatch(r"drop database (if exists )?(\w+) with \(force\)", s):
        if not m[1] and m[2] not in dbs:
            sys.exit(f"cannot run: {s}")
        if m[2] != "tecbase_new" or not os.path.exists(f"{root}/../loading"):  # a load that still runs makes it again
            dbs.pop(m[2], None)
    elif s.startswith("select pg_terminate_backend(pid) "):
        alone = True
    elif m := re.fullmatch(r"select count\(\*\) from pg_database where datname = '(\w+)' and datconnlimit <> -2", s):
        print(int(dbs.get(m[1], "-2") != "-2"))  # a database that holds "-2": its drop was cut
    elif m := re.fullmatch(r"select count\(\*\) from pg_database where datname in \('(\w+)', '(\w+)'\)", s):
        print(sum(d in dbs for d in m.groups()))
    elif m := re.fullmatch(r"select datname from pg_database where datname in \('(\w+)', '(\w+)'\)", s):
        print("\n".join(d for d in m.groups() if d in dbs))
    elif m := re.fullmatch(r"select datname from pg_database where datname ~ '(.*)'", s):
        print("\n".join(sorted(d for d in dbs if re.search(m[1], d))))
    else:
        sys.exit(f"an unknown statement: {s}")
for d in os.listdir(root):
    os.remove(f"{root}/{d}")
for d, data in dbs.items():
    open(f"{root}/{d}", "w").write(data)
EOF
cat > "$T/run.py" <<'EOF'
import os, subprocess, sys
T, args = os.path.dirname(os.path.abspath(__file__)), sys.argv[1:]
zips = [a[:-len(":/tmp/backup.zip:ro")] for a in args if a.endswith(":/tmp/backup.zip:ro")] or [""]
code = args[args.index("-c") + 1]
for a, b in (("/tmp/backup.zip", zips[0]), ("/mnt/extra-addons", f"{T}/image"), ("/var/lib/odoo/filestore", f"{T}/fs"), ("/var/lib/odoo/backups", f"{T}/sys/var/backups/tecbase")):
    code = code.replace(a, b)
sys.exit(subprocess.run([sys.executable, "-c", code, *args[args.index("-c") + 2:]], env={**os.environ, "PYTHONPATH": f"{T}/image"}).returncode)
EOF
# setsid: the real one; the Mac has none
command -v setsid > /dev/null || { printf '#!/bin/sh\nshift; exec python3 -c "import subprocess, sys; sys.exit(subprocess.run(sys.argv[1:], start_new_session=True).returncode)" "$@"\n' > "$T/bin/setsid"; chmod +x "$T/bin/setsid"; }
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
fake sync 'case "$*" in "${FAKE_KILL_SYNC:-none}") while [ ! -s "'"$T"'/pid" ]; do /bin/sleep 0.01; done; kill -s KILL -- "-$(cat "'"$T"'/pid")" ;; esac' # FAKE_KILL_SYNC: a power loss at the sync of that file
# getent: the domain's A records (FAKE_DNS, empty: none); sleep: no wait
fake getent '[ -z "${FAKE_DNS-203.0.113.10}" ] || echo "${FAKE_DNS-203.0.113.10}  STREAM $3"'
fake sleep 'exit 0'
# flock: the real one; the Mac has none, so there the same kernel lock by Python on the same open file
command -v flock > /dev/null || { printf '#!/bin/sh\nexec python3 -c "import fcntl; fcntl.flock(9, fcntl.LOCK_EX | fcntl.LOCK_NB)" 2> /dev/null\n' > "$T/bin/flock"; chmod +x "$T/bin/flock"; }
fake ss 'case "$*" in *p*) printf "%s\n" "${FAKE_LISTEN:-}" ;; *) printf "%s\n" "${FAKE_LISTEN:-}" | sed "s/ users:.*//" ;; esac' # with -p, root sees the programs
# curl: this server's public address (FAKE_IP), or the installer's download: a copy of the file of this checkout that the address names
fake curl 'case "$*" in *api.ipify.org*) echo "${FAKE_IP-203.0.113.10}"; exit 0 ;; esac; for a; do case "$a" in http*) f="$a" ;; esac; done; o=""; prev=""; for a; do [ "$prev" = -o ] && o="$a"; prev="$a"; done; case "${FAKE_HALF:-}" in
  cut) head -c 5000 "'"$ROOT"'/deploy/${f##*/}" > "$o"; exit 18 ;; text) head -c 5000 "'"$ROOT"'/deploy/${f##*/}" > "$o" ;; empty) : > "$o" ;; none) exit 22 ;; *) cp "'"$ROOT"'/deploy/${f##*/}" "$o" ;;
esac' # FAKE_HALF: the download ends half way, with curl's error or without it; an empty file; none
export PATH="$T/bin:$PATH"
export TECBASE_SYSROOT="$T/sys"

server() { # server [<os id> <version> <memory kB> <swap kB>]: a fresh server under $T/sys
    rm -rf "$T/sys" "$T/calls" "$T/dbs" "$T/stopped" "$T/fs" "$T/loading" "$T/trying" "$T/dumping"; mkdir -p "$T/sys/etc" "$T/sys/proc" "$T/sys/usr/local/bin"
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
    is "$what: no change call" "" "$(grep -vE '^(id|df|ss) ' "$T/calls" 2>/dev/null | grep -v '^docker info$' || true)"
}
server; check_fails "not root" "tecbase must run as root" FAKE_UID=1000
for os in "debian 12" "debian 24.04" "ubuntu 22.04" "ubuntu 25.10" "ubuntu 26.10" "ubuntu 24.04.1" "ubuntu 2604"; do server $os; check_fails "$os" "TecBase needs Ubuntu 24.04 or 26.04; this server runs X." X=1; done
server; check_fails "14 GB of free disk" "TecBase needs 15 GB of free disk on /; this server has 14 GB." FAKE_FREE_KB=15728639
server; is "15 GB of free disk" 0 "$(run env FAKE_FREE_KB=15728640 bash "$TECBASE" setup "${ALL[@]}")"; has "15 GB of free disk: ready" "TecBase 1.4.2 is ready" "$T/out"
is "setup again, 5 GB of free disk" 0 "$(run env FAKE_DB_EXISTS=1 FAKE_FREE_KB=5242880 bash "$TECBASE" setup "${ALL[@]}")" # the bound of an update: the images are there
is "setup again, 4 GB of free disk" 1 "$(run env FAKE_DB_EXISTS=1 FAKE_FREE_KB=5242879 bash "$TECBASE" setup "${ALL[@]}")"; has "setup again, 4 GB of free disk: the line" "TecBase needs 5 GB of free disk on /; this server has 4 GB." "$T/out"
server; check_fails "port 80 in use" "Port 80 is in use; ss names no program: stop the program that uses it (sudo ss -ltnp 'sport = :80' shows it)." "FAKE_LISTEN=LISTEN 0 4096 0.0.0.0:80 0.0.0.0:*"
server; check_fails "port 443 in use" "Port 443 is in use; ss names no program: stop" "FAKE_LISTEN=LISTEN 0 4096 [::]:443 [::]:*"
# the line names each program that holds the port, once, with its process number, and no program of another port (F15)
server; check_fails "port 443 in use by two programs" "Port 443 is in use by nginx (process 812), my proxy (process 97): stop the program that uses it (sudo ss -ltnp 'sport = :443' shows it)." 'FAKE_LISTEN=LISTEN 0 128 0.0.0.0:22 0.0.0.0:* users:(("sshd",pid=700,fd=3))
LISTEN 0 511 0.0.0.0:443 0.0.0.0:* users:(("nginx",pid=812,fd=6),("nginx",pid=813,fd=6))
LISTEN 0 511 [::]:443 [::]:* users:(("nginx",pid=812,fd=7),("nginx",pid=813,fd=7))
LISTEN 0 511 127.0.0.1:443 0.0.0.0:* users:(("my proxy",pid=97,fd=4))'
server 1 1 1000000 0; rm -f "$T/sys/etc/os-release"; check_fails "no os-release" "TecBase needs Ubuntu 24.04 or 26.04; this server runs an unknown system." X=1
server ubuntu 26.04; is "Ubuntu 26.04" 0 "$(run bash "$TECBASE" setup "${ALL[@]}")"; has "Ubuntu 26.04: ready" "TecBase 1.4.2 is ready" "$T/out"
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
# a download that fails leaves the command that is there; a good one is a new file, so a command that runs reads its old one to the end (F2)
CMD="$T/sys/usr/local/bin/tecbase"
for half in cut text empty none; do
    server; echo "echo old" > "$CMD"; chmod 755 "$CMD"
    is "install.sh, a download with [$half]" 1 "$(run env FAKE_HALF=$half TECBASE_TTY=/nonexistent bash "$ROOT/deploy/install.sh")"; has "install.sh, a download with [$half]: the line" "What was on this server stays as it was." "$T/out"
    is "install.sh, a download with [$half]: the old command, nothing beside it" "echo old tecbase" "$(cat "$CMD") $(ls "${CMD%/*}")"
done
server; echo "echo old" > "$CMD"; ln "$CMD" "$T/held"; run env TECBASE_TTY=/nonexistent bash "$ROOT/deploy/install.sh" > /dev/null
is "install.sh over a running command: that one keeps its file" "echo old" "$(cat "$T/held")"; rm "$T/held"
is "install.sh: the new command is whole, mode 755, nothing beside it" "0 -rwxr-xr-x tecbase" "$(cmp -s "$ROOT/deploy/tecbase.sh" "$CMD"; echo $?) $(ls -l "$CMD" | cut -c1-10) $(ls "${CMD%/*}")"
server; is "install.sh, not root" 1 "$(run env FAKE_UID=1000 bash "$ROOT/deploy/install.sh")"
has "install.sh, not root: the line" "must run as root" "$T/out"
is "install.sh, not root: no download" "" "$(grep '^curl ' "$T/calls" || true)"

# setup with options (T-2): the files of /opt/tecbase, the docker calls in order, no secret on the screen or in the log
O="$T/sys/opt/tecbase"
mode() { ls -ld "$1" | awk '{print substr($1, 1, 10)}'; }
calls() { # the docker calls, one word each, in order
    grep '^docker ' "$T/calls" | while read -r line; do
        case "$line" in
            "docker info") ;; "docker login "*) echo login ;; *web/login*) echo login-page ;; *" pull "*) echo "pull ${line##*:}" ;; *"image inspect"*) echo inspect ;; *" tag "*) echo tag ;;
            *"--entrypoint id"*) echo uid ;; *"up -d db"*|*"up -d --no-recreate db"*) echo up-db ;; *" stop caddy odoo") echo stop ;; *pg_isready*) echo pg-ready ;; *datname*) echo db-exists ;;
            *to_regclass*) echo db-tables ;; *user_admin*) echo owner ;; *"name = 'base'"*) echo db-base ;; *"db init"*) echo db-init ;;
            *"-i tecbase --stop-after-init"*) echo install ;; *" shell "*) echo shell ;; *"up -d") echo up ;; *web/health*) echo health ;;
            *) echo "other: $line" ;;
        esac
    done | paste -sd' ' -
}
server
is "setup: exit code" 0 "$(run bash "$TECBASE" setup "${ALL[@]}")"
cp "$T/out" "$T/out1"
is "setup: the docker calls in order" "login pull latest inspect tag uid up-db stop pg-ready db-exists db-init install shell up health health login-page owner" "$(calls)"
is "setup: the folder is root only" "drwx------" "$(mode "$O")"
for f in compose.yaml odoo.conf secrets settings Caddyfile; do is "setup: $f mode 600" "-rw-------" "$(mode "$O/$f")"; done
is "setup: the log mode 600" "-rw-------" "$(mode "$T/sys/var/log/tecbase.log")"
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
    is "$what: no change call" "" "$(grep -E '^(docker|fallocate|chown) ' "$T/calls" | grep -v '^docker info$' || true)"
}
differs "another domain, no terminal" "settings Caddyfile" --domain new.example.com
differs "another mode, no terminal" "settings Caddyfile" --mode proxy
differs "another name, no terminal" "settings" --name "Kedai Abu"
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
run sh -c 'echo n | TECBASE_TEST_TTY=1 FAKE_DB_EXISTS=1 bash "$0" setup "$@" --owner-name Abu' "$TECBASE" "${ALL[@]}" > /dev/null
has "a changed file, answer n: kept" "OWNER_NAME=Ali" "$O/settings"
has "a changed file, answer n: said" "Kept $O/settings as it is." "$T/out"
run sh -c 'echo y | TECBASE_TEST_TTY=1 FAKE_DB_EXISTS=1 bash "$0" setup "$@" --owner-name Abu' "$TECBASE" "${ALL[@]}" > /dev/null
has "a changed file, answer y: written" "OWNER_NAME=Abu" "$O/settings"
has "a changed file, answer y: the .bak" "OWNER_NAME=Ali" "$O/settings.bak"

# a server that has its database goes to another version only by an update: the data needs its backup, the new modules and the way back
server; run bash "$TECBASE" setup "${ALL[@]}" > /dev/null
setup_y() { run sh -c 'printf "y\ny\ny\n" | TECBASE_TEST_TTY=1 bash "$0" setup "$@"' "$TECBASE" "${ALL[@]}" "$@"; }
for v in 1.5.0 1.2.3; do
    for how in terminal none; do
        before="$(snapshot)"; rm -f "$T/calls"
        if [ "$how" = terminal ]; then rc="$(FAKE_DB_EXISTS=1 setup_y --version $v)"; else rc="$(run env FAKE_DB_EXISTS=1 bash "$TECBASE" setup "${ALL[@]}" --version $v)"; fi
        is "setup --version $v with a database, terminal: $how" 1 "$rc"
        is "setup --version $v with a database, terminal: $how: the line" "This server runs TecBase 1.4.2. Its data goes to another version only with: tecbase update $v. Nothing changed." "$(cat "$T/out")"
        is "setup --version $v with a database, terminal: $how: no change" "$before" "$(snapshot)"
        has "setup --version $v with a database, terminal: $how: PostgreSQL stays the container it is" "up -d --no-recreate db" "$T/calls"
        is "setup --version $v with a database, terminal: $how: only questions to PostgreSQL" "up-db pg-ready db-exists db-tables db-base" "$(calls)"
    done
done
for dead in "up -d --no-recreate db" "datname = 'tecbase'" to_regclass "name = 'base'"; do
    before="$(snapshot)"; is "setup --version 1.5.0, no answer to $dead" 1 "$(FAKE_DB_EXISTS=1 FAKE_DEAD_AT="$dead" setup_y --version 1.5.0)"
    is "setup --version 1.5.0, no answer to $dead: no change" "$before" "$(snapshot)"
done
is "setup --version, the version it has" 0 "$(run env FAKE_DB_EXISTS=1 bash "$TECBASE" setup "${ALL[@]}" --version 1.4.2)"
# a first setup that stopped before its database was whole can still take another version
is "setup --version 1.5.0, no database yet" 0 "$(FAKE_DB_EXISTS=0 setup_y --version 1.5.0)"; has "setup --version 1.5.0, no database yet: compose" "tecbase:1.5.0" "$O/compose.yaml"
is "setup --version 1.6.0, a database half made" 0 "$(FAKE_DB_EXISTS=1 FAKE_BASE= setup_y --version 1.6.0)"; has "setup --version 1.6.0, a database half made: compose" "tecbase:1.6.0" "$O/compose.yaml"
has "setup --version 1.6.0, a database half made: made again" "db init --force" "$T/calls"

# --version names that version and pulls it, not latest (D16)
server; rm -f "$T/calls"
is "setup --version 1.2.3" 0 "$(run bash "$TECBASE" setup "${ALL[@]}" --version 1.2.3)"
has "setup --version 1.2.3: compose" "image: ghcr.io/rex57/tecbase:1.2.3" "$O/compose.yaml"
is "setup --version 1.2.3: the calls" "login pull 1.2.3 uid up-db stop pg-ready db-exists db-init install shell up health health login-page owner" "$(calls)"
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
is "questions, N: no docker call that changes the server" "" "$(grep '^docker ' "$T/calls" 2>/dev/null | grep -v '^docker info$' || true)"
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

# a server that does not fit is refused before the first question, and the domain check comes before the token (F12)
for c in "ubuntu 22.04:X=1:TecBase needs Ubuntu" "ubuntu 24.04:FAKE_FREE_KB=5000000:of free disk" "ubuntu 24.04:FAKE_LISTEN=LISTEN 0 4096 0.0.0.0%80 0.0.0.0%*:Port 80 is in use"; do
    e="${c#*:}"; line="${e#*:}"; e="${e%%:*}"; server ${c%%:*}; is "no question on a wrong server, $line" 1 "$(run env TECBASE_TEST_TTY=1 "${e//%/:}" bash "$TECBASE" setup)"
    has "no question on a wrong server, $line: the line" "$line" "$T/out"; is "no question on a wrong server, $line: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"
done
server; answers "Kedai Ali" "Ali" ali@example.com erp.example.com 1 "" n TOK-HIDDEN-42 y
is "questions, the domain points elsewhere" 1 "$(FAKE_DNS=198.51.100.7 ask_run)"; has "questions, the domain points elsewhere: the A record" "erp.example.com  A  203.0.113.10" "$T/out"; is "questions, the domain points elsewhere: no question after it" "" "$(grep -E "$Q_LOGO|$Q_DEMO|$Q_TOKEN" "$T/out" || true)"
server; answers "Kedai Ali" "Ali" ali@example.com erp.example.com 2 /nonexistent "$T/token" n TOK-HIDDEN-42 y
is "questions, a logo that is not there" 0 "$(ask_run)"; has "questions, a logo that is not there: the line" "Cannot read the logo file /nonexistent." "$T/out"; has "questions, a logo that is not there: the second one" "$T/token:/tmp/logo:ro" "$T/calls"

# the domain is a host name (F4): an option with another text ends with 2, and a question comes again
for bad in https://erp.example.com erp.example.com/odoo erp.example.com:8443 "erp example.com" localhost -a.example.com a-.example.com .example.com erp..example.com erp.example.com. 203.0.113.10 erp_x.example.com '$x.example.com' "a.example.com
b.example.com" "kedai.王记.com" "münchen.example.com"; do
    for m in public proxy; do
        server; is "domain [$bad], $m" 2 "$(run bash "$TECBASE" setup "${ALL[@]}" --mode $m --domain "$bad")"; is "domain [$bad], $m: one line" 1 "$(grep -c 'domain' "$T/out" || true)"
        is "domain [$bad], $m: nothing done" "" "$(ls "$T/sys/opt" 2> /dev/null || true)$(grep -vE '^(id|docker info)' "$T/calls" || true)"
    done
    case "$bad" in *[a-z]*王*|m*) has "domain [$bad]: the hint" "xn--" "$T/out" ;; *) has "domain [$bad]: the hint" "is not a domain such as erp.example.com" "$T/out" ;; esac
    case "$bad" in *"
"*) continue ;; esac
    server; answers "Kedai Ali" "Ali" ali@example.com "$bad" erp.example.com 2 "" n TOK-HIDDEN-42 y
    is "domain [$bad], typed" 0 "$(ask_run)"; is "domain [$bad], typed: asked again" 2 "$(grep -oF "$Q_DOMAIN" "$T/out" | wc -l | tr -d ' ')"; has "domain [$bad], typed: the good one" "http://erp.example.com {" "$O/Caddyfile"
done
for good in "  erp.example.com " Erp.Example.com a-1.b2.xn--p1ai 4u.my; do
    server; is "domain [$good]" 0 "$(run bash "$TECBASE" setup "${ALL[@]}" --domain "$good")"; is "domain [$good]: in the Caddyfile" "$(echo $good) {" "$(tail -3 "$O/Caddyfile" | head -1)"
done
server; answers "Kedai Ali" "Ali" ali@example.com " erp.example.com  " 2 "" n TOK-HIDDEN-42 y; is "a typed domain with spaces at its ends" 0 "$(ask_run)"; has "a typed domain with spaces at its ends: cut" "http://erp.example.com {" "$O/Caddyfile"

# the registry refuses the token, or gives no image: the cause is on the screen; at a terminal the token is asked again (F3)
logins() { grep -c '^docker login' "$T/calls" || true; }
REFUSED="The registry refused the token."
server; is "a refused token, no terminal" 1 "$(run env FAKE_REFUSED=9 bash "$TECBASE" setup "${ALL[@]}")"; has "a refused token, no terminal: the cause" "$REFUSED" "$T/out"; has "a refused token, no terminal: how to go on" 'Run `tecbase setup` to continue.' "$T/out"; is "a refused token, no terminal: one try" 1 "$(logins)"
server; answers "Kedai Ali" "Ali" ali@example.com erp.example.com 2 "" n TOK-1 y TOK-2 TOK-3; is "a token refused two times" 0 "$(FAKE_REFUSED=2 ask_run)"
is "a token refused two times: the third one" "TOK-3 2 3" "$(cat "$T/token.in") $(grep -cF "$REFUSED" "$T/out") $(logins)"; has "a token refused two times: the answers stay" "NAME=Kedai\ Ali" "$O/settings"; is "a token refused two times: one name question" 1 "$(grep -oF "$Q_NAME" "$T/out" | wc -l | tr -d ' ')"
for f in "$T/out" "$T/sys/var/log/tecbase.log" "$T/calls"; do is "a token refused two times: no token in ${f##*/}" 0 "$(grep -c 'TOK-[123]' "$f" || true)"; done
server; answers TOK-2 TOK-3 TOK-4 TOK-5; is "a token refused each time" 1 "$(FAKE_REFUSED=9 ask_run "${ALL[@]}")"; is "a token refused each time: asked again three times" "4 TOK-4" "$(logins) $(cat "$T/token.in")"
server; answers TOK-2; is "a token refused, then the end of the input" 1 "$(FAKE_REFUSED=9 ask_run "${ALL[@]}")"
server; answers TOK-2; is "no way to the registry" 1 "$(FAKE_REFUSED=9 FAKE_LOGIN_SAYS="dial tcp: i/o timeout" ask_run "${ALL[@]}")"; has "no way to the registry: the cause" "Cannot log in to the registry: dial tcp: i/o timeout" "$T/out"; is "no way to the registry: the token is not blamed" "0 1" "$(grep -cF "$REFUSED" "$T/out" || true) $(logins)"
for v in latest 1.2.3; do for e in denied "no space left on device"; do
    server; set -- "${ALL[@]}"; [ $v = latest ] || set -- "$@" --version $v
    is "setup, image $v: $e" 1 "$(run env FAKE_PULL="$e" bash "$TECBASE" setup "$@")"; has "setup, image $v: $e: the cause" "Cannot get the image ghcr.io/rex57/tecbase:$v: $e." "$T/out"; has "setup, image $v: $e: in the log" "$e" "$T/sys/var/log/tecbase.log"
done; done

# the domain check (public mode, before any change): tries with a wait line, then the A record to add
for dns in 198.51.100.7 ""; do
    server; before="$(snapshot)"
    is "domain at [$dns]: exit code" 1 "$(run env FAKE_DNS="$dns" bash "$TECBASE" setup "${ALL[@]}")"
    has "domain at [$dns]: the A record" "erp.example.com  A  203.0.113.10" "$T/out"
    is "domain at [$dns]: 3 tries" 3 "$(grep -c '^getent ' "$T/calls")"
    is "domain at [$dns]: 2 waits" 2 "$(grep -c '^sleep ' "$T/calls")"
    has "domain at [$dns]: a wait line" "Waiting for erp.example.com to point at 203.0.113.10" "$T/out"
    is "domain at [$dns]: no file changed" "$before" "$(snapshot)"
    is "domain at [$dns]: no docker call that changes the server" "" "$(grep '^docker ' "$T/calls" | grep -v '^docker info$' || true)"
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
is "public to proxy: stop, then start" "login pull 1.4.2 uid up-db stop pg-ready db-exists db-tables db-base install shell up health health login-page owner" "$(calls)"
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
is "status, the login page fails: exit code" 1 "$(run env FAKE_NO_LOGIN=1 bash "$TECBASE" status)" # /web/health answers
is "status, the login page fails: Odoo" "warning Odoo does not answer: see tecbase logs" "$(line Odoo)"
is "setup, the login page fails" 1 "$(run env FAKE_NO_LOGIN=1 FAKE_DB_EXISTS=1 bash "$TECBASE" setup "${ALL[@]}")"; has "setup, the login page fails: the line" "Odoo does not answer" "$T/out"; is "setup, the login page fails: not ready" "" "$(grep 'is ready' "$T/out" || true)"
# Docker does not run: one line before anything else, also after a cut restore; status shows what it knows without it
DOWN="Docker does not run: see sudo systemctl status docker. Nothing changed."; echo x > "$T/some.zip"
for marker in "" "$T/some.zip"; do
    [ -z "$marker" ] || echo "$marker" > "$O/restore-cut"
    for c in setup-options backup "restore $T/some.zip" "update 1.5.0" update "install hr_holidays" logs; do
        before="$(snapshot)"; rm -f "$T/calls"
        if [ "$c" = setup-options ]; then rc="$(run env FAKE_DOCKER_DOWN=1 bash "$TECBASE" setup "${ALL[@]}")"; else rc="$(run env TECBASE_TEST_TTY=1 FAKE_DOCKER_DOWN=1 bash "$TECBASE" $c)"; fi
        is "no Docker, $c ${marker:+after a cut restore}: exit code" 1 "$rc"; is "no Docker, $c ${marker:+after a cut restore}: the line" "$DOWN" "$(cat "$T/out")"; is "no Docker, $c ${marker:+after a cut restore}: no change" "$before" "$(snapshot)"
    done
    is "no Docker, status: exit code" 1 "$(run env FAKE_DOCKER_DOWN=1 bash "$TECBASE" status)"; is "no Docker, status: Docker" "warning Docker does not run: see sudo systemctl status docker" "$(line Docker)"
    is "no Docker, status: no rows about Odoo" "" "$(line Odoo; line Version; line Certificate)"; is "no Docker, status: the disk" "ok Disk 50 GB free" "$(line Disk)"
done
rm "$O/restore-cut"
run env FAKE_CERT= FAKE_FREE_KB=5000000 FAKE_MAIL=1 bash "$TECBASE" status > /dev/null
is "status: no certificate" "warning Certificate none yet: see docker compose -f $O/compose.yaml logs caddy" "$(line Certificate)"
is "status: an email server" "ok Email an outgoing email server is set" "$(line Email)"
run env FAKE_CERT_LEFT=500000 FAKE_DB_DOWN=1 bash "$TECBASE" status > /dev/null
is "status: a certificate near its end" "warning Certificate ends Mar 1 12:00:00 2027 GMT: its renewal is late" "$(line Certificate)"
is "status: no database" "warning Email unknown: the database does not answer" "$(line Email)"
# the disk: 5 GB for the image, and for the data 4 times its size and 1 GB, as an update asks (F8)
disk() { run env "$@" bash "$TECBASE" status > /dev/null; line Disk; }
is "status, little data, 6 GB" "warning Disk 6 GB free: an update needs 7 GB" "$(disk FAKE_FREE_KB=7340031)"; is "status, little data, 7 GB" "ok Disk 7 GB free" "$(disk FAKE_FREE_KB=7340032)"
is "status, 4 GB of data, 21 GB" "warning Disk 21 GB free: an update needs 22 GB" "$(disk FAKE_SIZE=3221225472 FAKE_FILES=1073741824 FAKE_FREE_KB=23068671)"; is "status, 4 GB of data, 22 GB" "ok Disk 22 GB free" "$(disk FAKE_SIZE=3221225472 FAKE_FILES=1073741824 FAKE_FREE_KB=23068672)"
for e in FAKE_SIZE= FAKE_FILES= FAKE_SIZE=x "FAKE_DEAD_AT=pg_database_size" FAKE_DOCKER_DOWN=1; do
    is "status, the size of the data not read [$e], 4 GB" "warning Disk 4 GB free: an update needs at least 5 GB" "$(disk "$e" FAKE_FREE_KB=5242879)"; is "status, the size of the data not read [$e], 5 GB" "ok Disk 5 GB free" "$(disk "$e" FAKE_FREE_KB=5242880)"
done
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
def company(*rows): # as pg_dump writes the table; an updated row comes last
    return "COPY public.res_company (id, currency_id, name, email) FROM stdin;\n" + "".join(f"{i}\t1\t{name}\t\\N\n" for i, name in rows) + "\\.\n"
sql = {"dump.sql": "select 1;" * 99 + "\n" + company((3, "Branch"), (1, "Kedai Ali"))}
def manifest(odoo="20.0-20261203", **modules):
    return {"manifest.json": json.dumps({"version": odoo, "modules": {"base": "20.0.1.3", **modules}})}
make("good", {**sql, **manifest(tecbase="20.0.1.9.0")})
make("other", {**sql, **manifest()})
make("nosql", manifest(tecbase="20.0.1.9.0"))
make("newmodule", {**sql, **manifest(tecbase="20.0.1.10.0")}) # 10 is after 9
make("newodoo", {**sql, **manifest(odoo="20.0-20270105", tecbase="20.0.1.9.0")})
make("big", {"dump.sql": (b"0" * 99 + b"\n") * 3774874, **manifest(tecbase="20.0.1.9.0")}) # 360 MB unpacked, small as a file
# the image of this server: its Odoo and its modules
os.makedirs(f"{sys.argv[1]}/image/odoo"); os.makedirs(f"{sys.argv[1]}/image/tecbase")
open(f"{sys.argv[1]}/image/odoo/release.py", "w").write('version = "20.0-20261203"\n')
open(f"{sys.argv[1]}/image/tecbase/__manifest__.py", "w").write('{"name": "TecBase", "version": "20.0.1.9.0"}\n')
make("photos", {"a.jpg": "x"})
make("abu", {"dump.sql": company((2, "Kedai Ali"), (1, "Kedai \\\\ Abu\\t王")), **manifest(tecbase="20.0.1.9.0")})
make("nocompany", {"dump.sql": "select 1;", **manifest(tecbase="20.0.1.9.0")})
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
# a backup that is stopped while the dump works: its container and its file go, at its end, or at the start of the next one after a kill -9
for s in "INT 130" "TERM 143" "HUP 129" "KILL 137"; do
    server; run bash "$TECBASE" setup "${ALL[@]}" > /dev/null; rm -f "$T/calls"; mkdir -p "$BK/tecbase"; echo x > "$BK/tecbase/daily.dump.zip.part"
    set -m; FAKE_SLEEP_AT="db dump" bash "$TECBASE" backup > "$T/out" 2>&1 < /dev/null & pid=$!; set +m
    for _ in $(seq 100); do grep -q "db dump" "$T/calls" 2> /dev/null && break; /bin/sleep 0.1; done
    kill "-${s% *}" -- "-$pid"; rc=0; wait "$pid" 2> /dev/null || rc=$?; is "backup, signal ${s% *}: exit code" "${s#* }" "$rc"; is "backup, signal ${s% *}: no new try" 1 "$(grep -c "db dump" "$T/calls")"
    [ "${s% *}" != KILL ] || { is "backup, signal KILL: the next one" 0 "$(run bash "$TECBASE" backup)"; rm -f "$BK"/*.zip "$BK"/*.info; }
    is "backup, signal ${s% *}: no file, no container stays" "" "$(backups; ls "$T" | grep dumping || true)"; is "backup, signal ${s% *}: the daily backup's folder" "daily.dump.zip.part" "$(ls "$BK/tecbase")"
done
is "backup with an argument" 2 "$(run bash "$TECBASE" backup x)"
# a file that came after Odoo's dump copied the files: backup adds it; not a file that Odoo still writes
server; run bash "$TECBASE" setup "${ALL[@]}" > /dev/null
mkdir -p "$T/fs/tecbase/ab" "$T/fs/tecbase/upload" "$T/fs/other"; echo new > "$T/fs/tecbase/ab/abcd"; echo half > "$T/fs/tecbase/upload/abce-x"; echo x > "$T/fs/other/y"
is "backup while people work: exit code" 0 "$(run bash "$TECBASE" backup)"
is "backup while people work: the files" "dump.sql filestore/ab/abcd manifest.json" "$(python3 -c 'import sys, zipfile; print(*sorted(zipfile.ZipFile(sys.argv[1]).namelist()))' "$BK/$(backups | grep 'zip$')")"
# what a command stopped stays stopped after a reboot
is "compose: odoo and caddy" 2 "$(grep -c 'restart: unless-stopped' "$O/compose.yaml")"
is "compose: the database" 1 "$(grep -c 'restart: always' "$O/compose.yaml")"
is "status with no cut restore" "" "$(run bash "$TECBASE" status > /dev/null; line Restore)"

# restore (T-5): the steps in order; the old database stays, under another name, until the restored one answers
data() { mkdir -p "$T/fs/$1" "$T/dbs"; : > "$T/fs/$1/$2"; printf %s "$2" > "$T/dbs/$1"; } # data <database> <mark>: its database and its files
fresh() { rm -rf "$T/fs" "$T/dbs" "$T/stopped" "$T/loading" "$O/restore-cut"; data tecbase before; }
in_place() { echo "$(cat "$T/dbs/tecbase")/$(ls "$T/fs/tecbase" | paste -sd' ' -)"; } # whose data the database tecbase and its files are
left() { echo "$(ls "$T/dbs" | sed -E 's/[0-9]+$/N/' | paste -sd' ' -)/$(ls "$T/fs" | sed -E 's/[0-9]+$/N/' | paste -sd' ' -)"; } # each database, each folder of files
restore() { # restore <answer> <file> [<env>...]: "<exit code>"
    local rc=0 a="$1" f="$2"; shift 2; rm -f "$T/calls"
    echo "$a" | env TECBASE_TEST_TTY=1 "$@" bash "$TECBASE" restore "$f" > "$T/out" 2>&1 || rc=$?; echo "$rc"
}
rcalls() { # the docker calls of a restore that change something, one word each, in order
    { grep '^docker ' "$T/calls" 2>/dev/null || true; } | while IFS= read -r line; do
        case "$line" in
            *"drop database if exists tecbase_old "*) ;; # in each restore, for a drop that was cut: $(left) shows what it does
            *" stop caddy odoo") echo stop ;; *"drop database if exists tecbase_new "*) echo drop-new ;; *"drop database "*"tecbase_old_"*) echo drop-kept ;; *"drop database "*"tecbase_old with"*) echo drop-old ;;
            *"rename to tecbase_old_"*) echo park ;; *"rename to tecbase_old;"*) echo swap ;; *"tecbase_old rename to tecbase"*) echo swap-back ;; *" tecbase-restore "*"/tmp/backup.zip:ro"*) echo load ;;
            *"db dump"*) echo dump ;; *" run -d "*) echo try ;; *" -i hr_holidays"*) echo install ;;
            *"-u base"*) echo update ;; *"up -d") echo up ;; *"/web/login") echo login ;;
        esac
    done | paste -sd' ' -
}
KEEP="warning Restore a restore runs now, or it was cut: to keep the data in use, run tecbase backup (it starts TecBase and saves the data)"
SYNCS="sync $O/restore-cut.new sync $O sync $O" # the marker, its name, its removal
syncs() { grep '^sync ' "$T/calls" | paste -sd' ' -; }
server; is "restore before setup" 1 "$(restore y "$T/good.zip")"; has "restore before setup: the line" "not set up" "$T/out"
run bash "$TECBASE" setup "${ALL[@]}" > /dev/null
LOGF="$T/sys/var/log/tecbase.log"; rm -f "$T/served"
cp "$T/good.zip" "$T/b 1.zip"; echo "VERSION=1.4.2" > "$T/b 1.zip.info"
files_now() { snapshot | grep -v tecbase.log; }
fresh
before="$(files_now)"
for a in N "" yes; do
    is "restore, answer [$a]: exit code" 1 "$(restore "$a" "$T/b 1.zip")"
    has "restore, answer [$a]: nothing changed" "Nothing changed." "$T/out"
    is "restore, answer [$a]: no change call" "" "$(rcalls)"
done
has "restore: names the Business" "Kedai Ali (https://erp.example.com)" "$T/out"
has "restore: names the backup" "$T/b 1.zip" "$T/out"
is "restore, no terminal" 1 "$(run bash "$TECBASE" restore "$T/b 1.zip")"
has "restore, no terminal: why" 'needs "y" typed at a terminal. Nothing changed.' "$T/out"; is "restore, no terminal: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"
for f in text empty cut changed other nosql photos none; do
    is "restore of $f.zip: exit code" 1 "$(restore y "$T/$f.zip")"
    has "restore of $f.zip: nothing changed" "Nothing changed." "$T/out"
    is "restore of $f.zip: Odoo not stopped" "" "$(rcalls)"
done
has "restore of no file: says it" "There is no file $T/none.zip" "$T/out"
is "restore of a folder" 1 "$(restore y "$T/sys")"; has "restore of a folder: says it" "There is no file" "$T/out"
# odd names: a path with ":" is refused with its reason; one that starts with "-" is taken
mkdir "$T/a:b"; cp "$T/good.zip" "$T/at 10:30.zip"; cp "$T/good.zip" "$T/a:b/x.zip"; cp "$T/good.zip" "$T/-dash.zip"
for f in "at 10:30.zip" "a:b/x.zip"; do
    is "restore of $f" 1 "$(restore y "$T/$f")"; has "restore of $f: why" "rename $T/$f first" "$T/out"; is "restore of $f: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"
done
is "restore of -dash.zip, answer N" 1 "$(cd "$T" && restore N -dash.zip)"; has "restore of -dash.zip: taken" "made with an unknown TecBase version: $T/-dash.zip" "$T/out"
# the question names the Business of the backup: the company with the lowest id, compared with the name in the database
restore N "$T/b 1.zip" > /dev/null; has "the backup's Business" "with the backup of Kedai Ali (" "$T/out"; is "the same Business: no warning" "" "$(grep WARNING "$T/out" || true)"
restore N "$T/abu.zip" > /dev/null; has "another Business" 'with the backup of Kedai \ Abu 王 (' "$T/out"; has "another Business: the warning" "WARNING: this is not a backup of Kedai Ali." "$T/out"
restore N "$T/b 1.zip" FAKE_COMPANY="Kedai Baru" > /dev/null; has "renamed in Odoo: this server's name" "the files of Kedai Baru (" "$T/out"; has "renamed in Odoo: the warning" "not a backup of Kedai Baru." "$T/out"
restore N "$T/b 1.zip" FAKE_DB_DOWN=1 > /dev/null; has "no database: the name of setup" "the files of Kedai Ali (" "$T/out"
restore N "$T/nocompany.zip" > /dev/null; has "no company in the backup" "with the backup of an unknown Business (" "$T/out"; has "no company in the backup: the warning" "WARNING" "$T/out"
# the date: from the name, in UTC; a renamed file shows its own time, called that
cp "$T/good.zip" "$T/2026_03_04_05_06_07.dump.zip"; touch -t 202001020304 "$T/2026_03_04_05_06_07.dump.zip" "$T/b 1.zip"
restore N "$T/2026_03_04_05_06_07.dump.zip" > /dev/null; has "the date from the name" "(2026-03-04 05:06 UTC)" "$T/out"
restore N "$T/b 1.zip" > /dev/null; has "the date of a renamed file" "(the file's time: 2020-01-02 03:04)" "$T/out"
is "restore refused: the server's files" "$before" "$(files_now)"
for args in "" "a b"; do is "restore $args" 2 "$(run bash "$TECBASE" restore $args)"; has "restore $args: the usage" "Usage: tecbase restore <file>" "$T/out"; done
is "restore, y: exit code" 0 "$(restore y "$T/b 1.zip")"
is "restore, y: the calls in order" "stop drop-new load swap up login drop-old" "$(rcalls)"
has "restore, y: says so" "Restored" "$T/out"; has "restore, y: in the log too" "Restored $T/b 1.zip" "$LOGF"
is "restore, y: the data" "restored/restored" "$(in_place)"; is "restore, y: nothing else stays" "tecbase/tecbase" "$(left)"
is "restore, y: no cut restore stays" no "$([ -e "$O/restore-cut" ] && echo yes || echo no)"
is "restore, y: the marker and its removal reach the disk" "$SYNCS" "$(syncs)"
is "restore with a relative name" 0 "$(cd "$T" && restore y "b 1.zip")"
has "restore with a relative name: the mount" "$T/b 1.zip:/tmp/backup.zip:ro" "$T/calls"
# a backup of another version, or of no known one (the daily backup), gets its modules updated before it goes in place
is "restore of a daily backup" 0 "$(restore y "$T/good.zip")"
is "restore of a daily backup: update, then swap" "stop drop-new load update swap up login drop-old" "$(rcalls)"
echo "VERSION=1.3.0" > "$T/good.zip.info"; restore y "$T/good.zip" > /dev/null; rm "$T/good.zip.info"
has "restore of another version: says it" "TecBase 1.3.0" "$T/out"
is "restore of another version: update" 1 "$(grep -c -- '-d tecbase_new -u base' "$T/calls")"
# a failure at each step: the old database is back, Odoo starts, and the line says so
fails() { # fails <what> <the calls after the stop> <env...>
    local what="$1" want="$2"; shift 2
    fresh; : > "$LOGF"
    is "$what: exit code" 1 "$(restore y "$T/good.zip" "$@")"
    is "$what: the data of before" "before/before" "$(in_place)"; is "$what: nothing else stays" "tecbase/tecbase" "$(left)"
    has "$what: the old data is back" "The data from before the restore is back" "$T/out"
    has "$what: in the log too" "The data from before the restore is back" "$LOGF"
    is "$what: the calls" "stop $want" "$(rcalls)"
    is "$what: not restored" "" "$(grep '^Restored' "$T/out" || true)"
    is "$what: no cut restore stays" no "$([ -e "$O/restore-cut" ] && echo yes || echo no)"; is "$what: its removal reaches the disk" "$SYNCS" "$(syncs)"
}
fails "the load fails" "drop-new load stop up login drop-new" FAKE_FAIL_AT="--name tecbase-restore"
fails "the update fails" "drop-new load update stop up login drop-new" FAKE_FAIL_AT="-u base"
fails "the swap of the databases fails" "drop-new load update swap stop swap-back up login drop-new" FAKE_FAIL_AT="rename to tecbase_old;"
fails "the move of the files fails" "drop-new load update swap stop swap-back up login drop-new" FAKE_FAIL_AT="mkdir -p tecbase "
fails "a stop between the databases and the files" "drop-new load update swap stop swap-back up login drop-new" TECBASE_TEST_FAIL=swap
fails "a restored database whose login page fails" "drop-new load update swap up login stop swap-back up login drop-new" FAKE_BROKEN=restored
# a docker call that fails, with a code of its own (Odoo ends with 255, a load with 3): exit 1, and one line with the cause before the way back
cause() { # cause <what> <exit code> <the cause>: after a run
    is "$1: exit code" 1 "$2"
    sed -i.bak 's/^Restore it now? \[y\/N\] //' "$T/out" # the answer of a pipe shows no new line
    is "$1: the cause" 1 "$(grep -cxF "$3: see $LOGF." "$T/out" || true)"
    is "$1: the cause, then the way back" "cause back" "$(grep -oE "^$3|^(Restore|Update|Install) stopped" "$T/out" | sed -E 's/.* stopped$/back/; t
s/.*/cause/' | paste -sd' ' -)"
}
why() { # why <the call> <code> <the cause>
    fresh; cause "restore, $1" "$(restore y "$T/good.zip" FAKE_FAIL_AT="$1" FAKE_FAIL_CODE="$2")" "$3"
}
why "up -d db" 5 "PostgreSQL does not start"
why " stop caddy odoo" 5 "Docker does not stop TecBase"
why "drop database if exists tecbase_new" 5 "The old data of an earlier restore does not go"
why "drop database if exists tecbase_old" 5 "The old data of an earlier restore does not go"
why "rm -rf tecbase_new tecbase_old" 5 "The old data of an earlier restore does not go"
fresh; cause "restore, PostgreSQL does not say what is there" "$(restore y "$T/good.zip" FAKE_DEAD_AT=datconnlimit)" "The old data of an earlier restore cannot be put in order"
why "/tmp/backup.zip:ro --entrypoint sh" 3 "The backup did not load"
why "-u base" 255 "The modules did not update to TecBase 1.4.2"
why "rename to tecbase_old;" 5 "The new data did not go in place"
why "mkdir -p tecbase " 5 "The new data did not go in place"
# no login page in either: the old database goes back, and the line says what to run
fresh; is "no login page: exit code" 1 "$(restore y "$T/good.zip" FAKE_NO_LOGIN=1)"
is "no login page: the old database goes back" "before/before" "$(in_place)"
has "no login page: what to run" "TecBase does not answer: see tecbase logs. To keep the data in use, run tecbase backup" "$T/out"; is "no login page: no advice to restore" "" "$(grep 'tecbase restore' "$T/out" || true)"
is "no login page: the old data is not said to answer" "" "$(grep 'is back and' "$T/out" || true)"
run env FAKE_NO_LOGIN=1 bash "$TECBASE" status > /dev/null; is "no login page: status says it" "$KEEP" "$(line Restore)"
# the way back itself fails half way: only the restore can finish it
fresh; restore y "$T/good.zip" TECBASE_TEST_FAIL=swap FAKE_DEAD_AT="rename to tecbase_new" > /dev/null
has "a way back that fails half way: what to run" "To finish the restore, run: tecbase restore $T/good.zip" "$T/out"
# what a load that was cut left: its container and its files do not stop the next restore, or get into its data
fresh; : > "$T/loading"; data tecbase_new junk; mkdir "$T/fs/tecbase_old"; : > "$T/fs/tecbase_old/junk"
is "after a cut load" 0 "$(restore y "$T/b 1.zip")"; is "after a cut load: the data" "restored/restored" "$(in_place)"; is "after a cut load: nothing else stays" "tecbase/tecbase" "$(left)"
fresh; mkdir "$T/fs/tecbase_old"; : > "$T/fs/tecbase_old/junk"
restore y "$T/b 1.zip" TECBASE_TEST_FAIL=answers > /dev/null; is "old files with no database, then a failure: the data" "before/before" "$(in_place)"
# a restore cut inside its swap (the databases, then the files): never served; the old data goes back first
cut() { # cut <the folder of the old files> <that of the restored ones>: the state after a cut at that point of the swap
    fresh; rm -rf "$T/fs" "$T/dbs"; mkdir -p "$T/fs" "$T/dbs"; : > "$T/stopped"; echo "$T/good.zip" > "$O/restore-cut"
    printf restored > "$T/dbs/tecbase"; printf before > "$T/dbs/tecbase_old"; mkdir "$T/fs/$1" "$T/fs/$2"; : > "$T/fs/$1/before"; : > "$T/fs/$2/restored"
}
for at in "tecbase tecbase_new" "tecbase_old tecbase_new"; do
    cut $at; is "a restore cut at [$at], run again" 0 "$(restore y "$T/b 1.zip")"
    is "a restore cut at [$at], run again: the calls" "stop swap-back drop-new load swap up login drop-old" "$(rcalls)"
    is "a restore cut at [$at], run again: the data" "restored/restored" "$(in_place)"
    cut $at; is "a restore cut at [$at], then a load that fails" 1 "$(restore y "$T/b 1.zip" FAKE_FAIL_AT="--name tecbase-restore")"
    is "a restore cut at [$at], then a load that fails: the data of before" "before/before" "$(in_place)"
    cut $at; restore y "$T/b 1.zip" FAKE_FAIL_AT="pg_isready" > /dev/null
    is "a restore cut at [$at], then a stop before the recovery: the data of before" "before/before" "$(in_place)"
    cut $at; restore y "$T/b 1.zip" FAKE_DEAD_AT="echo half" > /dev/null # no answer on the files: nothing moves, nothing starts
    is "a restore cut at [$at], the files cannot be read: no start" "stop stop" "$(rcalls)"
done
# a restore cut after its swap: people worked on the restored data ("week"). It stays until the new backup has loaded
worked() { cut tecbase_old tecbase; rm -rf "$T/fs/tecbase"; data tecbase week; }
worked; is "a week of work, then a load that fails" 1 "$(restore y "$T/b 1.zip" FAKE_FAIL_AT="--name tecbase-restore")"
is "a week of work, then a load that fails: the data" "week/week" "$(in_place)"; is "a week of work, then a load that fails: nothing else stays" "tecbase/tecbase" "$(left)"
is "a week of work, then a load that fails: the calls" "up login drop-old stop drop-new load stop up login drop-new" "$(rcalls)"
worked; is "a week of work, then a restore" 0 "$(restore y "$T/b 1.zip")"; is "a week of work, then a restore: the data" "restored/restored" "$(in_place)"
for at in pg_isready "echo half" "stop caddy odoo"; do
    worked; restore y "$T/b 1.zip" FAKE_DEAD_AT="$at" > /dev/null; is "a week of work, then a failure at [$at]: the data" "week/week" "$(in_place)"
done
# the restored data does not answer: nothing is dropped, and this run's way back is what it found
worked; is "a week of work that does not answer, then a load that fails" 1 "$(restore y "$T/b 1.zip" FAKE_BROKEN=week FAKE_FAIL_AT="--name tecbase-restore")"
is "a week that does not answer: the data" "week/week" "$(in_place)"; is "a week that does not answer: the older data stays" "tecbase tecbase_new tecbase_old_N/tecbase tecbase_new tecbase_old_N" "$(left)"
is "a week that does not answer: the older data, whole" "before/before" "$(cat "$T/dbs/"tecbase_old_*)/$(ls "$T/fs/"tecbase_old_*)"
is "then a restore that works" 0 "$(restore y "$T/b 1.zip" FAKE_BROKEN=week)"; is "then a restore that works: the data" "restored/restored" "$(in_place)"; is "then a restore that works: nothing else stays" "tecbase/tecbase" "$(left)"
worked; restore y "$T/b 1.zip" FAKE_BROKEN=week TECBASE_TEST_FAIL=swap > /dev/null; is "a week that does not answer, then a failed swap: the data" "week/week" "$(in_place)"
# the older data with a name of its own also goes after a way back that answers
worked; restore y "$T/b 1.zip" FAKE_BROKEN=week FAKE_FAIL_AT="--name tecbase-restore" > /dev/null
is "older data kept, then a load that fails: exit code" 1 "$(restore y "$T/b 1.zip" FAKE_FAIL_AT="--name tecbase-restore")"
is "older data kept, then a load that fails: the data" "week/week" "$(in_place)"; is "older data kept, then a load that fails: nothing else stays" "tecbase/tecbase" "$(left)"
# a drop of the old database that PostgreSQL did not finish, and TecBase is down: the name is free again for the next restore
worked; printf %s -2 > "$T/dbs/tecbase_old"
is "a cut drop, TecBase down: exit code" 0 "$(restore y "$T/b 1.zip" FAKE_BROKEN=week)"; is "a cut drop, TecBase down: the data" "restored/restored" "$(in_place)"; is "a cut drop, TecBase down: nothing else stays" "tecbase/tecbase" "$(left)"
# a restore cut after its swap, and people worked on its data: it is finished. setup and backup start TecBase when it is down, tidy up and go on; status changes nothing
late() { worked; rm "$T/stopped" "$T/calls"; rm -f "$BK"/*.zip "$BK"/*.info; }
down() { late; : > "$T/stopped"; }
cut_load() { fresh; data tecbase_new junk; : > "$T/loading"; : > "$T/stopped"; echo "$T/good.zip" > "$O/restore-cut"; rm -f "$T/calls" "$BK"/*.zip "$BK"/*.info; } # its container still runs
BEFORE="the data in use is whole: it is the data from before the restore."; UNKNOWN="it is the data from before the restore, or the restored data. Check in TecBase which one."
after_late() { # after_late <what> <command> [<whose data stays> [<what the line says of it>]]: the command finishes the cut restore and goes on
    is "$1, $2: exit code" 0 "$(if [ "$2" = setup ]; then set -- "$1" setup "${ALL[@]}"; else set -- "$1" "$2"; fi; shift; run env FAKE_DB_EXISTS=1 bash "$TECBASE" "$@")"
    is "$1, $2: one line says so" 1 "$(grep -c "^An earlier restore was cut. TecBase answers" "$T/out" || true)"; is "$1, $2: no advice to restore" "" "$(grep 'Finish it' "$T/out" || true)"
    has "$1, $2: which data" "${4:-the data in use is whole: it is the restored data.}" "$T/out"
    is "$1, $2: the work stays" "${3:-week}/${3:-week}" "$(in_place)"; is "$1, $2: TecBase runs" no "$([ -e "$T/stopped" ] && echo yes || echo no)"; is "$1, $2: nothing else stays" "tecbase/tecbase" "$(left)"
    is "$1, $2: no marker" no "$([ -e "$O/restore-cut" ] && echo yes || echo no)"; is "$1, $2: its removal reaches the disk" "sync $O" "$(syncs)"
}
for c in setup backup; do
    late; after_late "work after a late cut" "$c"
    late; printf %s -2 > "$T/dbs/tecbase_old"; after_late "work, and the drop was cut" "$c"
    late; rm -r "$T/dbs/tecbase_old" "$T/fs/tecbase_old"; after_late "work, and a power loss brought the marker back" "$c" week "$UNKNOWN"
    late; rm "$T/dbs/tecbase_old"; after_late "work, and only the old files are left" "$c"
    late; rm -r "$T/dbs/tecbase_old" "$T/fs/tecbase_old"; data tecbase_new junk; after_late "work after a way back that was cut" "$c" week "$BEFORE"
    down; after_late "work after a late cut, TecBase down" "$c"
    late; export FAKE_SLOW=3; after_late "work after a late cut, TecBase still starts" "$c"; unset FAKE_SLOW
    down; : > "$T/db-down"; after_late "work after a late cut, PostgreSQL down too" "$c"
    cut_load; after_late "a cut in the load" "$c" before "$BEFORE"
done
down; run bash "$TECBASE" backup > /dev/null
is "work after a late cut: the backup holds it" yes "$(python3 -c 'import sys, zipfile; print("yes" if "filestore/week" in zipfile.ZipFile(sys.argv[1]).namelist() else "no")' "$BK/$(backups | grep 'zip$')")"
down; answers "Kedai Ali" "Ali bin Abu" ali@example.com erp.example.com 1 "" n TOK-HIDDEN-42 N; FAKE_DB_EXISTS=1 ask_run > /dev/null; is "work after a late cut: setup's questions get their answers" ok "$(order "$Q_NAME" "$Q_TOKEN" "Nothing changed.")"
all_now() { in_place; left; cat "$O/restore-cut"; }
late; before="$(all_now)"; run bash "$TECBASE" status > /dev/null
is "work after a late cut, status" "ok Restore a restore runs now, or an earlier one was cut; the data in use is whole" "$(line Restore)"; is "work after a late cut, status: no change" "$before" "$(all_now)"
for at in down cut_load; do
    $at; before="$(all_now)"; run env FAKE_SLOW=1 bash "$TECBASE" status > /dev/null
    is "$at, status" "$KEEP" "$(line Restore)"; is "$at, status: no change" "$before" "$(all_now)"
    is "$at, status: no start, no wait" "" "$(grep -E '^sleep| (up|rm|stop) ' "$T/calls" | grep -v ' run --rm ' || true)"
done
stays() { # stays <what> <the line of setup and backup> <that of status> [<env>...]: the cut restore is not finished: the three commands stop or warn, and change nothing
    local what="$1" line="$2" row="$3" c before; shift 3; before="$(all_now)"
    for c in setup backup; do
        is "$what, $c" 1 "$(run env FAKE_DB_EXISTS=1 "$@" bash "$TECBASE" $c)"; has "$what, $c: the line" "$line" "$T/out"; is "$what, $c: no change" "$before" "$(all_now)"
    done
    run env "$@" bash "$TECBASE" status > /dev/null; is "$what, status" "$row" "$(line Restore)"; is "$what, status: no change" "$before" "$(all_now)"
}
FINISH="A restore was cut. Finish it first: tecbase restore $T/good.zip"; HALF="warning Restore a restore runs now, or it was cut: to finish it, run tecbase restore $T/good.zip"
NEVER="TecBase does not answer: see tecbase logs. A restore replaces every change since its backup. $FINISH"
late; stays "a late cut that never answers" "$NEVER" "$KEEP" FAKE_BROKEN=week
down; stays "a late cut, TecBase down, that never answers" "$NEVER" "$KEEP" FAKE_UNREACHABLE=1
down; stays "a late cut, PostgreSQL does not start" "PostgreSQL does not start" "$KEEP" FAKE_DEAD_AT="pg_isready"
late; stays "a late cut, the databases cannot be read" "cannot be read" "$KEEP" FAKE_DEAD_AT="datconnlimit"
late; stays "a late cut, the files cannot be read" "cannot be read" "$KEEP" FAKE_DEAD_AT="echo half"
cut tecbase tecbase_new; rm "$T/stopped"; stays "a half swap that answers" "$FINISH" "$HALF"
for at in "tecbase tecbase_new" "tecbase_old tecbase_new"; do
    cut $at; stays "a half swap at [$at]" "$FINISH" "$HALF"; is "a half swap at [$at]: one line" 1 "$(run bash "$TECBASE" backup > /dev/null; wc -l < "$T/out" | tr -d ' ')"
    is "a half swap at [$at]: TecBase stays stopped" "yes " "$([ -e "$T/stopped" ] && echo yes) $(rcalls | sed 's/login *//g')"
done
# a power loss at each point of the swap, then the next restore
for point in "swap warning Restore a restore runs now, or it was cut: to finish it, run tecbase restore $T/b 1.zip" "answers ok Restore a restore runs now, or an earlier one was cut; the data in use is whole"; do
    want="${point#* }"; point="${point%% *}"
    fresh; is "a power loss at [$point]" 137 "$(restore y "$T/b 1.zip" TECBASE_TEST_KILL=$point 2> /dev/null)"
    run bash "$TECBASE" status > /dev/null; is "a power loss at [$point]: status" "$want" "$(line Restore)"
    is "a power loss at [$point], run again" 0 "$(restore y "$T/b 1.zip")"; is "a power loss at [$point], run again: the data" "restored/restored" "$(in_place)"; is "a power loss at [$point], run again: nothing else stays" "tecbase/tecbase" "$(left)"
done
# a backup from a newer TecBase: no change, and what to do
newer() { # newer <what> <file> <text>
    is "$1: exit code" 1 "$(restore y "$2")"; has "$1: the line" "$3" "$T/out"; has "$1: what to do" "Update first: tecbase update" "$T/out"
    is "$1: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"; is "$1: Odoo not stopped" "" "$(rcalls)"
}
fresh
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
cut tecbase_old tecbase_new
is "a cut restore, little disk" 1 "$(restore y "$T/b 1.zip" FAKE_FREE_KB=1500000)"
has "a cut restore, little disk: the numbers" "needs 2 GB of free disk" "$T/out"
has "a cut restore, little disk: the old data is back" "The data from before the restore is back" "$T/out"
is "a cut restore, little disk: the calls" "stop swap-back drop-new stop up login drop-new" "$(rcalls)"
is "a cut restore, little disk: the data" "before/before" "$(in_place)"

# a Ctrl-C again and again, to the process group, while the way back works or the old data goes: docker does not get it
again_c() { # again_c <the call that waits> <env...>: a restore with a Ctrl-C each 0.3 s from that call on; "<exit code>"
    local at="$1" pid rc=0; shift; rm -f "$T/calls"; fresh; echo y > "$T/answers"
    set -m; env TECBASE_TEST_TTY=1 FAKE_SLEEP_AT="$at" "$@" bash "$TECBASE" restore "$T/b 1.zip" > "$T/out" 2>&1 < "$T/answers" & pid=$!; set +m
    for _ in $(seq 100); do grep -q -- "$at" "$T/calls" 2> /dev/null && break; /bin/sleep 0.1; done
    for _ in $(seq 12); do kill -INT -- "-$pid" 2> /dev/null || break; /bin/sleep 0.3; done
    wait "$pid" 2> /dev/null || rc=$?; echo "$rc"
}
is "Ctrl-C during the way back: exit code" 1 "$(again_c "web/login" FAKE_FAIL_AT="--name tecbase-restore")"
has "Ctrl-C during the way back: the line is true" "is back and TecBase answers" "$T/out"; is "Ctrl-C during the way back: the data" "before/before" "$(in_place)"
is "Ctrl-C while the old data goes: exit code" 0 "$(again_c "drop database tecbase_old")"
has "Ctrl-C while the old data goes: the line" "Restored $T/b 1.zip" "$T/out"; is "Ctrl-C while the old data goes: nothing else stays" "tecbase/tecbase" "$(left)"
# the output goes to a reader that stops; GitHub's runner ignores SIGPIPE, and a child inherits that
# (not on the Mac's bash 3.2: there the text that echo could not write comes out of a later echo)
if [ "${BASH_VERSINFO[0]}" -ge 5 ]; then
pipe=(); ! env --default-signal=PIPE true 2> /dev/null || pipe=(--default-signal=PIPE)
fresh; rm -f "$T/calls"; : > "$LOGF"
{ echo y | env ${pipe[@]+"${pipe[@]}"} TECBASE_TEST_TTY=1 bash "$TECBASE" restore "$T/b 1.zip" 2> "$T/out" || true; } | head -1 > /dev/null
has "restore | head -1: the old data is back" "The data from before the restore is back" "$T/out"; is "restore | head -1: the data" "before/before" "$(in_place)"
fresh; : > "$LOGF"; { echo y | env ${pipe[@]+"${pipe[@]}"} TECBASE_TEST_TTY=1 bash "$TECBASE" restore "$T/b 1.zip" 2>&1 || true; } | head -5 > /dev/null # the questions are 4 lines
has "restore 2>&1 | head: the line is in the log" "The data from before the restore is back" "$LOGF"; is "restore 2>&1 | head: the data" "before/before" "$(in_place)"
fresh; { rc=0; echo y | env ${pipe[@]+"${pipe[@]}"} TECBASE_TEST_TTY=1 bash "$TECBASE" restore "$T/b 1.zip" 2> /dev/null || rc=$?; echo "$rc" > "$T/rc"; } | head -4 > /dev/null # the last line finds no reader
is "restore | head -4: exit code" 0 "$(cat "$T/rc")"; is "restore | head -4: the data" "restored/restored" "$(in_place)"
: > "$LOGF"; { env ${pipe[@]+"${pipe[@]}"} bash "$TECBASE" setup "${ALL[@]}" 2>&1 < /dev/null || true; } | head -1 > /dev/null
has "setup | head -1: the line is in the log" 'Run `tecbase setup` to continue.' "$LOGF"
fi
# a signal during the load, to the process group
for s in "INT 130" "TERM 143" "HUP 129"; do
    rm -f "$T/calls"; fresh; echo y > "$T/answers"
    set -m
    TECBASE_TEST_TTY=1 FAKE_SLEEP_AT="--name tecbase-restore" bash "$TECBASE" restore "$T/b 1.zip" > "$T/out" 2>&1 < "$T/answers" &
    pid=$!; set +m
    for _ in $(seq 100); do grep -q -- "--name tecbase-restore" "$T/calls" 2>/dev/null && break; /bin/sleep 0.1; done
    kill -"${s% *}" -- "-$pid"; rc=0; wait "$pid" 2>/dev/null || rc=$?
    is "restore, signal ${s% *}: exit code" "${s#* }" "$rc"
    is "restore, signal ${s% *}: the old data is back, once" 1 "$(grep -c 'The data from before the restore is back' "$T/out" || true)"
    is "restore, signal ${s% *}: Odoo starts again" "stop drop-new load stop up login drop-new" "$(rcalls)"
done

# update and install (T-6): all that can fail without a stop comes first; then the backup, and the work on a second copy of the data
ready() { fresh; rm -f "$T/trying" "$T/calls" "$O/compose.next.yaml" "$BK"/*.zip "$BK"/*.info; rm -f "$T/dumping" "$BK"/*.part; cp "$T/compose.yaml" "$O/compose.yaml"; echo "echo old" > "$C"; chmod 750 "$C"; cp "$C" "$T/command"; } # TecBase 1.4.2 with its data; its command is that of the image
C="$T/sys/usr/local/bin/tecbase"
cp "$O/compose.yaml" "$T/compose.yaml"
version() { sed -n 's/^    image: .*tecbase://p' "$O/compose.yaml"; }
clean() { # clean <what>: no second data, no marker, no second compose file, and TecBase runs
    is "$1: nothing else stays" "tecbase/tecbase" "$(left)"
    is "$1: no marker, no second file; TecBase runs" "" "$(ls "$O" "$T" | grep -E '^(restore-cut|compose.next.yaml|stopped|trying|dumping)' || true)$(ls "$BK" | grep part || true)"
}
is "update before setup" 1 "$(server; run bash "$TECBASE" update)"; has "update before setup: the line" "not set up" "$T/out"
run bash "$TECBASE" setup "${ALL[@]}" > /dev/null
for v in 1.5 v1.5.0 latest "1.5.0 x" "1.5.0;x"; do ready; is "update $v" 2 "$(run bash "$TECBASE" update $v)"; has "update $v: the usage" "Usage: tecbase update" "$T/out"; done
for m in "" "hr-holidays" "a b" "a;b" "../x"; do ready; is "install $m" 2 "$(run bash "$TECBASE" install $m)"; has "install $m: the usage" "Usage: tecbase install" "$T/out"; done
done_ok() { # done_ok <what> <mark> <version> <calls>: the new data is in place with its version; the backup was made after the stop
    is "$1: the data" "$2/$2" "$(in_place)"; is "$1: the version" "$3" "$(version)"; is "$1: the calls" "$4" "$(rcalls)"; clean "$1"
    is "$1: one backup, of the version before" "VERSION=1.4.2" "$(grep -h VERSION "$BK"/*.info)"
    is "$1: never odoo module" "" "$(grep -E 'module (install|upgrade)' "$T/calls" || true)"
}
NEWSTEPS="try swap up login drop-new drop-old"
ready; is "update 1.5.0" 0 "$(run bash "$TECBASE" update 1.5.0)"; done_ok "update 1.5.0" updated 1.5.0 "login drop-new stop dump load update $NEWSTEPS"
has "update 1.5.0: the line" "Updated from TecBase 1.4.2 to 1.5.0: it answers at https://erp.example.com" "$T/out"; has "update 1.5.0: in the log too" "Updated from TecBase 1.4.2 to 1.5.0" "$LOGF"
has "update 1.5.0: its image" "docker pull ghcr.io/rex57/tecbase:1.5.0" "$T/calls"; is "update 1.5.0: only the version changed" 1 "$(diff "$T/compose.yaml" "$O/compose.yaml" | grep -c '^>')"
is "update 1.5.0: compose.yaml mode 600" "-rw-------" "$(mode "$O/compose.yaml")"; has "update 1.5.0: no scheduled action in the check, and only the new data" '-d tecbase_new --db-filter ^tecbase_new$ --max-cron-threads 0' "$T/calls"
run bash "$TECBASE" status > /dev/null; is "update 1.5.0: status" "ok Version TecBase 1.5.0" "$(line Version)"
ready; is "install hr_holidays" 0 "$(run bash "$TECBASE" install hr_holidays)"; done_ok "install hr_holidays" installed 1.4.2 "login drop-new stop dump load install $NEWSTEPS"
has "install hr_holidays: the line" "Installed hr_holidays: TecBase answers at https://erp.example.com" "$T/out"
# with no version: the newest release, after a question
ask_update() { local rc=0 a="$1"; shift; rm -f "$T/calls"; echo "$a" | env TECBASE_TEST_TTY=1 "$@" bash "$TECBASE" update > "$T/out" 2>&1 || rc=$?; echo "$rc"; }
for a in N "" yes; do
    ready; before="$(files_now)"; is "update, answer [$a]: exit code" 1 "$(ask_update "$a" FAKE_LATEST=1.10.0)"; has "update, answer [$a]: the question" "Update from 1.4.2 to 1.10.0? [y/N]" "$T/out"
    has "update, answer [$a]: the line" "Nothing changed." "$T/out"; is "update, answer [$a]: no file changed" "$before" "$(files_now)"; is "update, answer [$a]: no call that changes the server" "" "$(rcalls)"
done
ready; is "update, y" 0 "$(ask_update y FAKE_LATEST=1.10.0)"; done_ok "update, y" updated 1.10.0 "login drop-new stop dump load update $NEWSTEPS"; has "update, y: the image keeps its version as a name" "docker tag ghcr.io/rex57/tecbase:latest ghcr.io/rex57/tecbase:1.10.0" "$T/calls"; is "update, y: never latest" "" "$(grep latest "$O/compose.yaml" || true)"
ready; is "update, the newest runs" 0 "$(run bash "$TECBASE" update)"; has "update, the newest runs: the line" "already runs TecBase 1.4.2, the newest release. Nothing changed." "$T/out"; is "update, the newest runs: no change" "" "$(rcalls)"
ready; is "update 1.4.2, which runs" 0 "$(run bash "$TECBASE" update 1.4.2)"; has "update 1.4.2: the line" "already runs TecBase 1.4.2. Nothing changed." "$T/out"; is "update 1.4.2: no change" "" "$(rcalls)"
ready; is "install of an installed module" 0 "$(run env FAKE_STATE=installed bash "$TECBASE" install hr_holidays)"; has "install of an installed module: the line" "already installed. Nothing changed." "$T/out"; is "install of an installed module: no change" "" "$(rcalls)"
# refused before the stop
refused() { # refused <what> <text> <env and command...>
    local what="$1" text="$2"; shift 2; ready; before="$(files_now)"
    is "$what: exit code" 1 "$(run env "$@")"; has "$what: the line" "$text" "$T/out"; has "$what: nothing changed" "Nothing changed." "$T/out"
    is "$what: no file changed" "$before" "$(files_now)"; is "$what: no stop" "" "$(rcalls | grep -E 'stop|dump|load|swap|up' || true)"; is "$what: the data" "before/before" "$(in_place)"
}
for v in 1.4.1 1.3.9 0.9.0; do refused "update to the older $v" "cannot go to the older $v" bash "$TECBASE" update $v; is "update to the older $v: no pull" "" "$(grep pull "$T/calls" || true)"; done
refused "update, the newest is older" "cannot go to the older 1.4.0" FAKE_LATEST=1.4.0 bash "$TECBASE" update
refused "update, no terminal" "run: tecbase update 1.5.0" FAKE_LATEST=1.5.0 bash "$TECBASE" update
for e in "manifest unknown" "denied" "no space left on device"; do refused "update, the registry says $e" "Cannot get the image ghcr.io/rex57/tecbase:1.5.0: $e." FAKE_PULL="$e" bash "$TECBASE" update 1.5.0; done
for e in "" 1.4.9 dev; do refused "update, an image with the version [$e]" "has no right image" FAKE_TAG_VERSION="$e" bash "$TECBASE" update 1.5.0; done
refused "update, 4 GB of free disk" "An update needs 5 GB of free disk on /; this server has 4 GB" FAKE_FREE_KB=5242879 bash "$TECBASE" update 1.5.0
ready; is "update, 5 GB of free disk" 0 "$(run env FAKE_FREE_KB=5242880 bash "$TECBASE" update 1.5.0)"; has "update, 5 GB of free disk: the line" "Updated from TecBase 1.4.2 to 1.5.0" "$T/out"
for c in "update 1.5.0" "install hr_holidays"; do
    refused "$c, big data" "needs 17 GB of free disk on /; this server has 16 GB" FAKE_SIZE=3221225472 FAKE_FILES=1073741824 FAKE_FREE_KB=17000000 bash "$TECBASE" $c
    refused "$c, TecBase does not answer" "TecBase does not answer now" FAKE_NO_LOGIN=1 bash "$TECBASE" $c
    for e in FAKE_SIZE= FAKE_FILES= FAKE_SIZE=x; do refused "$c, $e" "Cannot read the size of the data" $e bash "$TECBASE" $c; done
done
refused "install of an unknown module" "has no module hr_holidays to install" FAKE_STATE= bash "$TECBASE" install hr_holidays
refused "install of a module that cannot be installed" "has no module hr_holidays to install" FAKE_STATE=uninstallable bash "$TECBASE" install hr_holidays
refused "install, the database is down" "The database does not answer" FAKE_DEAD_AT="select state" bash "$TECBASE" install hr_holidays
# a failure at each step: the data and the version from before are back, and the line says so
for c in "update 1.5.0" "install hr_holidays"; do
    kind="${c%% *}"
    for e in "FAKE_FAIL_AT=db dump" FAKE_FAIL_AT=/tmp/backup.zip:ro FAKE_FAIL_AT=--stop-after-init FAKE_PENDING=1 FAKE_NEW_DEAD=1 FAKE_NEW_BROKEN=1 "FAKE_FAIL_AT=rename to tecbase_old;" "FAKE_FAIL_AT=mkdir -p tecbase " \
        TECBASE_TEST_FAIL=swap TECBASE_TEST_FAIL=placed FAKE_BROKEN=updated FAKE_BROKEN=installed TECBASE_TEST_FAIL=answers; do
        case "$c $e" in update*=installed|install*=updated) continue ;; esac
        ready; is "$c, $e: exit code" 1 "$(run env "$e" bash "$TECBASE" $c)"
        is "$c, $e: the data" "before/before" "$(in_place)"; is "$c, $e: the version" 1.4.2 "$(version)"; clean "$c, $e"
        has "$c, $e: the line" "The data from before the $kind is back and TecBase answers. It is exactly the data of the moment it stopped, with TecBase 1.4.2. To try again: tecbase $c" "$T/out"
        is "$c, $e: no success" "" "$(grep -E '^(Updated|Installed)' "$T/out" || true)"
    done
done
for c in "update 1.5.0" "install hr_holidays"; do
    why() { ready; cause "$c, $1" "$(run env FAKE_FAIL_AT="$1" FAKE_FAIL_CODE="$2" bash "$TECBASE" $c)" "$3"; }
    why " stop caddy odoo" 5 "Docker does not stop TecBase"
    why "/tmp/backup.zip:ro --entrypoint sh" 3 "The backup did not load"
    case "$c" in update*) m="The modules did not update to TecBase 1.5.0" ;; *) m="The module hr_holidays did not install" ;; esac
    why "--stop-after-init" 255 "$m"
    why "rename to tecbase_old;" 5 "The new data did not go in place"
    why "mkdir -p tecbase " 5 "The new data did not go in place"
    why "compose.yaml up -d" 5 "Docker does not start TecBase"
done
ready; run env FAKE_NEW_DEAD=1 bash "$TECBASE" update 1.5.0 > /dev/null; is "a new version that ends: one try" 1 "$(grep -c 'docker exec tecbase-restore python3' "$T/calls")"
ready; run env FAKE_NEW_BROKEN=1 bash "$TECBASE" update 1.5.0 > /dev/null; has "a new version that does not answer: its log" "the log of the new version" "$LOGF"
# each wait for an answer ends by the clock too: a try that takes 1 s fits 3 times at most in 2 s (never 90 times)
few() { local n; n="$(grep -c -- "$2" "$T/calls" || true)"; is "$1: 1 to 3 tries" yes "$([ "$n" -ge 1 ] && [ "$n" -le 3 ] && echo yes || echo "$n")"; }
server; is "Odoo is slow and never answers" 1 "$(run env FAKE_TRY=1 TECBASE_TEST_ANSWER_SECONDS=2 FAKE_UNREACHABLE=1 bash "$TECBASE" setup "${ALL[@]}")"; few "Odoo is slow and never answers" web/health; has "Odoo is slow and never answers: the line" "Odoo does not answer" "$T/out"
server; is "Odoo answers late, inside the time" 0 "$(run env FAKE_TRY=1 FAKE_SLOW=2 bash "$TECBASE" setup "${ALL[@]}")"
server; is "Odoo answers in the try that runs at the end of the time" 0 "$(run env FAKE_TRY=2 TECBASE_TEST_ANSWER_SECONDS=1 bash "$TECBASE" setup "${ALL[@]}")"
server; run bash "$TECBASE" setup "${ALL[@]}" > /dev/null
ready; is "a new version is slow and never answers" 1 "$(run env FAKE_TRY=1 TECBASE_TEST_ANSWER_SECONDS=2 FAKE_NEW_BROKEN=1 bash "$TECBASE" update 1.5.0)"; few "a new version is slow and never answers" "exec tecbase-restore python3"; is "a new version is slow and never answers: the data" "before/before 1.4.2" "$(in_place) $(version)"
ready; is "a new version answers late, inside the time" 0 "$(run env FAKE_TRY=1 FAKE_NEW_SLOW=2 bash "$TECBASE" update 1.5.0)"; is "a new version answers late: the data" "updated/updated 1.5.0" "$(in_place) $(version)"
ready; is "a new version answers in the try that runs at the end of the time" 0 "$(run env FAKE_TRY=2 TECBASE_TEST_ANSWER_SECONDS=1 bash "$TECBASE" update 1.5.0)"
# each file is for root only, also when /opt and /var/log have a default ACL that opens new files: Linux then ignores the umask (N5)
loose() { find "$O" "$T/sys/var/log" -type f ! -perm 600 | sed 's|.*/||' | sort | paste -sd' ' -; }
server; mkdir -p "$T/sys/opt" "$T/sys/var/log"; old_umask="$(umask)"; umask 000
if [ "$(uname)" = Linux ]; then # what setfacl -d -m u::rwx,g::rwx,o::rwx does
    python3 -c 'import os, struct, sys
for d in sys.argv[1:]: os.setxattr(d, "system.posix_acl_default", struct.pack("<I", 2) + b"".join(struct.pack("<HHI", t, 7, 0xffffffff) for t in (1, 4, 32)))' "$T/sys/opt" "$T/sys/var/log" "$T/sys/usr/local/bin"
    (umask 077; : > "$T/sys/opt/probe"); is "the default ACL wins over a umask of 077" "-rw-rw-rw-" "$(mode "$T/sys/opt/probe")"
fi
run env TECBASE_TEST_FAIL=db bash "$TECBASE" setup "${ALL[@]}" > /dev/null; is "open folders, a setup that stopped: files open to others" "" "$(loose)"
is "open folders, setup" 0 "$(run bash "$TECBASE" setup "${ALL[@]}")"; is "open folders, setup: files open to others" "" "$(loose)"; rm -f "$LOGF"; is "open folders, setup --version 1.5.0 with a database" 1 "$(run env FAKE_DB_EXISTS=1 bash "$TECBASE" setup "${ALL[@]}" --version 1.5.0)"; has "open folders, setup --version 1.5.0 with a database: the line" "This server runs TecBase 1.4.2" "$T/out"; is "open folders, setup --version 1.5.0 with a database: files open to others" "" "$(loose)"
for c in "0 update 1.5.0" "0 install hr_holidays" "1 update 1.5.0 TECBASE_TEST_FAIL=placed" "137 update 1.5.0 TECBASE_TEST_KILL=swap" "137 update 1.5.0 TECBASE_TEST_KILL=placed"; do
    set -- $c; ready; chmod 600 "$O/compose.yaml"; rm -f "$LOGF" # a log that somebody deleted
    is "open folders, $c" "$1" "$(run env ${4:+"$4"} bash "$TECBASE" "$2" "$3" 2> /dev/null)"; is "open folders, $c: files open to others" "" "$(loose)"; is "open folders, $c: the mode of the command" "-rwxr-x---" "$(mode "$C")"
done
rm -rf "$T/sys/var/log"; : > "$T/sys/var/log"; run bash "$TECBASE" status > /dev/null; has "status with no place for the log" "https://erp.example.com" "$T/out"; is "status with no place for the log: no error line" "" "$(grep 'var/log' "$T/out" || true)"; is "logs with no place for the log" 0 "$(run bash "$TECBASE" logs)"; is "logs with no place for the log: only the log of Odoo" "odoo log line" "$(cat "$T/out")"; rm "$T/sys/var/log"
is "open folders, backup after a cut" 0 "$(run bash "$TECBASE" backup)"; is "open folders, backup after a cut: files open to others" "" "$(loose)"
umask "$old_umask"; server; run bash "$TECBASE" setup "${ALL[@]}" > /dev/null
# old data that a failed clean-up left is never taken for the data from before this run
ready; data tecbase_old older; run env FAKE_FAIL_AT="db dump" bash "$TECBASE" update 1.5.0 > /dev/null; is "older data left, then a failed update: the data" "before/before" "$(in_place)"; clean "older data left, then a failed update"
ready; data tecbase_old older; is "older data that cannot go" 1 "$(run env FAKE_DEAD_AT="drop database tecbase_old" bash "$TECBASE" update 1.5.0)"; has "older data that cannot go: the line" "Cannot remove the old data" "$T/out"; is "older data that cannot go: no stop" "" "$(rcalls | grep stop || true)"
# the old TecBase does not answer either: the line names no restore
ready; run env FAKE_FAIL_AT="db dump" FAKE_DEAD_AT="up -d" bash "$TECBASE" update 1.5.0 > /dev/null; has "update, the way back fails: what to run" "To go on with it, run tecbase backup" "$T/out"; is "update, the way back fails: no restore" "" "$(grep 'tecbase restore' "$T/out" || true)"
for s in "INT 130" "TERM 143" "HUP 129"; do
    ready; set -m; FAKE_SLEEP_AT="-u base" bash "$TECBASE" update 1.5.0 > "$T/out" 2>&1 < /dev/null & pid=$!; set +m
    for _ in $(seq 100); do grep -q -- "-u base" "$T/calls" 2> /dev/null && break; /bin/sleep 0.1; done
    kill -"${s% *}" -- "-$pid"; rc=0; wait "$pid" 2> /dev/null || rc=$?
    is "update, signal ${s% *}: exit code" "${s#* }" "$rc"; is "update, signal ${s% *}: the data" "before/before 1.4.2" "$(in_place) $(version)"; clean "update, signal ${s% *}"
done
# a Ctrl-C while the old data goes: the new data answered, so the update finishes (F7)
ready; set -m; FAKE_SLEEP_AT="drop database tecbase_old" bash "$TECBASE" update 1.5.0 > "$T/out" 2>&1 < /dev/null & pid=$!; set +m
for _ in $(seq 100); do grep -q "drop database tecbase_old" "$T/calls" 2> /dev/null && break; /bin/sleep 0.1; done
for _ in $(seq 5); do kill -INT -- "-$pid" 2> /dev/null || break; /bin/sleep 0.3; done
rc=0; wait "$pid" 2> /dev/null || rc=$?; is "update, Ctrl-C while the old data goes" 0 "$rc"; is "update, Ctrl-C while the old data goes: the data" "updated/updated 1.5.0" "$(in_place) $(version)"; clean "update, Ctrl-C while the old data goes"; has "update, Ctrl-C while the old data goes: the line" "Updated from TecBase 1.4.2 to 1.5.0" "$T/out"
# the images: after an update that answers, its own and the one before it stay, and each older one of TecBase goes
removed() { grep '^docker image rm' "$T/calls" | sed 's/^docker image rm //' | paste -sd' ' - || true; }
TAGS="latest 1.5.0 1.4.10 1.4.2 1.4.1 1.3.0 <none> mine"; I=ghcr.io/rex57/tecbase
ready; is "old images" 0 "$(run env FAKE_TAGS="$TAGS" FAKE_LATEST=1.4.0 bash "$TECBASE" update 1.5.0)"; is "old images: those that go" "$I:latest $I:1.4.1 $I:1.3.0" "$(removed)"
has "old images: only TecBase's are listed" "docker image ls --format {{.Tag}} $I" "$T/calls"
ready; is "old images, latest is the new one" 0 "$(ask_update y FAKE_TAGS="$TAGS" FAKE_LATEST=1.5.0)"; is "old images, latest is the new one: it stays" "$I:1.4.1 $I:1.3.0" "$(removed)"
ready; is "an old image that stays" 0 "$(run env FAKE_TAGS="1.4.1 1.3.0" FAKE_FAIL_AT="image rm" bash "$TECBASE" update 1.5.0)"; has "an old image that stays: the log" "The old image $I:1.4.1 stays on the disk" "$LOGF"; is "an old image that stays: the next one" "$I:1.4.1 $I:1.3.0" "$(removed)"
is "an old image that stays: the version" 1.5.0 "$(version)"
# an image with no name: a later latest took it (F13); after "n" the pulled latest goes, so it cannot become one
ready; is "images with no name" 0 "$(run env FAKE_TAGS="1.5.0 1.4.2" FAKE_NO_NAME="aaa bbb" bash "$TECBASE" update 1.5.0)"; is "images with no name: they go" "aaa bbb" "$(removed)"; has "images with no name: only TecBase's are listed" "docker image ls -q --filter dangling=true $I" "$T/calls"
ready; is "images with no name, a failed update" 1 "$(run env FAKE_NO_NAME="aaa" FAKE_NEW_BROKEN=1 bash "$TECBASE" update 1.5.0)"; is "images with no name, a failed update: they stay" "" "$(removed)"
ready; is "update, n" 1 "$(ask_update n FAKE_LATEST=1.5.0)"; is "update, n: the pulled image goes" "$I:latest" "$(removed)"
ready; is "update, n, the image does not go" 1 "$(ask_update n FAKE_LATEST=1.5.0 FAKE_FAIL_AT="image rm")"; has "update, n, the image does not go: the line" "Nothing changed." "$T/out"
ready; is "update, n, an image of this server" 1 "$(ask_update n FAKE_LATEST=1.5.0 TECBASE_TEST_LOCAL_IMAGE=1)"; is "update, n, an image of this server: it stays" "" "$(removed)"
# Caddy (F14): a newer image before the stop; with none, the update goes on
ready; is "update, Caddy" 0 "$(run bash "$TECBASE" update 1.5.0)"; is "update, Caddy: pulled before the stop" "pull caddy:2 stop caddy odoo" "$(grep -oE '(pull caddy:2| stop caddy odoo)$' "$T/calls" | sed 's/^ //' | paste -sd' ' -)"; is "update, Caddy: not said" "" "$(grep Caddy "$T/out" || true)"
ready; is "update, no newer Caddy" 0 "$(run env FAKE_NO_CADDY=1 bash "$TECBASE" update 1.5.0)"; is "update, no newer Caddy: one line" 1 "$(grep -c "^Cannot get a newer Caddy: the update goes on with the one on this server" "$T/out" || true)"; has "update, no newer Caddy: updated" "Updated from TecBase 1.4.2 to 1.5.0" "$T/out"
ready; is "images cannot be listed" 0 "$(run env FAKE_FAIL_AT="image ls" bash "$TECBASE" update 1.5.0)"
for e in FAKE_NEW_BROKEN=1 FAKE_BROKEN=updated; do ready; is "old images, a failed update, $e" 1 "$(run env FAKE_TAGS="$TAGS" "$e" bash "$TECBASE" update 1.5.0)"; is "old images, a failed update, $e: all stay" "" "$(removed)"; done
# the tecbase command (D17): that of the new image takes the place of the old one, after the new version answers and the old data has gone
newer_command() { ready; echo "echo new" > "$T/command"; rm -f "$T/held"; ln "$C" "$T/held"; /bin/chown 1234 "$C" 2> /dev/null || true; owner="$(owner_of)"; } # held: the file that a running command still reads
owner_of() { ls -ln "$C" | awk '{print substr($1, 1, 10), $3, $4}'; }
asked() { grep -oE '(--entrypoint cat .*|drop database tecbase_old with)' "$T/calls" | sed 's/ .usr.*//' | paste -sd' ' - || true; }
command_is() { is "$1: the command" "echo $2" "$(cat "$C")"; is "$1: its owner and mode" "$owner" "$(owner_of)"; is "$1: no file beside it" "tecbase" "$(ls "$T/sys/usr/local/bin")"; }
TOO="The tecbase command is now that of TecBase"; STAYS="The tecbase command stays as it was"
newer_command; is "a newer command" 0 "$(run bash "$TECBASE" update 1.5.0)"; command_is "a newer command" new; is "a newer command: the mode" "-rwxr-x---" "${owner%% *}"
is "a newer command: the running one reads its old file to the end" "echo old" "$(cat "$T/held")"
is "a newer command: after the old data went, from the new image" "drop database tecbase_old with --entrypoint cat $I:1.5.0" "$(asked)"
is "a newer command: the last lines" "Updated from TecBase 1.4.2 to 1.5.0: it answers at https://erp.example.com|$TOO 1.5.0 too." "$(tail -2 "$T/out" | paste -sd'|' -)"
newer_command; cp "$C" "$T/command"; is "the same command" 0 "$(run bash "$TECBASE" update 1.5.0)"; is "the same command: no line" "" "$(grep "tecbase command" "$T/out" || true)"; command_is "the same command" old
# the image has no command, an empty one, a broken one, or docker fails in the middle: the old one stays, and the update is good
for bad in none empty broken half; do
    newer_command; e=X=1
    case $bad in none) rm "$T/command" ;; empty) : > "$T/command" ;; broken) echo "if then" > "$T/command" ;; half) e="FAKE_FAIL_AT=--entrypoint cat" ;; esac
    is "the image's command: $bad" 0 "$(run env "$e" bash "$TECBASE" update 1.5.0)"; command_is "the image's command: $bad" old; is "the image's command: $bad: the version" 1.5.0 "$(version)"
    has "the image's command: $bad: the update" "Updated from TecBase 1.4.2 to 1.5.0" "$T/out"
    is "the image's command: $bad: one line" 1 "$(grep -c "^$STAYS.* To get the newest one: curl -fsSL https://raw.githubusercontent.com/Rex57/tecbase-prototype/main/deploy/install.sh | sudo bash$" "$T/out" || true)"
done
# the newest version runs already: its command is still compared, with that of the running image
for c in update "update 1.4.2"; do
    newer_command; is "$c, only the command differs" 0 "$(run bash "$TECBASE" $c)"; command_is "$c, only the command differs" new
    has "$c, only the command differs: the line" "already runs TecBase 1.4.2" "$T/out"; has "$c, only the command differs: what changed" ". $TOO 1.4.2 too." "$T/out"; is "$c, only the command differs: not said" "" "$(grep "Nothing changed" "$T/out" || true)"
    is "$c, only the command differs: from the running image" "--entrypoint cat $I:1.4.2" "$(asked)"; is "$c, only the command differs: no stop" "" "$(rcalls)"
    newer_command; cp "$C" "$T/command"; is "$c, nothing differs" 0 "$(run bash "$TECBASE" $c)"; has "$c, nothing differs: the line" ". Nothing changed." "$T/out"; command_is "$c, nothing differs" old
done
newer_command; rm "$T/command"; is "update, the running image has no command" 0 "$(run bash "$TECBASE" update)"; has "update, the running image has no command: the line" "$STAYS" "$T/out"; command_is "update, the running image has no command" old
# a failed update, and each other command, leave it
for e in FAKE_FAIL_AT=--stop-after-init FAKE_NEW_BROKEN=1 FAKE_BROKEN=updated TECBASE_TEST_FAIL=placed TECBASE_TEST_FAIL=answers; do newer_command; is "a failed update, $e" 1 "$(run env "$e" bash "$TECBASE" update 1.5.0)"; command_is "a failed update, $e" old; is "a failed update, $e: not asked" "" "$(asked)"; done
for c in setup install backup restore; do
    newer_command
    case $c in
        setup) rc="$(run env FAKE_DB_EXISTS=1 bash "$TECBASE" setup "${ALL[@]}")" ;; install) rc="$(run bash "$TECBASE" install hr_holidays)" ;; backup) rc="$(run bash "$TECBASE" backup)" ;; restore) rc="$(restore y "$T/good.zip")" ;;
    esac
    is "$c: the command stays, exit code" 0 "$rc"; command_is "$c" old; is "$c: no command asked" "" "$(asked | grep cat || true)"
done
# a power loss after a call of an update or install (FAKE_KILL_AT), then each command: never a wrong version, never a lost change
cut_after() { # cut_after <the call> <command>
    ready; rm -f "$T/pid"; set -m; FAKE_KILL_AT="$1" bash "$TECBASE" $2 > "$T/out" 2>&1 < /dev/null & pid=$!; set +m; echo "$pid" > "$T/pid"; rc=0; wait "$pid" 2> /dev/null || rc=$?; is "$2, a power loss after [$1]" 137 "$rc"
}
settled() { # settled <what> <before|after>: whose data is in use, with its version
    case "$2 $1" in before*) is "$1: the data" "before/before 1.4.2" "$(in_place) $(version)" ;; *update*) is "$1: the data" "updated/updated 1.5.0" "$(in_place) $(version)" ;; *) is "$1: the data" "installed/installed 1.4.2" "$(in_place) $(version)" ;; esac
}
TO_BEFORE="run tecbase backup (it starts TecBase and saves the data)"
for c in "update 1.5.0" "install hr_holidays"; do
    kind="${c%% *}"; row="$([ "$kind" = update ] && echo Update || echo Install)"
    for p in "before stop caddy odoo" "before db dump" "before /tmp/backup.zip:ro" "before --stop-after-init" "before run -d" "before rename to tecbase_old;" "before mkdir -p tecbase " "after up -d" "after /web/login" "after drop database tecbase_old"; do
        want="${p%% *}" at="${p#* }"
        [ "$at" != /web/login ] || at="#$(($(ready; run bash "$TECBASE" $c > /dev/null; grep '^docker ' "$T/calls" | awk '/web\/login/ {n = NR} END {print n}')))#"
        cut_after "$at" "$c"; w="$c, cut after [${p#* }]"
        before="$(in_place; left; version; cat "$O/restore-cut" 2>&1 || true)"; run bash "$TECBASE" status > /dev/null
        is "$w, status: no restore" "" "$(grep 'tecbase restore' "$T/out" || true)"; has "$w, status: the row" " $row " "$T/out"; is "$w, status: no change" "$before" "$(in_place; left; version; cat "$O/restore-cut" 2>&1 || true)"
        [ ! -e "$T/stopped" ] || has "$w, status: what to run" "$TO_BEFORE" "$T/out"
        is "$w, backup" 0 "$(run bash "$TECBASE" backup)"; settled "$w, backup" "$want"; clean "$w, backup"
        has "$w, backup: which data" "An earlier $kind was cut. TecBase answers, and the data in use is whole: it is the data $([ "$want" = before ] && echo "from before" || echo after) the $kind, with TecBase $(version)." "$T/out"
    done
    for next in setup "update 1.6.0" "install hr_holidays" "restore N" "restore y"; do # between the databases and the files, and after the new data answered
        for p in "before rename to tecbase_old;" "after drop database tecbase_old"; do
            cut_after "${p#* }" "$c"; w="$c, cut after [${p#* }], $next"; want="${p%% *}"
            case "$next" in
                setup) run env FAKE_DB_EXISTS=1 bash "$TECBASE" setup --version "$([ "$kind $want" = "update after" ] && echo 1.5.0 || echo 1.4.2)" "${ALL[@]}" > /dev/null; settled "$w" "$want" ;;
                "restore N") restore N "$T/good.zip" > /dev/null; settled "$w" "$want" ;;
                "restore y") is "$w" 0 "$(restore y "$T/good.zip")"; is "$w: the data" "restored/restored" "$(in_place)" ;;
                *) is "$w" 0 "$(run bash "$TECBASE" $next)" ;;
            esac; clean "$w"
        done
    done
done
# a power loss between the new data and its version in compose.yaml: the marker must not say "answered" yet (F6)
ready; rm -f "$T/pid"; set -m; FAKE_KILL_SYNC="$O/compose.next.yaml" bash "$TECBASE" update 1.5.0 > "$T/out" 2>&1 < /dev/null & pid=$!; set +m; echo "$pid" > "$T/pid"; rc=0; wait "$pid" 2> /dev/null || rc=$?
w="update, cut before compose.yaml names the new version"; is "$w" "137 1.4.2 updated/updated" "$rc $(version) $(in_place)"; is "$w, then backup" 0 "$(run bash "$TECBASE" backup)"; settled "$w, then backup" before; clean "$w, then backup"
# a power loss before the new command is in place: the old one is whole, and the next update puts the new one there
for p in "drop database tecbase_old" "--entrypoint cat"; do
    cut_after "$p" "update 1.5.0"; echo "echo new" > "$T/command"; owner="$(owner_of)"; is "cut after [$p]: the command" "echo old" "$(cat "$C")"
    is "cut after [$p], then update" 0 "$(run bash "$TECBASE" update 1.5.0)"; command_is "cut after [$p], then update" new; has "cut after [$p], then update: the line" "$TOO 1.5.0 too." "$T/out"; clean "cut after [$p], then update"
done
# a power loss while the backup of an update works: its container and its file go with the next command, whichever it is
for next in "setup" "restore N"; do
    cut_after "db dump" "update 1.5.0"; : > "$T/dumping"; ls "$BK" | grep 'part$' > "$T/dumping"
    if [ "$next" = setup ]; then run env FAKE_DB_EXISTS=1 bash "$TECBASE" setup "${ALL[@]}" > /dev/null; else restore N "$T/good.zip" > /dev/null; fi
    settled "update, cut in its backup, $next" before; clean "update, cut in its backup, $next"
done
# a power loss in the way back, after the old version is in compose.yaml and before the old data is in place
ready; run env FAKE_BROKEN=updated bash "$TECBASE" update 1.5.0 > /dev/null; at="$(grep '^docker ' "$T/calls" | awk "/datname = 'tecbase_old' and/ {n = NR} END {print n}")"
ready; rm -f "$T/pid"; set -m; FAKE_BROKEN=updated FAKE_KILL_AT="#$at#" bash "$TECBASE" update 1.5.0 > "$T/out" 2>&1 < /dev/null & pid=$!; set +m; echo "$pid" > "$T/pid"; rc=0; wait "$pid" 2> /dev/null || rc=$?
is "a power loss in the way back" "137 1.4.2 updated/updated" "$rc $(version) $(in_place)"; is "a power loss in the way back, then backup" 0 "$(run bash "$TECBASE" backup)"; settled "a power loss in the way back, then backup" before; clean "a power loss in the way back, then backup"
# the way back of a cut update fails: nothing goes on, nothing is lost, and the next try finishes
cut_after "rename to tecbase_old;" "update 1.5.0"
for c in backup setup "restore y" "update 1.5.0"; do
    case "$c" in "restore y") rc="$(restore y "$T/good.zip" FAKE_DEAD_AT="mv tecbase_old tecbase")" ;; *) rc="$(run env FAKE_DEAD_AT="mv tecbase_old tecbase" bash "$TECBASE" $c)" ;; esac
    is "a cut update, no way back, $c" 1 "$rc"; has "a cut update, no way back, $c: what to run" "To try again: tecbase backup" "$T/out"; is "a cut update, no way back, $c: both stay" "tecbase tecbase_old/tecbase tecbase_new" "$(left)"
done
is "a cut update, no way back, then backup" 0 "$(run bash "$TECBASE" backup)"; settled "a cut update, no way back, then backup" before
ready; echo "update 1.4.2 1.5.0" > "$O/restore-cut"; : > "$T/stopped"; is "a cut update, TecBase never answers" 1 "$(run env FAKE_NO_LOGIN=1 bash "$TECBASE" backup)"
has "a cut update, TecBase never answers: the line" "it is the data from before the update, with TecBase 1.4.2. To try again: tecbase backup" "$T/out"
# a power loss before the new data answered in place, and it never answers: the data from before comes back, after a "y" only
now() { date -u '+%F %H:%M UTC'; }
placed() { # at: the minute of the stop; a run that went over into the next minute is made again
    while at="$(now)"; ready; is "$1, a power loss once placed" 137 "$(run env TECBASE_TEST_KILL=placed bash "$TECBASE" $1 2> /dev/null)"; [ "$(now)" != "$at" ]; do :; done
}
other_backups() { # other_backups <the next command>: the question tells the time of the stop, not that of a backup that is there (N1)
    case "$1" in backup) : > "$BK/2099_01_01_00_00_00.dump.zip" ;; setup) rm -f "$BK"/*.zip "$BK"/*.info ;; *) rm -f "$BK"/*.zip; : > "$BK/kedai.dump.zip" ;; esac
}
at_tty() { # at_tty <answers> <env> <command...>: "<exit code>"
    local rc=0 a="$1" e="$2"; shift 2; [ "$1" != setup ] || set -- setup "${ALL[@]}"
    printf "$a" | env TECBASE_TEST_TTY=1 FAKE_DB_EXISTS=1 "$e" bash "$TECBASE" "$@" > "$T/out" 2>&1 || rc=$?; echo "$rc"
}
state() { in_place; left; version; cat "$O/restore-cut" 2>&1 || true; }
for c in "update 1.5.0" "install hr_holidays"; do
    kind="${c%% *}"; case "$kind" in update) bad=updated new=1.5.0 other="install hr_holidays" ;; *) bad=installed new=1.4.2 other="update 1.6.0" ;; esac
    for next in backup setup "$other"; do
        w="$c, placed and broken, $next"
        placed "$c"; other_backups "$next"; is "$w, y" 0 "$(at_tty 'y\n' FAKE_BROKEN=$bad $next)"; clean "$w, y"
        has "$w, y: the question" "TecBase $new does not answer. Go back to TecBase 1.4.2 and the data of $at? Every change after that is lost. [y/N]" "$T/out"
        has "$w, y: which data" "An earlier $kind was cut. TecBase answers, and the data in use is whole: it is the data from before the $kind, with TecBase 1.4.2." "$T/out"
        case "$next" in backup|setup) is "$w, y: the data" "before/before 1.4.2" "$(in_place) $(version)" ;; esac
        for how in n none; do
            placed "$c"; other_backups "$next"; before="$(state)"
            if [ $how = n ]; then rc="$(at_tty 'n\n' FAKE_BROKEN=$bad $next)"; elif [ "$next" = setup ]; then rc="$(run env FAKE_DB_EXISTS=1 FAKE_BROKEN=$bad bash "$TECBASE" setup "${ALL[@]}")"; else rc="$(run env FAKE_BROKEN=$bad bash "$TECBASE" $next)"; fi
            is "$w, $how" 1 "$rc"; is "$w, $how: no change" "$before" "$(state)"
            has "$w, $how: what to run" "To try again: tecbase backup (at a terminal, it asks whether to go back to TecBase 1.4.2 and the data of $at)" "$T/out"
        done
        is "$w, no terminal: no question" "" "$(grep '\[y/N\]' "$T/out" || true)"
    done
done
# a marker that an older command wrote has no time: the question names none (N1)
for c in "update 1.4.2 1.5.0" "install hr_holidays"; do
    kind="${c%% *}"; case "$kind" in update) bad=updated new=1.5.0; placed "update 1.5.0" ;; *) bad=installed new=1.4.2; placed "$c" ;; esac
    echo "$c answered" > "$O/restore-cut"; before="$(state)"
    is "$c, a marker with no time, no terminal" 1 "$(run env FAKE_BROKEN=$bad bash "$TECBASE" backup)"; is "$c, a marker with no time, no terminal: no change" "$before" "$(state)"
    has "$c, a marker with no time, no terminal: what to run" "whether to go back to TecBase 1.4.2 and the data from before the $kind)" "$T/out"
    is "$c, a marker with no time, y" 0 "$(at_tty 'y\n' FAKE_BROKEN=$bad backup)"; settled "$c, a marker with no time, y" before; clean "$c, a marker with no time, y"
    has "$c, a marker with no time, y: the question" "TecBase $new does not answer. Go back to TecBase 1.4.2 and the data from before the $kind? Every change after that is lost. [y/N]" "$T/out"
done
# after a cut whose old data does not answer, an update to the version that is here does not say that all is well (N2)
for m in "update 1.4.2 1.5.0" "update 1.4.2 1.5.0 2026-12-18T15:04Z" "install hr_holidays 2026-12-18T15:04Z"; do for c in update "update 1.4.2"; do
    ready; echo "$m" > "$O/restore-cut"; : > "$T/stopped"; w="$c, TecBase does not answer after a cut [$m]"
    is "$w" 1 "$(run env FAKE_NO_LOGIN=1 bash "$TECBASE" $c)"; has "$w: the line" "TecBase does not answer: see tecbase logs" "$T/out"
    is "$w: not said" "" "$(grep -E 'Nothing changed|already runs' "$T/out" || true)"; is "$w: the marker stays" "$m" "$(cat "$O/restore-cut")"
done; done
# the running version itself is broken: an update is the way to the repaired one, after a "y"
DOWN_Q="TecBase does not answer now. Update anyway? [y/N]"
ready; is "update of a broken version, y" 0 "$(at_tty 'y\n' FAKE_BROKEN=before update 1.5.0)"; done_ok "update of a broken version, y" updated 1.5.0 "login drop-new stop dump load update $NEWSTEPS"; has "update of a broken version, y: the question" "$DOWN_Q" "$T/out"; has "update of a broken version, y: the line" "Updated from TecBase 1.4.2 to 1.5.0" "$T/out"
ready; before="$(files_now)"; is "update of a broken version, n" 1 "$(at_tty 'n\n' FAKE_BROKEN=before update 1.5.0)"; has "update of a broken version, n: the line" "Nothing changed." "$T/out"; is "update of a broken version, n: no file changed" "$before" "$(files_now)"; is "update of a broken version, n: no stop" "login" "$(rcalls)"
for e in FAKE_NEW_BROKEN=1 TECBASE_TEST_FAIL=placed FAKE_FAIL_AT=--stop-after-init; do
    ready; is "update of a broken version that fails, $e" 1 "$(FAKE_BROKEN=before at_tty 'y\n' "$e" update 1.5.0)"; settled "update of a broken version that fails, $e" before
    has "update of a broken version that fails, $e: the line" "The data from before the update is back. TecBase does not answer, and it did not answer before the update either: see tecbase logs. It is exactly the data of the moment it stopped, with TecBase 1.4.2. To try again: tecbase update 1.5.0" "$T/out"
    is "update of a broken version that fails, $e: nothing else stays" "tecbase/tecbase" "$(left)"; is "update of a broken version that fails, $e: no marker" "" "$(ls "$O" | grep restore-cut || true)"
done
for e in "update 1.5.0:select 1" "install hr_holidays:none"; do c="${e%%:*}"; ready; is "$c, a broken version, refused" 1 "$(FAKE_BROKEN=before at_tty 'y\n' FAKE_DEAD_AT="${e#*:}" $c)"; has "$c, a broken version, refused: the line" "starts only from a TecBase that answers. Nothing changed." "$T/out"; is "$c, a broken version, refused: no question" "" "$(grep '\[y/N\]' "$T/out" || true)"; is "$c, a broken version, refused: the data" "before/before" "$(in_place)"; done
# a power loss in such an update: the data is back, and the next update can still come in
cut_after "rename to tecbase_old;" "update 1.5.0"; is "update of a broken version, cut, again" 0 "$(at_tty 'y\n' FAKE_BROKEN=before update 1.5.0)"; settled "update of a broken version, cut, again" after; clean "update of a broken version, cut, again"
placed "update 1.5.0"; is "placed and broken, update, y: it goes on" 1 "$(at_tty 'y\n' FAKE_BROKEN=updated update 1.6.0)"; has "placed and broken, update, y: the new update" "To try again: tecbase update 1.6.0" "$T/out"; settled "placed and broken, update, y" before; clean "placed and broken, update, y"
placed "update 1.5.0"; rm -r "$T/fs/tecbase_old"; before="$(state)"; is "placed and broken, the old files are gone" 1 "$(at_tty 'y\n' FAKE_BROKEN=updated backup)"; is "placed and broken, the old files are gone: no question" "" "$(grep '\[y/N\]' "$T/out" || true)"; is "placed and broken, the old files are gone: no change" "$before" "$(state)"
# the old data does not answer either, or does not go back: nothing is dropped, and the next command goes on
placed "update 1.5.0"; is "placed, nothing answers" 1 "$(at_tty 'y\n' FAKE_NO_LOGIN=1 backup)"; is "placed, nothing answers: both stay" "before/before tecbase tecbase_new/tecbase tecbase_new 1.4.2" "$(in_place) $(left) $(version)"; is "placed, nothing answers, then backup" 0 "$(run bash "$TECBASE" backup)"; settled "placed, nothing answers, then backup" before
placed "update 1.5.0"; is "placed, no way back" 1 "$(printf 'y\n' | { rc=0; env TECBASE_TEST_TTY=1 FAKE_BROKEN=updated FAKE_DEAD_AT="mv tecbase_old tecbase" bash "$TECBASE" backup > "$T/out" 2>&1 || rc=$?; echo "$rc"; })"; is "placed, no way back: both stay" "tecbase tecbase_old/tecbase tecbase_old" "$(left)"; is "placed, no way back, then backup" 0 "$(run bash "$TECBASE" backup)"; settled "placed, no way back, then backup" before; clean "placed, no way back, then backup"
# each start had the version that fits its data
is "a wrong version served" "" "$(grep -E '^before 1\.[^4]|^updated 1\.4' "$T/versions" | sort -u || true)"
ready

# one command at a time changes the server; status and logs are free; the lock goes with its process, also after a kill -9
for first in setup backup restore update install; do
    rm -f "$T/calls"; fresh; echo y > "$T/answers"
    case "$first" in setup) at="pull ghcr" args=("${ALL[@]}") ;; backup) at="db dump" args=() ;; update) at="run -d" args=(1.5.0) ;; install) at="run -d" args=(hr_holidays) ;; *) at="--name tecbase-restore" args=("$T/b 1.zip") ;; esac
    set -m
    TECBASE_TEST_TTY=1 FAKE_DB_EXISTS=1 FAKE_SLEEP_AT="$at" bash "$TECBASE" "$first" ${args[@]+"${args[@]}"} > "$T/first" 2>&1 < "$T/answers" &
    pid=$!; set +m
    for _ in $(seq 100); do grep -q -- "$at" "$T/calls" 2>/dev/null && break; /bin/sleep 0.1; done
    for second in setup backup "restore x" "update 1.5.0" "install hr_holidays"; do
        is "$second while $first runs" 1 "$(run bash "$TECBASE" $second)"
        has "$second while $first runs: names it" "tecbase $first is running" "$T/out"
        is "$second while $first runs: one line" 1 "$(wc -l < "$T/out" | tr -d ' ')"
    done
    for free in status logs help; do run bash "$TECBASE" "$free" > /dev/null; is "$free while $first runs" "" "$(grep 'is running' "$T/out" || true)"; done
    kill -KILL -- "-$pid"; wait "$pid" 2>/dev/null || true
    run bash "$TECBASE" backup > /dev/null; is "after a kill -9 of $first: the lock is free" "" "$(grep 'is running' "$T/out" || true)"
done
# in all the tests above, TecBase never started with the database of one and the files of another
is "mixed data served" "" "$(awk -F/ '$1 != $2' "$T/served" | sort -u | paste -sd' ' -)"

# logs: Odoo's latest lines, 100 or the number given
rm -f "$T/calls"; is "logs" 0 "$(run bash "$TECBASE" logs)"
has "logs: Odoo's lines" "odoo log line" "$T/out"
has "logs: 100 lines" "logs --no-log-prefix --tail 100 odoo" "$T/calls"
run bash "$TECBASE" logs --lines 500 > /dev/null; has "logs --lines 500" "--tail 500 odoo" "$T/calls"
for bad in "--lines" "--lines x" "--lines -5" "500"; do is "logs $bad" 2 "$(run bash "$TECBASE" logs $bad)"; done
for c in status logs backup "restore x" "update 1.5.0" "install hr_holidays"; do is "$c, not root" 1 "$(run env FAKE_UID=1000 bash "$TECBASE" $c)"; has "$c, not root: the line" "must run as root" "$T/out"; done

# TECBASE_TEST_LOCAL_IMAGE (the GitHub deploy job): proxy mode with the image of this server, no token, no registry
server; is "proxy mode with a local image" 0 "$(run env TECBASE_TEST_LOCAL_IMAGE=1 bash "$TECBASE" setup --name X --owner-name Y --owner-email a@b.c --domain d.e --mode proxy)"
is "proxy mode with a local image: no registry" "" "$(grep -E '^docker (login|pull) ' "$T/calls" || true)"

# an upload can stop Odoo's dump: backup tries it again, up to 3 times, with no file and no container of the try before (v1.0.1, D11)
for n in 1 2 3; do
    server; run bash "$TECBASE" setup "${ALL[@]}" > /dev/null; rm -f "$T/calls"
    rc="$(run env FAKE_DUMP_FAILS="$n" bash "$TECBASE" backup)"; is "a dump that fails $n times: no container stays" "" "$(ls "$T" | grep dumping || true)"
    if [ "$n" = 3 ]; then
        is "a dump that fails each time: exit code, tries" "1 3" "$rc $(grep -c "db dump" "$T/calls")"
        has "a dump that fails each time: the line" "The backup failed" "$T/out"; is "a dump that fails each time: no file stays" "" "$(backups)"
    else
        is "a dump that fails $n times, then works: exit code, tries" "0 $((n + 1))" "$rc $(grep -c "db dump" "$T/calls")"
        zip="$(backups | grep 'zip$' || true)"; is "a dump that fails $n times, then works: the zip and its info file, nothing else" "$zip $zip.info" "$(backups | paste -sd' ' -)"
        is "a dump that fails $n times, then works: the zip is whole" "dump.sql manifest.json" "$(python3 -c 'import sys, zipfile; print(*sorted(zipfile.ZipFile(sys.argv[1]).namelist()))' "$BK/$zip" 2>&1 | tail -1)"
    fi
done

[ "$fail" = 0 ] && echo "tecbase check: ok"
exit "$fail"
