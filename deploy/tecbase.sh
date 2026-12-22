#!/usr/bin/env bash
# tecbase: the Host's command on a Business server (run 10, D3). Installed as /usr/local/bin/tecbase by deploy/install.sh.
# Usage: tecbase help. Test: bash deploy/tecbase.test.sh (TECBASE_SYSROOT puts the server's files under a scratch folder).
set -Eeuo pipefail
SYS="${TECBASE_SYSROOT:-}"
# On GitHub's server (run 10, F8): the TecBase image 2.4 GB, and 0.9 GB more while it downloads; Caddy and PostgreSQL 0.6 GB
SETUP_DISK_GB=15 # free before a first setup: the images, Docker and the swap file, and then one whole update
UPDATE_DISK_GB=5 # free before an update (one more image), and before a setup that runs again
CHANGE_TIMES=4   # an update or install takes so many times the size of the data: its backup, and the load of it
SWAP_BELOW_KB=4000000 # memory plus swap under about 4 GB: a swap file of 2 GB (PA lesson 6)
ANSWER_SECONDS="${TECBASE_TEST_ANSWER_SECONDS:-180}" # so long a wait for Odoo's answer goes on; the try that runs then may end
SETUP_OPTIONS='--name <Business name> --owner-name <name> --owner-email <email> --domain <domain> --mode public|proxy --token-file <file> [--logo <file>] [--demo] [--version <x.y.z>]'
DIR="$SYS/opt/tecbase"        # the server files, root only (D15)
LOG="$SYS/var/log/tecbase.log" # the output of each step; no secret goes in it
IMAGE=ghcr.io/rex57/tecbase   # the private image (D6); a release pushes <version> and latest (D16)
COMMAND="$SYS/usr/local/bin/tecbase"                  # this command on the server
IMAGE_COMMAND=/usr/local/share/tecbase/tecbase.sh     # in each image: the command of its release (Dockerfile)
ONE_LINE="curl -fsSL https://raw.githubusercontent.com/Rex57/tecbase-prototype/main/deploy/install.sh | sudo bash"
DB=tecbase
NEW=${DB}_new OLD=${DB}_old   # a restore: the backup loads as NEW; the old database is OLD until the restored one answers
CUT="$DIR/restore-cut"       # there while a restore, an update or an install runs, and after one that was cut: the path of the restore's backup,
                             # "update <from> <to> <time>" or "install <module> <time>" (the time of the stop), and then " answered" once the new data is in place and proven
NEXT="$DIR/compose.next.yaml" # an update: compose.yaml with the new version, until the new data is in place
BACKUPS="$SYS/var/backups/tecbase" # in the Odoo container: /var/lib/odoo/backups; the daily backup writes to its folder $DB

usage() {
    cat <<'EOF'
Usage: tecbase <command>

  help                 Show this help.                          tecbase --help
  setup                Set up the Business on this server.      tecbase setup
  status               Show the version, health and backups.    tecbase status
  update <version>     Update to the newest or a given version. tecbase update 1.0.1
  install <module>     Install an Odoo module.                  tecbase install hr_holidays
  backup               Make a backup now.                       tecbase backup
  restore <file>       Put a backup back.                       tecbase restore /var/backups/tecbase/<file>.zip
  logs                 Show Odoo's latest log lines.            tecbase logs --lines 500
EOF
}

