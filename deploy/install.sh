#!/usr/bin/env bash
# The target of the one line (run 10, D3): puts the tecbase command in place and starts its setup.
#   curl -fsSL https://raw.githubusercontent.com/Rex57/tecbase-prototype/main/deploy/install.sh | sudo bash
# Options after "bash -s --" go to tecbase setup (see: tecbase help). TECBASE_REF: the branch or commit to install from (main).
# The answers come from the terminal; with no terminal, tecbase setup needs every answer as an option and says so (PA lesson 4).
set -Eeuo pipefail
SYS="${TECBASE_SYSROOT:-}"
TTY="${TECBASE_TTY:-/dev/tty}"
[ "$(id -u)" = 0 ] || { echo "The installer must run as root: put sudo before bash." >&2; exit 1; }
# Beside the old command, then one rename: a running tecbase reads its old file to the end, and no half download takes its place
new="$SYS/usr/local/bin/tecbase.new.$$"; trap 'rm -f "$new"' EXIT
curl -fsSL -o "$new" "https://raw.githubusercontent.com/Rex57/tecbase-prototype/${TECBASE_REF:-main}/deploy/tecbase.sh" && [ -s "$new" ] && bash -n "$new" ||
    { echo "The download of the tecbase command failed. What was on this server stays as it was. Run the line again." >&2; exit 1; }
chmod 755 "$new"; sync "$new"; mv -f "$new" "$SYS/usr/local/bin/tecbase"
# curl | bash gives the script, not the keyboard, as input: the questions read the terminal itself when there is one.
if { : < "$TTY"; } 2>/dev/null; then exec "$SYS/usr/local/bin/tecbase" setup "$@" < "$TTY"; fi
exec "$SYS/usr/local/bin/tecbase" setup "$@" < /dev/null
