#!/usr/bin/env bash
# Copy Odoo's code out of the TecBase image into odoo-src/ (git-ignored, read-only), so it matches the image exactly.
# Usage: dev/odoo-src.sh   (needs the image tecbase:dev: run dev/start.sh first)
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IMAGE=tecbase:dev
SRC="$ROOT/odoo-src"
container image inspect "$IMAGE" >/dev/null 2>&1 || { echo "no image $IMAGE: run dev/start.sh first" >&2; exit 1; }
[ ! -e "$SRC" ] || { chmod -R u+w "$SRC"; rm -rf "$SRC"; }
mkdir -p "$SRC"
echo "==> copy /usr/lib/python3/dist-packages/odoo from $IMAGE into odoo-src/"
container run --rm "$IMAGE" tar cf - -C /usr/lib/python3/dist-packages odoo | tar xf - -C "$SRC"
chmod -R a-w "$SRC"
echo "odoo-src/odoo holds Odoo $(cat "$SRC/odoo/release.py" | grep -m1 -o "version_info = .*")"
