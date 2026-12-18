#!/usr/bin/env bash
# The target of the one line (run 10, D3): puts the tecbase command in place and starts its setup.
#   curl -fsSL https://raw.githubusercontent.com/Rex57/tecbase-prototype/main/deploy/install.sh | sudo bash
# Options after "bash -s --" go to tecbase setup (see: tecbase help). TECBASE_REF: the branch or commit to install from (main).
# The answers come from the terminal; with no terminal, tecbase setup needs every answer as an option and says so (PA lesson 4).
set -Eeuo pipefail
SYS="${TECBASE_SYSROOT:-}"
TTY="${TECBASE_TTY:-/dev/tty}"
[ "$(id -u)" = 0 ] || { echo "The installer must run as root: put sudo before bash." >&2; exit 1; }
curl -fsSL -o "$SYS/usr/local/bin/tecbase" "https://raw.githubusercontent.com/Rex57/tecbase-prototype/${TECBASE_REF:-main}/deploy/tecbase.sh"
chmod 755 "$SYS/usr/local/bin/tecbase"
# curl | bash gives the script, not the keyboard, as input: the questions read the terminal itself when there is one.
if { : < "$TTY"; } 2>/dev/null; then exec "$SYS/usr/local/bin/tecbase" setup "$@" < "$TTY"; fi
exec "$SYS/usr/local/bin/tecbase" setup "$@" < /dev/null