say() { echo "$*" >&2; }
die() { say "$*"; exit 1; }
as_root() { [ "$(id -u)" = 0 ] || die "tecbase must run as root: run it with sudo."; }
free_gb() { df -Pk "$SYS/" | awk 'NR == 2 {print int($4 / 1024 / 1024)}'; }
lock() { # lock <command>: one command at a time changes the server; the lock goes with its process, also after a crash
    as_root
    mkdir -p "$SYS/run"
    exec 9>> "$SYS/run/tecbase.lock"
    flock -n 9 || die "tecbase $(cat "$SYS/run/tecbase.lock") is running: wait until it ends, then try again. Nothing changed."
    echo "$1" > "$SYS/run/tecbase.lock"
}
no_cut() { # no_cut <command>: what a cut restore left: whole data starts again and stays; no other command works on half of a swap
    # what a cut update or install left: the data from before it comes back, until the new data is in place and proven
    [ -e "$CUT" ] || return 0
    need_docker
    open_log
    local kind again line; kind="$(cut_kind)"; cut="$(cat "$CUT")"; cut="${cut% answered}"
    again="A restore was cut. Finish it first: tecbase restore $(cat "$CUT")"
    quiet docker rm -f tecbase-restore || true # its load can still run
    stop_backup # of an update or install
    quiet dc up -d db || die "PostgreSQL does not start: see $LOG."
    db_ready
    case "$(swap_state)" in
        whole) ;;
        half)
            [ "$kind" != restore ] || die "$again"
            step "Bring back the data from before the $kind that was cut"
            quiet dc stop caddy odoo && undo_change ||
                die "The data from before the $kind is still there, but not in place yet: see $LOG. To try again: tecbase backup" ;;
        *) die "$(a "$kind" A) was cut, and what it left cannot be read: see $LOG. Nothing changed." ;;
    esac
    if ! business_answers; then
        step "Start TecBase: an earlier $kind was cut"
        quiet dc up -d && health && business_answers || {
            [ "$kind" != restore ] || die "TecBase does not answer: see tecbase logs. A restore replaces every change since its backup. $again"
            local back="" # what go_back can ask
            # the data from before the update, whole again: `tecbase update` asks itself whether a newer version may repair it
            go_back || { [ "$1" = update ] && unproven && return 0; } || die "TecBase does not answer: see tecbase logs. An earlier $kind was cut, and the data in use is whole: $(cut_data) To try again: tecbase backup$back"
        }
    fi
    line="An earlier $kind was cut. TecBase answers, and the data in use is whole: $(cut_data)" # read before the clean-up
    drop_rest || say "The old data stays on the disk until the next restore: see $LOG."
    cut_over
    note "$line"; say "$line"
}
go_back() { # no_cut: the new data of a cut update or install does not answer. The data from before it comes back only after a "y": people can have worked on the new data
    [ "$(old_there)" = 1 ] && files "[ -e $OLD ]" || return 1
    local old data="the data from before the $kind"; old="$(recorded_version)"
    case "$cut" in update\ *) old="${cut#update }"; old="${old%% *}" ;; esac
    [[ ! "$cut" =~ \ ([0-9-]{10})T([0-9:]{5})Z$ ]] || data="the data of ${BASH_REMATCH[1]} ${BASH_REMATCH[2]} UTC" # a marker of an older command has no time
    back=" (at a terminal, it asks whether to go back to TecBase $old and $data)"
    confirm "TecBase $(recorded_version) does not answer. Go back to TecBase $old and $data? Every change after that is lost. [y/N]" || return 1
    back=""
    step "Bring back the data from before the $kind that was cut"
    quiet dc stop caddy odoo && undo_change || die "The data from before the $kind is still there, but not in place yet: see $LOG. To try again: tecbase backup"
    quiet dc up -d && health && business_answers
}
cut_kind() { case "$(cat "$CUT" 2> /dev/null)" in update\ *) echo update ;; install\ *) echo install ;; *) echo restore ;; esac; }
unproven() { [ "$(cut_kind)" != restore ] && [[ "$(cat "$CUT")" != *" answered" ]]; } # an update or install whose new data nobody used yet
a() { case "$1" in restore) echo "${2:-a} restore" ;; *) echo "${2:-a}n $1" ;; esac; } # a <kind> [A]: "a restore", "an update"
mark() { echo "$1" > "$CUT.new"; chmod 600 "$CUT.new"; sync "$CUT.new"; mv "$CUT.new" "$CUT"; sync "$DIR"; } # after a power loss: the old marker or the new one, whole
cut_over() { rm -f "$CUT" "$NEXT"; sync "$DIR"; } # after a power loss, a marker that came back would ask for a restore over newer work
terminal() { [ -t 0 ] || [ -n "${TECBASE_TEST_TTY:-}" ]; }
open_log() { mkdir -p "$(dirname "$LOG")"; touch "$LOG"; chmod 600 "$LOG"; } # a chmod for each file: a default ACL of the folder wins over the umask
note() { echo "$(date '+%F %T') $*" >> "$LOG"; }
step() { echo "==> $*"; note "$*"; }
quiet() { "$@" >> "$LOG" 2>&1; } # a command whose output goes to the log only
apart="" # "setsid -w" from no_signals on: a Ctrl-C at the terminal goes to each process of our group, and docker heeds it
dc() { $apart docker compose -f "${compose:-$DIR/compose.yaml}" "$@"; }
registry() { [ "$mode" != test ] && [ -z "${TECBASE_TEST_LOCAL_IMAGE:-}" ]; } # no registry in the GitHub deploy job, which builds the image; setup's mode
pull() { # pull <tag> [<the end of the line when it fails>]
    local answer rc=0; answer="$(docker pull "$IMAGE:$1" 2>&1 < /dev/null)" || rc=1
    note "$answer"; [ "$rc" = 0 ] || die "Cannot get the image $IMAGE:$1: $(tail -1 <<< "$answer").${2:-}"
}
newer() { [ "$1" != "$2" ] && [ "$(printf '%s\n' "$1" "$2" | sort -V | tail -1)" = "$1" ]; } # newer <x.y.z> <x.y.z>: the first is the newer one
image_version() { docker image inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$IMAGE:$1" 2>> "$LOG" | sed -n 's/^TECBASE_VERSION=//p'; }
release() { [[ "$1" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; }
confirm() { # confirm <question>: yes only for "y" typed at a terminal
    terminal || return 1
    local a=""; printf '%s ' "$1" >&2; read -r a || true; [ "$a" = y ] || [ "$a" = Y ]
}
put() { # put <file> <content>: mode 600; a file changed since the last setup is overwritten only after a "y", with a .bak (PA lesson 5)
    local f="$1"
    if [ -e "$f" ] && [ "$(cat "$f")" != "$2" ]; then
        if confirm "$f changed since the last setup. Overwrite it (the old one goes to $f.bak)? [y/N]"; then
            cp -p "$f" "$f.bak"
        else
            say "Kept $f as it is."; kept="$kept $f"; return 0
        fi
    fi
    (umask 077; printf '%s\n' "$2" > "$f"); chmod 600 "$f"
}
secret() { openssl rand -hex 16; }
question() { # question <prompt> [-s]: one answer into REPLY (-s: not shown); the end of the input stops setup with no change
    printf '%s' "$1" >&2
    IFS= read -r ${2:-} REPLY || { say ""; die "No answer: setup stopped, nothing changed."; }
    [ -z "${2:-}" ] || say ""
}
stopped() { # setup's EXIT trap
    trap '' PIPE
    local line="Setup stopped (the log: $LOG). Run \`tecbase setup\` to continue."
    note "$line"; echo "$line" >&3 || true # fd 3: the screen, also inside quiet
}
# A signal with no trap of its own runs the EXIT trap with $? = 0 (bash 5; bash 3.2 for TERM and HUP), and PIPE can run none: no line
on_signals() { trap 'exit 130' INT; trap 'exit 143' TERM; trap 'exit 129' HUP; trap 'exit 141' PIPE; }
no_signals() { trap '' INT TERM HUP PIPE; apart="setsid -w"; }
test_stop() { # test_stop <point>: the tests stop a command here, with a failure or as a power loss does
    [ "${TECBASE_TEST_KILL:-}" != "$1" ] || kill -KILL $$
    [ "${TECBASE_TEST_FAIL:-}" != "$1" ] || die "An injected failure (TECBASE_TEST_FAIL=$1)."
}

# The checks before any change (PA lesson 6): each failure is one line and exit 1.
checks() {
    as_root
    local id="" version="" pretty="an unknown system"
    if [ -r "$SYS/etc/os-release" ]; then
        id="$(. "$SYS/etc/os-release"; echo "${ID:-}")"; version="$(. "$SYS/etc/os-release"; echo "${VERSION_ID:-}")"
        pretty="$(. "$SYS/etc/os-release"; echo "${PRETTY_NAME:-$id $version}")"
    fi
    case "$id $version" in
        "ubuntu 24.04"|"ubuntu 26.04") ;; # the deploy job runs on each of them
        *) die "TecBase needs Ubuntu 24.04 or 26.04; this server runs $pretty." ;;
    esac
    local free; free="$(free_gb)"
    local need="$SETUP_DISK_GB"; [ ! -e "$DIR/compose.yaml" ] || need="$UPDATE_DISK_GB"
    [ "$free" -ge "$need" ] || die "TecBase needs $need GB of free disk on /; this server has $free GB."
    local port held by
    [ -e "$DIR/compose.yaml" ] || for port in 80 443; do # a re-run: our own Caddy holds them
        held="$(ss -Hltnp | awk -v port=":$port\$" '$4 ~ port' || true)"
        [ -n "$held" ] || continue
        by="$(grep -oE '"[^"]+",pid=[0-9]+' <<< "$held" | awk -F '"|=' '!seen[$2]++ {printf "%s%s (process %s)", sep, $2, $4; sep = ", "}' || true)" # each program once
        [ -z "$by" ] && by="; ss names no program" || by=" by $by"
        die "Port $port is in use$by: stop the program that uses it (sudo ss -ltnp 'sport = :$port' shows it)."
    done
}

swap_file() { # on a low memory, 2 GB
    local mem_kb; mem_kb="$(awk '/^(MemTotal|SwapTotal):/ {s += $2} END {print s}' "$SYS/proc/meminfo")"
    if [ "$mem_kb" -lt "$SWAP_BELOW_KB" ] && [ ! -e "$SYS/swapfile" ]; then
        say "Low memory: adding a swap file of 2 GB (/swapfile)."
        fallocate -l 2G "$SYS/swapfile"; chmod 600 "$SYS/swapfile"; mkswap "$SYS/swapfile" > /dev/null; swapon "$SYS/swapfile"
        echo "/swapfile none swap sw 0 0" >> "$SYS/etc/fstab"
    fi
}

trim() { local t="${1#"${1%%[![:space:]]*}"}"; echo "${t%"${t##*[![:space:]]}"}"; } # no spaces at the ends
host_name() { # host_name <domain>: labels of letters, digits and hyphens, and the last one is no number; else one line that says what is wrong
    set -- "${1//[$'\n\r']/ }"
    local LC_ALL=C label='[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?'
    [[ ! "$1" =~ ^($label\.)+[A-Za-z]([A-Za-z0-9-]*[A-Za-z0-9])?$ ]] || return 0
    case "$1" in
        *[!\ -~]*) say "The domain $1 has letters that a server cannot use: write its form that starts with xn-- (the page of your domain company shows it)." ;;
        *) say "$1 is not a domain such as erp.example.com: write it without https://, a path, a port or a space." ;;
    esac
    return 1
}
# Public mode: the domain must point at this server before Caddy asks for a certificate (PA lessons 1, 10): 3 tries, 30 s apart.
domain_check() {
    local ip try
    ip="$(curl -4fsS --max-time 10 https://api.ipify.org 2>/dev/null || true)"
    [ -n "$ip" ] || die "Cannot find this server's public address (https://api.ipify.org did not answer): check the internet access."
    for try in 1 2 3; do
        getent ahostsv4 "$1" | awk '{print $1}' | grep -xF "$ip" > /dev/null && return 0
        [ "$try" = 3 ] || { say "Waiting for $1 to point at $ip (try $try of 3, the next in 30 s)..."; sleep 30; }
    done
    die "$1 does not point at this server. Add this DNS record, wait a few minutes, then run \`tecbase setup\` again:  $1  A  $ip"
}

# What this server has, from its files and its database
recorded_version() { sed -n "s|^    image: $IMAGE:||p" "$DIR/compose.yaml" 2>/dev/null || true; }
served_domain() { sed -nE 's|^(http://)?([^[:space:]{]+) \{$|\2|p' "$DIR/Caddyfile" | head -1; }
served_mode() {
    if grep -q '^http://' "$DIR/Caddyfile"; then echo proxy; elif grep -q 'tls internal' "$DIR/Caddyfile"; then echo test; else echo public; fi
}
sql() { dc exec -T db psql -U odoo -d "${2:-$DB}" -tAc "$1" < /dev/null; } # sql <statement> [<database>]

FILES="secrets settings odoo.conf Caddyfile compose.yaml" # of /opt/tecbase, in the order setup writes them
content() { # content <file of FILES>: what setup writes there, from its answers, passwords and version
    case "$1" in
        secrets) echo "POSTGRES_PASSWORD=$db_password
PGPASSWORD=$db_password" ;;
        settings) (LC_ALL=C; printf '%s=%q\n' NAME "$name" OWNER_NAME "$owner_name" OWNER_EMAIL "$owner_email" DOMAIN "$domain" MODE "$mode") ;; # %q follows the locale
        odoo.conf) echo "[options]
