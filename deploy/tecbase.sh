#!/usr/bin/env bash
# tecbase: the Host's command on a Business server (run 10, D3). Installed as /usr/local/bin/tecbase by deploy/install.sh.
# Usage: tecbase help. Test: bash deploy/tecbase.test.sh (TECBASE_SYSROOT puts the server's files under a scratch folder).
set -Eeuo pipefail
SYS="${TECBASE_SYSROOT:-}"
MIN_DISK_GB=10
SWAP_BELOW_KB=4000000 # memory plus swap under about 4 GB: a swap file of 2 GB (PA lesson 6)
SETUP_OPTIONS='--name <Business name> --owner-name <name> --owner-email <email> --domain <domain> --mode public|proxy --token-file <file> [--logo <file>] [--demo] [--version <x.y.z>]'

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
  logs                 Show Odoo's latest log lines.            tecbase logs
EOF
}

say() { echo "$*" >&2; }
die() { say "$*"; exit 1; }
terminal() { [ -t 0 ] || [ -n "${TECBASE_TEST_TTY:-}" ]; }

# The checks before any change (PA lesson 6): each failure is one line and exit 1; only a low memory changes the server.
checks() {
    [ "$(id -u)" = 0 ] || die "tecbase must run as root: run it with sudo."
    local id="" version="" pretty="an unknown system"
    if [ -r "$SYS/etc/os-release" ]; then
        id="$(. "$SYS/etc/os-release"; echo "${ID:-}")"; version="$(. "$SYS/etc/os-release"; echo "${VERSION_ID:-}")"
        pretty="$(. "$SYS/etc/os-release"; echo "${PRETTY_NAME:-$id $version}")"
    fi
    [ "$id $version" = "ubuntu 24.04" ] || die "TecBase needs Ubuntu 24.04; this server runs $pretty."
    local free_kb; free_kb="$(df -Pk "$SYS/" | awk 'NR == 2 {print $4}')"
    [ "$free_kb" -ge $((MIN_DISK_GB * 1024 * 1024)) ] ||
        die "TecBase needs $MIN_DISK_GB GB of free disk on /; this server has $((free_kb / 1024 / 1024)) GB."
    local port
    for port in 80 443; do
        ! ss -Hltn | awk '{print $4}' | grep -qE ":$port\$" ||
            die "Port $port is in use: stop the program that uses it (sudo ss -ltnp 'sport = :$port' names it)."
    done
    local mem_kb; mem_kb="$(awk '/^(MemTotal|SwapTotal):/ {s += $2} END {print s}' "$SYS/proc/meminfo")"
    if [ "$mem_kb" -lt "$SWAP_BELOW_KB" ] && [ ! -e "$SYS/swapfile" ]; then
        say "Low memory: adding a swap file of 2 GB (/swapfile)."
        fallocate -l 2G "$SYS/swapfile"; chmod 600 "$SYS/swapfile"; mkswap "$SYS/swapfile" > /dev/null; swapon "$SYS/swapfile"
        echo "/swapfile none swap sw 0 0" >> "$SYS/etc/fstab"
    fi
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
            --version) version="${2-}"; shift ;;
            --demo) demo=1 ;;
            *) say "tecbase setup: unknown option $1. Options: $SETUP_OPTIONS"; exit 2 ;;
        esac
        shift
    done
    if ! terminal && { [ -z "$name" ] || [ -z "$owner_name" ] || [ -z "$owner_email" ] || [ -z "$domain" ] || [ -z "$mode" ] || [ -z "$token_file" ]; }; then
        say "No terminal to ask the questions: give every answer as an option: tecbase setup $SETUP_OPTIONS"
        exit 2
    fi
    checks
    die "tecbase setup: not built yet."
}

case "${1:-help}" in
    help|--help|-h) usage ;;
    setup) shift; setup "$@" ;;
    status|update|install|backup|restore|logs) die "tecbase $1: not built yet." ;;
    *) { say "unknown command: $1"; usage; } >&2; exit 2 ;;
esac
