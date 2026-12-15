#!/usr/bin/env bash
# The check of dev/ci/container with a fake docker. No Docker, no container; about a second: bash dev/ci/container.test.sh
set -Eeuo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
mkdir "$T/bin"; cp "$HERE/container" "$T/bin/container"
cat >"$T/bin/docker" <<'EOF'
#!/usr/bin/env bash
echo "$*" >>"$T/calls"
case "$1 $2" in
    "container inspect") case "$3" in gone) exit 1 ;; esac
        echo '[{"State":{"Status":"exited"},"Mounts":[{"Type":"bind","Source":"/w/addons","Destination":"/mnt/extra-addons"}]}]' ;;
    "image inspect") echo '[{"Id":"sha256:0123456789abcdef"}]' ;;
    "network inspect") [ -e "$T/net" ] ;;
    "network create") touch "$T/net" ;;
esac
EOF
chmod +x "$T/bin/docker"
export T PATH="$T/bin:$PATH"
fail=0
is() { [ "$2" = "$3" ] || { echo "FAIL $1: expected [$2], got [$3]" >&2; fail=1; }; }
calls() { cat "$T/calls" 2>/dev/null || true; }

container system status; container system start; container builder stop
is "system and builder call no docker" "" "$(calls)"

is "state of a stopped container" stopped "$(container inspect x | python3 -c 'import json,sys; print(json.load(sys.stdin)[0]["status"]["state"])')"
is "mounts" "/w/addons /mnt/extra-addons" "$(container inspect x | python3 -c 'import json,sys; print(*[v for m in json.load(sys.stdin)[0]["configuration"]["mounts"] for v in (m["source"], m["destination"])])')"
is "image id" 0123456789ab "$(container image inspect tecbase:dev | python3 -c 'import json,sys; print(json.load(sys.stdin)[0]["id"][:12])')"
if container inspect gone >/dev/null 2>&1; then is "a missing container fails" 1 0; fi

: >"$T/calls"
container run -d --init --name a -p 192.168.64.1:5433:5432 img
container run --rm img true
is "run: one network, on the gateway, made once" \
"network inspect tecbase-ci
network create --subnet 192.168.64.0/24 --gateway 192.168.64.1 tecbase-ci
run --network tecbase-ci -d --init --name a -p 192.168.64.1:5433:5432 img
network inspect tecbase-ci
run --network tecbase-ci --rm img true" "$(calls)"

: >"$T/calls"
container exec -i ct odoo -d x; container rm -f ct; container build -t i .; container volume create v
is "pass-through" "exec -i ct odoo -d x
rm -f ct
build -t i .
volume create v" "$(calls)"

if container nosuch 2>"$T/err"; then is "an unknown command fails" 1 0; fi
grep -q "unknown command: nosuch" "$T/err" || is "the message names the command" yes no
if container image ls 2>/dev/null; then is "image ls fails" 1 0; fi
[ "$fail" = 0 ] && echo "dev/ci/container: all checks passed"
exit "$fail"