addons_path = /mnt/extra-addons,/mnt/oca
data_dir = /var/lib/odoo
admin_passwd = $admin_password
db_name = $DB
dbfilter = ^$DB\$
list_db = False
proxy_mode = True
http_interface = 0.0.0.0" ;; # Odoo 20 listens on 127.0.0.1 by default, out of Caddy's reach; no port is published
        Caddyfile)
            case "$mode" in
                public) echo "{
	email $owner_email
}
$domain {
	reverse_proxy odoo:8069
}" ;;
                test) echo "$domain {
	tls internal
	reverse_proxy odoo:8069
}" ;;
                proxy) echo "{
	servers {
		trusted_proxies static 0.0.0.0/0 ::/0
	}
}
http://$domain {
	reverse_proxy odoo:8069
}" ;;
            esac ;;
        compose.yaml) echo "# TecBase for one Business, written by tecbase setup.
name: tecbase
x-logging: &logging
  driver: json-file
  options: {max-size: 10m, max-file: '5'}
services:
  db:
    image: postgres:17
    restart: always
    environment: {POSTGRES_USER: odoo, POSTGRES_DB: postgres}
    env_file: secrets
    volumes: [db:/var/lib/postgresql/data]
    logging: *logging
  odoo:
    image: $IMAGE:$version
    restart: unless-stopped # what a command stopped stays stopped after a reboot, also in a restore that a power loss cut
    depends_on: [db]
    entrypoint: [odoo]
    environment: {PGHOST: db, PGUSER: odoo}
    env_file: secrets
    volumes: [odoo:/var/lib/odoo, $BACKUPS:/var/lib/odoo/backups, ./odoo.conf:/etc/odoo/odoo.conf:ro]
    logging: *logging
  caddy:
    image: caddy:2
    restart: unless-stopped
    depends_on: [odoo]
    ports: ['80:80', '443:443']
    volumes: [./Caddyfile:/etc/caddy/Caddyfile:ro, caddy:/data]
    logging: *logging
volumes: {db: {}, odoo: {}, caddy: {}}" ;;
    esac
}

setup() {
    local name="" owner_name="" owner_email="" domain="" mode="" token_file="" logo="" demo="" version=""
    while [ $# -gt 0 ]; do
        case "$1" in
            --name) name="${2-}"; shift ;;
            --owner-name) owner_name="${2-}"; shift ;;
            --owner-email) owner_email="${2-}"; shift ;;
            --domain) domain="${2-}"; shift ;;
            --mode) mode="${2-}"; shift ;;
            --token-file) token_file="${2-}"; shift ;;
            --logo) logo="${2-}"; shift ;;
            --version) version="${2-}"; shift; [ -n "$version" ] || { say "tecbase setup: --version is a release such as 1.2.3."; exit 2; } ;;
            --demo) demo=1 ;;
            *) say "tecbase setup: unknown option $1. Options: $SETUP_OPTIONS"; exit 2 ;;
        esac
        shift
    done
    ! command -v docker > /dev/null 2>&1 || need_docker # with none, setup installs it
    case "$mode" in ""|public|proxy|test) ;; *) say "tecbase setup: --mode is public or proxy."; exit 2 ;; esac
    [ -z "$version" ] || release "$version" || { say "tecbase setup: --version is a release such as 1.2.3."; exit 2; }
    [ -z "$token_file" ] || [ -r "$token_file" ] || { say "tecbase setup: cannot read the token file $token_file."; exit 2; }
    [ -z "$logo" ] || [ -r "$logo" ] || { say "tecbase setup: cannot read the logo file $logo."; exit 2; }
    domain="$(trim "$domain")"; [ -z "$domain" ] || host_name "$domain" || exit 2
    local token="" ask=""
    if [ -z "$name" ] || [ -z "$owner_name" ] || [ -z "$owner_email" ] || [ -z "$domain" ] || [ -z "$mode" ] ||
        { [ -z "$token_file" ] && registry; }; then
        terminal || { say "No terminal to ask the questions: give every answer as an option: tecbase setup $SETUP_OPTIONS"; exit 2; }
        ask=1
    fi
    checks
    # The questions of D2, one at a time; an option given is not asked
    while [ -z "$name" ]; do question "Business name (it shows on the login page and on invoices): "; name="$REPLY"; done
    while [ -z "$owner_name" ]; do question "Owner's full name: "; owner_name="$REPLY"; done
    while [ -z "$owner_email" ]; do question "Owner's email (the owner logs in with it): "; owner_email="$REPLY"; done
    while [ -z "$domain" ]; do question "Domain of this Business, such as erp.example.com: "; domain="$(trim "$REPLY")"; [ -z "$domain" ] || host_name "$domain" || domain=""; done
    while [ -z "$mode" ]; do
        say "How does the internet reach this server?"
        say "  1) public: the domain points at this server, and the server gets its own HTTPS certificate"
        say "  2) proxy: a proxy or a tunnel in front of this server gives the HTTPS"
        question "Choose 1 or 2: "
        case "$REPLY" in 1|public) mode=public ;; 2|proxy) mode=proxy ;; esac
    done
    [ "$mode" != public ] || domain_check "$domain"
    if [ -n "$ask" ]; then
        until [ -n "$logo" ]; do
            question "Logo file, PNG or JPG (press Enter for none): "; logo="$REPLY"
            [ -n "$logo" ] || break
            [ -r "$logo" ] || { say "Cannot read the logo file $logo."; logo=""; }
        done
        if [ -z "$demo" ]; then question "Add demo data? Only for a trial, never for a real Business [y/N]: "; case "$REPLY" in y|Y) demo=1 ;; esac; fi
        while [ -z "$token_file" ] && registry && [ -z "$token" ]; do question "Registry token (it does not show as you type): " -s; token="$REPLY"; done
        say ""
        say "Business name:  $name"
        say "Owner:          $owner_name <$owner_email>"
        say "Address:        https://$domain ($mode)"
        say "Logo:           ${logo:-none}"
        say "Demo data:      $([ -n "$demo" ] && echo yes || echo no)"
        confirm "Set up now? [y/N]" || { say "Nothing changed."; exit 1; }
    fi
    [ -z "$token_file" ] || token="$(cat "$token_file")"
    local db_password admin_password
    db_password="$(sed -n 's/^PGPASSWORD=//p' "$DIR/secrets" 2>/dev/null || true)"; [ -n "$db_password" ] || db_password="$(secret)"
    admin_password="$(sed -n 's/^admin_passwd = //p' "$DIR/odoo.conf" 2>/dev/null || true)"; [ -n "$admin_password" ] || admin_password="$(secret)"
    # A re-run keeps the version of this server: only `tecbase update` goes to a newer one
    local runs; runs="$(recorded_version)"; [ -n "$version" ] || version="$runs"
    if [ -n "$runs" ] && [ "$version" != "$runs" ]; then # before the database is whole, another version is free
        open_log; quiet dc up -d --no-recreate db || die "PostgreSQL does not start: see $LOG. Nothing changed."
        db_ready
        local state; state="$(base_state 2>> "$LOG")" || die "The database does not answer: see $LOG. Nothing changed."
        [ "$state" != installed ] || die "This server runs TecBase $runs. Its data goes to another version only with: tecbase update $version. Nothing changed."
    fi
    local f differ=""
    for f in $FILES; do
        [ ! -e "$DIR/$f" ] || [ "$(cat "$DIR/$f")" = "$(content "$f")" ] || differ="$differ $DIR/$f"
    done
    [ -z "$differ" ] || terminal ||
        die "Nothing changed: these files differ from the answers given:$differ. Run \`tecbase setup\` at a terminal to overwrite them."
    swap_file
    open_log
    exec 3>&2
    trap 'rc=$?; [ "$rc" = 0 ] || stopped' EXIT
    on_signals

    if ! command -v docker > /dev/null 2>&1; then
        step "Install Docker"
        curl -fsSL https://get.docker.com | quiet sh 9>&- # no service it starts keeps our lock
    fi
    if [ -n "$token" ]; then
        step "Log in to the image registry"
        local tries=0 answer
        until answer="$(printf '%s\n' "$token" | docker login ghcr.io -u Rex57 --password-stdin 2>&1)"; do # the token stays in Docker's root-only file
            note "$answer"
            case "$answer" in *denied*|*nauthorized*) say "The registry refused the token." ;; *) die "Cannot log in to the registry: $(tail -1 <<< "$answer")" ;; esac
            tries=$((tries + 1)); [ "$tries" -le 3 ] && terminal || exit 1
            printf 'Registry token (it does not show as you type): ' >&2; IFS= read -rs token || { say ""; exit 1; }; say ""
        done
    fi
    step "Get the TecBase image"
    if [ -z "$version" ]; then # the newest release: latest, named by its exact version (D16)
        ! registry || pull latest
        version="$(image_version latest)"
        release "$version" || die "The image $IMAGE:latest has no release version (TECBASE_VERSION=$version)."
        quiet docker tag "$IMAGE:latest" "$IMAGE:$version"
    else
        ! registry || pull "$version"
    fi
    local odoo_uid; odoo_uid="$(docker run --rm --entrypoint id "$IMAGE:$version" -u)"

    step "Write $DIR"
    mkdir -p "$DIR" "$BACKUPS"; chmod 700 "$DIR" "$BACKUPS"
    chown "$odoo_uid" "$BACKUPS"
    local kept=""
    for f in $FILES; do put "$DIR/$f" "$(content "$f")"; done
    . "$DIR/settings"; name="$NAME" owner_name="$OWNER_NAME" owner_email="$OWNER_EMAIL" version="$(recorded_version)" # a kept file wins over the new answers
    chown "$odoo_uid" "$DIR/odoo.conf" # Odoo runs as its own user in the container; the folder stays root only

    step "Start PostgreSQL"
    quiet dc up -d db
    quiet dc stop caddy odoo # a re-run: `odoo -i` needs Odoo stopped, and both read a changed file only when they start
    db_ready

    step "Make the database $DB"
    test_stop db
    local base; base="$(base_state)"
    if [ "$base" != installed ]; then # new, or an init that stopped half way: made again
        secret > "$DIR/first-password.new"; chmod 600 "$DIR/first-password.new"; mv "$DIR/first-password.new" "$DIR/first-password"
        quiet dc run --rm -T odoo db init --force --country MY --username "$owner_email" ${demo:+--with-demo} "$DB"
    fi
    step "Install TecBase"
    quiet dc run --rm -T odoo -d "$DB" -i tecbase --stop-after-init
    step "Set the company and the owner"
    local password=""; [ ! -e "$DIR/first-password" ] || password="$(cat "$DIR/first-password")"
    local logo_mount=""; [ -z "$logo" ] || logo_mount="$(cd "$(dirname "$logo")" && pwd)/$(basename "$logo"):/tmp/logo:ro"
    quiet dc run --rm -T -e TB_NAME="$name" -e TB_OWNER="$owner_name" ${logo_mount:+-v "$logo_mount"} odoo shell -d "$DB" <<EOF
