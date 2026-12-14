#!/usr/bin/env bash
# The side-by-side page of an app's screens: the prototype and Odoo, at 1440x900 and 390x844, in Light and Dark (run 6, D4).
# Usage: dev/screens.sh <app>   (crm; the rows are in dev/screens/<app>.tsv)
# Needs: dev/start.sh --demo (Odoo at 127.0.0.1:8069 with tecbase_demo), Google Chrome, uv.
# Writes .screens/<app>/index.html (git-ignored). Exit 1 when a row's prototype page or Odoo menu does not load.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
[ $# -eq 1 ] && [ -f "$ROOT/dev/screens/$1.tsv" ] || { echo "usage: dev/screens.sh <app>, one of: $(cd "$ROOT/dev/screens" && ls | sed 's/\.tsv$//' | paste -sd' ' -)" >&2; exit 2; }
# The prototype is a git-ignored clone in the main checkout; a worktree shares it.
PROTO="$(cd "$(git -C "$ROOT" rev-parse --git-common-dir)/.." && pwd)/ui-reference/tecbase-crm-ui"
[ -d "$PROTO" ] || { echo "no prototype at $PROTO" >&2; exit 1; }
curl -fsS http://127.0.0.1:8069/web/health >/dev/null || { echo "Odoo does not answer at 127.0.0.1:8069: run dev/start.sh --demo" >&2; exit 1; }
# A reused database can serve old CSS: delete the cached bundles, Odoo builds them again (as dev/test-one.sh does).
container exec tecbase-dev-db psql -U odoo -d tecbase_demo -c "delete from ir_attachment where url like '/web/assets/%'"
exec uv run --no-project --with playwright python3 "$ROOT/dev/screens.py" "$1" "$ROOT/dev/screens/$1.tsv" "$PROTO" "$ROOT/.screens/$1"