import base64, os
owner = env.ref("base.user_admin")
owner.name = os.environ["TB_OWNER"]
if "$password":
    owner.password = "$password"
env.company.name = os.environ["TB_NAME"]
if os.path.exists("/tmp/logo"):
    env.company.logo = base64.b64encode(open("/tmp/logo", "rb").read())
env.cr.commit()
EOF
    step "Start TecBase"
    quiet dc up -d
    health && business_answers || die "Odoo does not answer: see tecbase logs."

    local login; login="$(sql "select login from res_users where id = (select res_id from ir_model_data where module = 'base' and name = 'user_admin')")"
    echo "TecBase $version is ready: https://$(served_domain) ($(served_mode) mode)"
    echo "Owner login: $login"
    [ -z "$kept" ] || echo "Kept from the last setup, as you answered:$kept"
    if [ -n "$password" ]; then
        echo "First password (shown once; change it after the first login): $password"
        rm -f "$DIR/first-password"
    else
        echo "First password: shown at the first setup."
    fi
}

base_state() { # "installed" for a whole database; nothing for none, or for an init that stopped half way; a failure when PostgreSQL does not say
    local got
    got="$(pg "select count(*) from pg_database where datname = '$DB'")" || return 1
    [ "$got" = 1 ] || return 0
    got="$(sql "select to_regclass('ir_module_module') is not null")" || return 1
    [ "$got" = t ] || return 0
    sql "select state from ir_module_module where name = 'base'"
}
db_ready() { # up to 60 tries, 1 s apart
    local n=0
    until dc exec -T db pg_isready -q -U odoo > /dev/null 2>&1 < /dev/null; do
        n=$((n + 1)); [ "$n" -lt 60 ] || die "PostgreSQL does not start: see $LOG."; sleep 1
    done
}
odoo_answers() { # Odoo's /web/health from the Caddy container, the way of a visitor's request
    dc exec -T caddy wget -q -T 5 -O /dev/null http://odoo:8069/web/health > /dev/null 2>&1 < /dev/null # setup's answers can be on our input
}
health() { # up to 90 tries, 2 s apart, and ANSWER_SECONDS: a try against a dead container takes seconds too
    local n=0 end=$((SECONDS + ANSWER_SECONDS))
    until odoo_answers; do
        n=$((n + 1)); [ "$n" -lt 90 ] && [ "$SECONDS" -lt "$end" ] || return 1; sleep 2
    done
}

docker_runs() { docker info > /dev/null 2>&1 < /dev/null; }
need_docker() { docker_runs || die "Docker does not run: see sudo systemctl status docker. Nothing changed."; }
is_set_up() { # is_set_up [status]: status shows what it can without Docker
    as_root
    [ -e "$DIR/compose.yaml" ] || die "TecBase is not set up on this server: run \`tecbase setup\`."
    open_log 2> /dev/null || [ "${1:-}" != status ] || LOG=/dev/null # a read-only disk: status and logs go on; another command stops at its first note
    [ "${1:-}" = status ] || need_docker
}

row() { printf '%-8s %-12s %s\n' "$@"; } # row ok|warning <part> <text>
status() { # exit 1 only when a person cannot log in: Docker does not run, or Odoo does not answer
    is_set_up status
    local rc=0 version domain mode docker=""
    if docker_runs; then docker=1; else row warning Docker "does not run: see sudo systemctl status docker"; rc=1; fi
    [ -z "$docker" ] || odoo_rows
    domain="$(served_domain)"; mode="$(served_mode)"
    row ok Address "https://$domain ($mode mode)"
    [ -z "$docker" ] || certificate_status
    backup_status
    [ ! -e "$CUT" ] || case "$(swap_state)" in
        half) if [ "$(cut_kind)" = restore ]; then row warning Restore "a restore runs now, or it was cut: to finish it, run tecbase restore $(cat "$CUT")"
              else cut_row; fi ;;
        whole) if business_answers; then row ok "$(title)" "$(a "$(cut_kind)") runs now, or an earlier one was cut; the data in use is whole"; else cut_row; fi ;;
        *) cut_row ;; # not known now, such as PostgreSQL that still starts: tecbase backup waits for it
    esac
    local free size need="$UPDATE_DISK_GB" least="at least "; free="$(free_gb)"
    if [ -n "$docker" ] && size="$(data_size)"; then need=$((need + $(need_gb $((size * CHANGE_TIMES))))) least=""; fi
    if [ "$free" -ge "$need" ]; then row ok Disk "$free GB free"; else row warning Disk "$free GB free: an update needs $least$need GB"; fi
    case "$(sql "select count(*) from ir_mail_server where active" 2>/dev/null || true)" in
        "") row warning Email "unknown: the database does not answer" ;;
        0) row warning Email "no outgoing email server: set one in Odoo's Settings" ;;
        *) row ok Email "an outgoing email server is set" ;;
    esac
    return "$rc"
}
odoo_rows() { # status's
    version="$(dc exec -T odoo printenv TECBASE_VERSION 2>/dev/null < /dev/null || true)"
    if [ -n "$version" ]; then row ok Version "TecBase $version"; else row warning Version "TecBase $(recorded_version) (stopped)"; fi
    if business_answers; then row ok Odoo "answers"; else row warning Odoo "does not answer: see tecbase logs"; rc=1; fi
}
title() { case "$(cut_kind)" in update) echo Update ;; install) echo Install ;; *) echo Restore ;; esac; }
cut_row() {
    local keep="keep the data in use"; ! unproven || keep="go on with the data from before it"
    row warning "$(title)" "$(a "$(cut_kind)") runs now, or it was cut: to $keep, run tecbase backup (it starts TecBase and saves the data)"
}
certificate_status() { # the certificate that Caddy gives for the domain
    [ "$mode" != proxy ] || { row ok Certificate "the proxy in front of this server has it"; return 0; }
    local pem end margin=604800 # Caddy renews weeks before the end: 7 days left is late
    [ "$mode" != test ] || margin=0 # Caddy's own test certificate lives for hours
    pem="$(timeout 10 openssl s_client -connect 127.0.0.1:443 -servername "$domain" 2>/dev/null < /dev/null | openssl x509 2>/dev/null || true)"
    [ -n "$pem" ] || { row warning Certificate "none yet: see docker compose -f $DIR/compose.yaml logs caddy"; return 0; }
    end="$(openssl x509 -noout -enddate <<< "$pem")"; end="ends ${end#notAfter=}"
    if openssl x509 -noout -checkend "$margin" <<< "$pem" > /dev/null; then row ok Certificate "$end"; else row warning Certificate "$end: its renewal is late"; fi
}
backup_status() { # the newest backup by its name, a time in UTC (2026_12_18_02_00_00.dump.zip): the daily ones and those of `tecbase backup`
    local file last hours
    last="$(ls "$BACKUPS" "$BACKUPS/$DB" 2>/dev/null | grep -E '^[0-9_]{19}\.dump\.zip$' | sort | tail -1 || true)"
    [ -n "$last" ] || { row warning Backup "no backup yet"; return 0; }
    file="$BACKUPS/$last"; [ -e "$file" ] || file="$BACKUPS/$DB/$last"
    # a backup that failed half way leaves its file: a whole zip ends with its 22-byte end record, "PK" 5 6
    [ "$(tail -c 22 "$file" | head -c 4 | od -An -tx1 | tr -d ' \n')" = 504b0506 ] ||
        { row warning Backup "$last is not whole: a backup runs now, or it failed"; return 0; }
    hours=$((($(date +%s) - $(date -r "$file" +%s)) / 3600))
    if [ "$hours" -lt 48 ]; then row ok Backup "$last, $hours hours old"; else row warning Backup "$last, $hours hours old: no backup in the last 2 days"; fi
}

whole_backup() { # whole_backup <absolute file> [<options of docker compose run>]: Odoo's user can read it, each file in it is whole, and it holds a TecBase database
    # prints "<size unpacked, in bytes> <1: from a newer Odoo or newer TecBase modules than this server's, else 0> <its main company>"
    local at="$1"; shift
    dc run --rm -T --no-deps "$@" -v "$at:/tmp/backup.zip:ro" --entrypoint python3 odoo -c 'import ast, glob, json, re, sys, zipfile
import odoo.release
z = zipfile.ZipFile("/tmp/backup.zip")
m = json.loads(z.read("manifest.json"))
if z.testzip() is not None or "dump.sql" not in z.namelist() or "tecbase" not in m["modules"]:
    sys.exit(1)
number = lambda version: [int(n) for n in re.findall("[0-9]+", version or "")]
newer = number(m["version"]) > number(odoo.release.version)
for f in glob.glob("/mnt/*/*/__manifest__.py"): # an image of 1.0.0 has them in another folder
    newer = newer or number(m["modules"].get(f.split("/")[-2])) > number(ast.literal_eval(open(f).read())["version"])
columns, companies = [], {}
for line in z.open("dump.sql"): # the company with the lowest id: an updated row moves in its table
    if columns and line.startswith(b"\\."):
        break
    if columns:
        row = dict(zip(columns, line.decode().rstrip("\n").split("\t")))
        companies[int(row["id"])] = re.sub(r"\\(.)", lambda c: {"t": " ", "n": " ", "r": " "}.get(c[1], c[1]), row["name"])
    elif line.startswith(b"COPY public.res_company ("):
        columns = line.decode().split("(")[1].split(")")[0].split(", ")
company = companies[min(companies)] if companies else ""
sys.stdout.reconfigure(encoding="utf-8")
print(sum(i.file_size for i in z.infolist()), int(newer), "".join(c for c in company if c.isprintable()))' 2>> "$LOG" < /dev/null
}

backup() { # in the daily backup's format and name form, but above its folder: the daily clean-up does not delete it
    [ $# = 0 ] || { say "Usage: tecbase backup"; exit 2; }
    is_set_up
    trap 'rc=$?; [ "$rc" = 0 ] || { no_signals; stop_backup; }' EXIT
    on_signals
    make_backup
    echo "To put it back: tecbase restore $file"
}
stop_backup() { # what a stopped backup left: its container first, because it goes on without its command and writes the file again
    quiet $apart docker rm -f tecbase-backup || true
    rm -f "$BACKUPS"/*.dump.zip.part
}
make_backup() { # sets file
    # an upload that moves its file away stops Odoo's dump: up to 3 tries, each with nothing left of the one before
    local name part try; name="$(date -u +%Y_%m_%d_%H_%M_%S).dump.zip"; part="$BACKUPS/$name.part"
    step "Back up the database and its files"
    # Odoo's dump copies the files first and the database after: a file that came between the two is added here
    for try in 1 2 3; do stop_backup; quiet dc run --rm -T --name tecbase-backup odoo db dump "$DB" "/var/lib/odoo/backups/$name.part" < /dev/null && break; [ "$try" != 3 ] || die "The backup failed: see $LOG."; done
    quiet dc run --rm -T --no-deps --name tecbase-backup --entrypoint python3 odoo -c 'import os, sys, zipfile
root = "/var/lib/odoo/filestore/" + sys.argv[1]
with zipfile.ZipFile("/var/lib/odoo/backups/" + sys.argv[2], "a", zipfile.ZIP_DEFLATED) as z:
    there = set(z.namelist())
    for folder, _, names in os.walk(root):
        for name in names:
            path = os.path.join(folder, name)
            inside = "filestore/" + os.path.relpath(path, root)
            if inside not in there and not inside.startswith("filestore/upload/"): # upload: files that Odoo still writes
                try:
                    z.write(path, inside)
                except FileNotFoundError: # Odoo deleted it since
                    pass' "$DB" "$name.part" < /dev/null && whole_backup "$part" --name tecbase-backup > /dev/null ||
        die "The backup failed: see $LOG."
    printf 'VERSION=%s\nARCHITECTURE=%s\n' "$(recorded_version)" "$(uname -m)" > "$BACKUPS/$name.info"
    mv "$part" "$BACKUPS/$name"
    file="$BACKUPS/$name"
    echo "Backup made: $file"
}

backup_time() { # backup_time <file name>: the name has the time of the backup, in UTC; nothing for another name
    [[ ! "$1" =~ ^([0-9]{4})_([0-9]{2})_([0-9]{2})_([0-9]{2})_([0-9]{2})_[0-9]{2}\.dump\.zip$ ]] ||
        echo "${BASH_REMATCH[1]}-${BASH_REMATCH[2]}-${BASH_REMATCH[3]} ${BASH_REMATCH[4]}:${BASH_REMATCH[5]} UTC"
}
pg() { dc exec -T db psql -U odoo -d postgres -tAc "$1" < /dev/null; } # several statements are one transaction
files() { quiet dc run --rm -T --no-deps --entrypoint sh odoo -c "cd /var/lib/odoo/filestore && $1" < /dev/null; } # each database's files: the folder of its name
disconnect="select pg_terminate_backend(pid) from pg_stat_activity where datname in ('$DB', '$NEW', '$OLD')" # a rename needs no open connection

# The rule of a restore: no data is dropped, moved or served in a state that is not proven. Each function below can run again after a cut.
old_there() { pg "select count(*) from pg_database where datname = '$OLD' and datconnlimit <> -2"; } # 1 or 0; -2: a drop that was cut
files_state() { # while OLD is there: "half", the swap was cut, or "whole", it was not, and people may have worked since
    dc run --rm -T --no-deps --entrypoint sh odoo -c "cd /var/lib/odoo/filestore && if [ -e $NEW ] || [ ! -e $DB ]; then echo half; else echo whole; fi" 2>> "$LOG" < /dev/null
}
swap_back() { # OLD and its files in place again, from any point of a swap
    case "$(old_there)" in 0) return 0 ;; 1) ;; *) return 1 ;; esac
    # the files first: while the database OLD is there, a run that stops here starts again
    files "{ [ ! -e $OLD ] || { { [ ! -e $DB ] || mv $DB $NEW; } && mv $OLD $DB; }; }" &&
        quiet pg "$disconnect; alter database $DB rename to $NEW; alter database $OLD rename to $DB"
}
undo_cut() { # what an earlier restore left: a swap that was cut is undone; a whole one stays
    case "$(old_there)" in 0) return 0 ;; 1) ;; *) return 1 ;; esac
    case "$(files_state)" in half) swap_back ;; whole) return 0 ;; *) return 1 ;; esac
}
park_old() { # OLD of an earlier restore gets a name of its own, so this run has the name OLD for what it found
    case "$(old_there)" in 0) return 0 ;; 1) ;; *) return 1 ;; esac
    local kept; kept="${OLD}_$(date +%s)"
    files "{ [ ! -e $OLD ] || mv $OLD $kept; }" && quiet pg "$disconnect; alter database $OLD rename to $kept"
}
drop_old() { # once TecBase answered: OLD, and each one with a name of its own
    local names name; names="$(pg "select datname from pg_database where datname ~ '^$OLD(_[0-9]+)?$'")" || return 1
    for name in $names; do quiet pg "drop database $name with (force)" || return 1; done
    files "rm -rf $OLD ${OLD}_*"
}
drop_rest() { # once the data in place answered: what any restore left beside it
    quiet pg "drop database if exists $NEW with (force)" && files "rm -rf $NEW" && drop_old
}
cut_data() { # which data is in use after a cut restore, while what it left beside it shows that; a cut update or install is in its marker
    if unproven; then echo "it is the data from before the $(cut_kind), with TecBase $(recorded_version)."; return; fi
    [ "$(cut_kind)" = restore ] || { echo "it is the data after the $(cut_kind), with TecBase $(recorded_version)."; return; }
    local names; names="$(pg "select datname from pg_database where datname in ('$NEW', '$OLD')" 2>> "$LOG" || true)
$(dc run --rm -T --no-deps --entrypoint sh odoo -c "cd /var/lib/odoo/filestore && ls -d $NEW $OLD 2> /dev/null" 2>> "$LOG" < /dev/null || true)"
    case "$names" in
        *"$OLD"*) echo "it is the restored data." ;;
        *"$NEW"*) echo "it is the data from before the restore." ;;
        *) echo "it is the data from before the restore, or the restored data. Check in TecBase which one." ;;
    esac
}
swap_state() { # "whole": the data in place is whole, that from before the restore or the restored one (with no OLD, no swap is half done); "half"; or nothing
    # an update or install, with OLD there: "half" until its marker says that the new data is in place and proven
    case "$(old_there 2>> "$LOG")" in 0) echo whole ;; 1) if unproven; then echo half; else files_state; fi ;; esac || true
}
business_answers() { # /web/health does not read the database: the login page does
    odoo_answers && dc exec -T caddy wget -q -T 60 -O /dev/null http://odoo:8069/web/login > /dev/null 2>&1 < /dev/null
}
way_back_now() { # the EXIT trap of restore, update and install: the data that this run found is back
    no_signals
    local line; line="$(title) stopped (the log: $LOG)."
    stop_backup
    quiet $apart docker rm -f tecbase-restore || true
    local answers=" and TecBase answers."
    if quiet dc stop caddy odoo && "$way_back" && quiet dc up -d && { { health && business_answers; } ||
        { [ -n "${was_down:-}" ] && answers=". TecBase does not answer, and it did not answer before the update either: see tecbase logs."; }; }; then
        line="$line The data from before the $(cut_kind) is back$answers${exactly:-} To try again: tecbase $again"
        cut_over
        drop_rest || true # their disk space
    elif [ "$(cut_kind)" = restore ] && [ "$(swap_state)" = half ]; then
        line="$line TecBase does not answer. To finish the restore, run: tecbase restore $file"
    elif unproven; then
        line="$line TecBase does not answer: see tecbase logs. The data from before the $(cut_kind) is there. To go on with it, run tecbase backup (it starts TecBase and saves the data)."
    else
        line="$line TecBase does not answer: see tecbase logs. To keep the data in use, run tecbase backup (it starts TecBase and saves the data)."
    fi
    note "$line"; echo "$line" >&3 || true
}
# In the Odoo container, as Odoo's user. Not `odoo db load`: it goes on after an SQL error (a full disk) and reports success.
# In the background with a wait: the shell is process 1 there, and only so a signal stops it at once.
LOAD='trap "exit 1" INT TERM HUP
(set -e
d="$(mktemp -d)"
python3 -m zipfile -e /tmp/backup.zip "$d"
createdb -T template0 --lc-collate C "$1"
psql -qX -v ON_ERROR_STOP=1 -d "$1" -f "$d/dump.sql" > /dev/null
mkdir -p "$d/filestore" /var/lib/odoo/filestore
mv "$d/filestore" "/var/lib/odoo/filestore/$1") &
wait $!'

data_size() { # the database and its files, in bytes; a failure when one cannot be read
    local db files_size
    db="$(sql "select pg_database_size('$DB')" 2>> "$LOG")" || return 1
    files_size="$(dc run --rm -T --no-deps --entrypoint sh odoo -c "cd /var/lib/odoo/filestore && if [ -e $DB ]; then du -sb $DB | cut -f1; else echo 0; fi" 2>> "$LOG" < /dev/null)" || return 1
    [[ "$db $files_size" =~ ^[0-9]+\ [0-9]+$ ]] && echo $((db + files_size))
}
need_gb() { echo $((($1 + 1073741823) / 1073741824 + 1)); } # need_gb <bytes>: in GB, and 1 GB for PostgreSQL's log
room() { # room <kind> <bytes>: that much disk is free. A load takes at most 3 times the size unpacked, beside the old data:
    # the unpacked zip, the files a second time (LOAD copies them to the volume), the new database with its indexes (up to 2 times its dump.sql)
    local need free
    need="$(need_gb "$2")"; free="$(free_gb)"
    [ "$free" -ge "$need" ] || die "This $1 needs $need GB of free disk on /; this server has $free GB.${3:-}"
}

# A step of restore, update or install that fails says its cause in one line, before the line of the way back; the log has the rest
load() { # the backup $file as NEW
    step "Load the backup"
    quiet dc run --rm -T --name tecbase-restore -v "$file:/tmp/backup.zip:ro" --entrypoint sh odoo -c "$LOAD" sh "$NEW" < /dev/null ||
        die "The backup did not load: see $LOG."
}
stop_all() { step "Stop TecBase"; quiet dc stop caddy odoo || die "Docker does not stop TecBase: see $LOG."; }
start_all() { step "${1:-Start TecBase}"; quiet dc up -d || die "Docker does not start TecBase: see $LOG."; }
swap_in() { # swap_in <step>: NEW in place, what was there is OLD
    step "$1"
    quiet pg "$disconnect; alter database $DB rename to $OLD; alter database $NEW rename to $DB" || die "The new data did not go in place: see $LOG."
    test_stop swap
    files "mkdir -p $DB && mv $DB $OLD && mv $NEW $DB" || die "The new data did not go in place: see $LOG."
}

restore() {
    [ $# = 1 ] && [ -n "$1" ] || { say "Usage: tecbase restore <file>"; exit 2; }
    is_set_up
    terminal || die 'A restore needs "y" typed at a terminal. Nothing changed.'
    local facts size is_newer company version current made when here line
    [ -f "$1" ] || die "There is no file $1. Nothing changed."
    file="$(cd -- "$(dirname -- "$1")" && pwd)/$(basename -- "$1")" # not local: the EXIT trap reads it
    case "$file" in *:*) die "Docker cannot take a path with a \":\": rename $file first. Nothing changed." ;; esac
    if [ "$(cut_kind)" != restore ]; then # an update or install was cut: first its data and its version belong together again
        (no_cut restore) || [ "$(swap_state)" = whole ] || die "No restore now: first the $(cut_kind) that was cut must go back. To try again: tecbase backup"
    fi
    facts="$(whole_backup "$file")" || die "$file is not a whole TecBase backup, or Odoo's user cannot read it (the log: $LOG). Nothing changed."
    read -r size is_newer company <<< "$facts"
    version="$(sed -n 's/^VERSION=//p' "$file.info" 2>/dev/null || true)" # the daily backup has no such file
    current="$(recorded_version)"; made="TecBase $version"
    release "$version" || { version=""; made="an unknown TecBase version"; }
    if [ -n "$version" ] && newer "$version" "$current"; then
        die "This backup is from TecBase $version, newer than this server's TecBase $current. Update first: tecbase update $version. Nothing changed."
    fi
    [ "$is_newer" = 0 ] || die "This backup's Odoo or modules are newer than this server's TecBase $current. Update first: tecbase update. Nothing changed."
    # what a cut restore left takes disk itself: then only the check after its clean-up counts
    [ -e "$CUT" ] || room restore $((size * 3))
    when="$(backup_time "$(basename -- "$file")")" # a copy of the file has its own time
    [ -n "$when" ] || when="the file's time: $(date -r "$file" '+%F %H:%M')"
    here="$(sql "select name from res_company order by id limit 1" 2>/dev/null || true)" # an owner can rename the company in Odoo
    [ -n "$here" ] || here="$(. "$DIR/settings"; echo "$NAME")"
    say "This replaces the database and the files of $here (https://$(served_domain))"
    say "with the backup of ${company:-an unknown Business} ($when), made with $made: $file"
    say "Every change after that backup is lost."
    [ "$company" = "$here" ] || say "WARNING: this is not a backup of $here."
    confirm "Restore it now? [y/N]" || { say "Nothing changed."; exit 1; }

    exec 3>&2
    again="restore $file" # not local: the EXIT trap reads it
    way_back=undo_cut # until this run has the name OLD for itself
    mark "$file"
    trap 'rc=$?; [ "$rc" = 0 ] || way_back_now' EXIT
    on_signals
    quiet docker rm -f tecbase-restore || true # the load of a restore that was cut
    quiet dc up -d db || die "PostgreSQL does not start: see $LOG."
    db_ready
    # A restore that was cut after its swap: people may have worked on the restored data since. When it answers, OLD goes
    if [ "$(old_there)" = 1 ] && [ "$(files_state)" = whole ]; then
        start_all "Start TecBase: an earlier restore was cut"
        ! { health && business_answers; } || drop_old
    fi
    stop_all
    undo_cut && park_old || die "The old data of an earlier restore cannot be put in order: see $LOG."
    way_back=swap_back
    # a load that never went in place; OLD: only a drop that PostgreSQL did not finish still has this name; then no database has these names
    quiet pg "drop database if exists $NEW with (force)" && quiet pg "drop database if exists $OLD with (force)" && files "rm -rf $NEW $OLD" ||
        die "The old data of an earlier restore does not go: see $LOG."
    room restore $((size * 3))
    load
    if [ "$version" != "$current" ]; then
        step "Update the modules to TecBase $current"
        quiet dc run --rm -T odoo -d "$NEW" -u base --stop-after-init < /dev/null || die "The modules did not update to TecBase $current: see $LOG."
    fi
    swap_in "Put the restored data in place"
    start_all
    health && business_answers || die "Odoo does not answer with the restored data."
    test_stop answers
    no_signals
    trap - EXIT # the restored data answers: from here on nothing brings the old one back
    drop_old || say "The old data stays on the disk until the next restore: see $LOG."
    cut_over
    result "Restored $file: TecBase answers at https://$(served_domain)"
}

# An update and an install work on a second copy of the data, loaded from the backup they make. The old data stays as it is, and takes
# its place back when the copy does not update, does not answer, or is cut before the marker says "answered". compose.yaml names the
# new version only after the copy is in place, and the old one before the old data goes back: so the version fits the data in use.
change() { # change <update|install> <marker> <version> <step> <odoo option> <module>
    local to="$3" size
    cut="$2" again="${2/#update * /update }" # not local, as exactly: the EXIT trap reads them
    was_down="" # not local: the EXIT trap reads it
    if ! business_answers; then # a newer version can be the repair of this one; the data needs only PostgreSQL
        [ "$1" = update ] && terminal && sql "select 1" > /dev/null 2>> "$LOG" ||
            die "TecBase does not answer now: see tecbase logs. $(a "$1" A) starts only from a TecBase that answers. Nothing changed.$([ "$1" != update ] || terminal || echo " At a terminal, an update asks whether to go on.")"
        confirm "TecBase does not answer now. Update anyway? [y/N]" || { say "Nothing changed."; exit 1; }
        was_down=1
    fi
    size="$(data_size)" || die "Cannot read the size of the data: see $LOG. Nothing changed."
    room "$1" $((size * CHANGE_TIMES)) " Nothing changed."
    quiet docker rm -f tecbase-restore || true
    # an OLD that a failed clean-up left must not look like the data from before this run
    [ "$(swap_state)" = whole ] && drop_rest || die "Cannot remove the old data of an earlier restore: see $LOG. Nothing changed."

    exec 3>&2
    exactly=" It is exactly the data of the moment it stopped, with TecBase $(recorded_version)."
    way_back=undo_change
    cut="$cut $(date -u +%FT%H:%MZ)" # the stop follows at once; a time that is too late would invite a "y" that costs work
    mark "$cut"
    trap 'rc=$?; [ "$rc" = 0 ] || way_back_now' EXIT
    on_signals
    stop_all
    make_backup
    load
    step "$4"
    next "$to"
    compose="$NEXT" quiet dc run --rm -T --no-deps --name tecbase-restore odoo -d "$NEW" "$5" "$6" --stop-after-init < /dev/null ||
        case "$1" in update) die "The modules did not update to TecBase $to: see $LOG." ;; *) die "The module $6 did not install: see $LOG." ;; esac
    # Odoo ends with success when it skips a module
    [ "$(sql "select count(*) from ir_module_module where state in ('to install', 'to upgrade', 'to remove') or (name = '$6' and state <> 'installed')" "$NEW")" = 0 ] ||
        die "Odoo did not finish the modules: see $LOG."
    step "Check TecBase $to with the new data"
    try_new || die "TecBase $to does not answer with the new data: see $LOG."
    swap_in "Put the new data in place"
    use_next
    mark "$cut answered"
    test_stop placed
    start_all
    health && business_answers || die "TecBase $to does not answer."
    test_stop answers
    no_signals
    trap - EXIT # the new data answers: from here on nothing brings the old one back
    drop_rest || say "The old data stays on the disk until the next restore, update or install: see $LOG."
    cut_over
}
undo_change() { # the data from before a cut or failed update or install, and its version; from any point, also again after a cut
    mark "$cut" && case "$cut" in update\ *) set -- $cut; next "$2" && use_next ;; esac && swap_back
}
next() { (umask 077; sed "s|^    image: $IMAGE:.*|    image: $IMAGE:$1|" "$DIR/compose.yaml" > "$NEXT") && chmod 600 "$NEXT"; }
use_next() { sync "$NEXT" && mv "$NEXT" "$DIR/compose.yaml" && sync "$DIR"; }
try_new() { # TecBase answers with NEW, where no visitor reaches it, and with no scheduled action: one could send or fetch email
    local n=0 end=$((SECONDS + ANSWER_SECONDS))
    compose="$NEXT" quiet dc run -d -T --no-deps --name tecbase-restore odoo -d "$NEW" --db-filter "^$NEW\$" --max-cron-threads 0 < /dev/null || return 1
    until docker exec tecbase-restore python3 -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:8069/web/login", timeout=60)' > /dev/null 2>&1; do
        n=$((n + 1))
        [ "$n" -lt 90 ] && [ "$SECONDS" -lt "$end" ] && docker exec tecbase-restore true > /dev/null 2>&1 || { quiet docker logs tecbase-restore; return 1; } # it ended, 90 tries, or the time
        sleep 2
    done
    quiet docker rm -f tecbase-restore
}

update() {
    [ $# -le 1 ] && { [ $# = 0 ] || release "$1"; } || { say "Usage: tecbase update [<version>], a version such as 1.2.3"; exit 2; }
    is_set_up
    local from to="${1-}" got mode free newest=""; from="$(recorded_version)"; mode="$(served_mode)"
    release "$from" || die "$DIR/compose.yaml names no TecBase version. Nothing changed."
    [ -z "$to" ] || can_go
    free="$(free_gb)"; [ "$free" -ge "$UPDATE_DISK_GB" ] || die "An update needs $UPDATE_DISK_GB GB of free disk on /; this server has $free GB. Nothing changed."
    step "Get the TecBase image"
    ! registry || pull "${to:-latest}" " Nothing changed."
    got="$(image_version "${to:-latest}" || true)"
    release "$got" && [ "$got" = "${to:-$got}" ] || die "This server has no right image $IMAGE:${to:-latest} (its version: ${got:-none}). Nothing changed."
    if [ -z "$to" ]; then
        to="$got" newest=", the newest release"
        can_go
        terminal || die "TecBase $to is out; this server runs $from. With no terminal to ask, run: tecbase update $to. Nothing changed."
        confirm "Update from $from to $to? [y/N]" || {
            ! registry || quiet docker image rm "$IMAGE:latest" || true # pulled for this question; a later latest would leave it with no name
            say "Nothing changed."; exit 1
        }
        quiet docker tag "$IMAGE:latest" "$IMAGE:$to"
    fi
    # Caddy faces the internet: its newest 2.x, while TecBase still runs; the start after the update uses it
    quiet docker pull caddy:2 < /dev/null || say "Cannot get a newer Caddy: the update goes on with the one on this server (the log: $LOG)."
    change update "update $from $to" "$to" "Update the modules to TecBase $to" -u base
    old_images
    new_command "$to"
    result "Updated from TecBase $from to $to: it answers at https://$(served_domain)"
    [ -z "$told" ] || result "$told"
}
new_command() { # new_command <version>: the command of that image in place of this one (D17). told: what it did; nothing when both are the same
    local new="$COMMAND.new" # beside the old one, with its owner and mode: one rename, so no power loss leaves half a command
    told="The tecbase command stays as it was: TecBase $1 gave none that works (the log: $LOG). To get the newest one: $ONE_LINE"
    if { cp -p "$COMMAND" "$new" && $apart docker run --rm --entrypoint cat "$IMAGE:$1" "$IMAGE_COMMAND" > "$new" < /dev/null &&
        [ -s "$new" ] && bash -n "$new"; } 2>> "$LOG"; then
        if cmp -s "$new" "$COMMAND"; then told=""
        elif { sync "$new" && mv -f "$new" "$COMMAND"; } 2>> "$LOG"; then
            sync "$(dirname "$COMMAND")" || true
            told="The tecbase command is now that of TecBase $1 too."
        fi
    fi
    rm -f "$new"
}
old_images() { # after an update that answers: its image and the one before it ($from) stay; each older one goes, also behind latest, and each with no name
    local tag version out
    for tag in $($apart docker image ls --format '{{.Tag}}' "$IMAGE" 2>> "$LOG" < /dev/null); do
        version="$(image_version "$tag" || true)"
        release "$version" && newer "$from" "$version" || continue
        out="$($apart docker image rm "$IMAGE:$tag" 2>&1 < /dev/null)" || note "The old image $IMAGE:$tag stays on the disk: $(tail -1 <<< "$out")"
    done
    for tag in $($apart docker image ls -q --filter dangling=true "$IMAGE" 2>> "$LOG" < /dev/null); do # a later pull of latest took its name
        quiet $apart docker image rm "$tag" < /dev/null || true
    done
}
can_go() { # update's check of its versions
    if [ "$to" = "$from" ]; then
        [ ! -e "$CUT" ] || die "TecBase does not answer: see tecbase logs." # no_cut let this update in to repair it
        # the command too: an update that was cut did not get to it
        new_command "$from"
        result "This server already runs TecBase $from$newest. ${told:-Nothing changed.}"; exit 0
    fi
    newer "$to" "$from" || die "This server runs TecBase $from, and its data cannot go to the older $to. The way back is a backup from that time, on a server with that version. Nothing changed."
}
install() {
    [ $# = 1 ] && [[ "$1" =~ ^[A-Za-z0-9_]+$ ]] || { say "Usage: tecbase install <module>, an Odoo module such as hr_holidays"; exit 2; }
    is_set_up
    local state
    state="$(sql "select state from ir_module_module where name = '$1'" 2>> "$LOG")" || die "The database does not answer: see tecbase logs. Nothing changed."
    case "$state" in
        installed) echo "$1 is already installed. Nothing changed."; exit 0 ;;
        ""|uninstallable) die "TecBase $(recorded_version) has no module $1 to install. Nothing changed." ;;
    esac
    change install "install $1" "$(recorded_version)" "Install $1" -i "$1"
    result "Installed $1: TecBase answers at https://$(served_domain)"
}
result() { note "$1"; echo "$1" || true; }

logs() {
    local lines=100
    if [ $# -gt 0 ]; then
        [ "$1" = --lines ] && [[ "${2-}" =~ ^[0-9]+$ ]] || { say "Usage: tecbase logs [--lines <number>]"; exit 2; }
        lines="$2"
    fi
    is_set_up
    dc logs --no-log-prefix --tail "$lines" odoo
}

case "${1:-help}" in
    help|--help|-h) usage ;;
    setup|backup|restore|update|install) lock "$1"; [ "$1" = restore ] || no_cut "$1"; "$@" ;;
    status) status ;;
    logs) shift; logs "$@" ;;
    *) { say "unknown command: $1"; usage; } >&2; exit 2 ;;
esac
