# OCA modules

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

Unchanged copies of OCA modules (KEEP-5). The image puts this folder at `/mnt/oca`.

| Module | Source | Branch | Commit |
|---|---|---|---|
| `auto_backup` | https://github.com/OCA/server-tools | 20.0 | de5fe467f9550712deeadcf9be6736abd5fecfb0 |

Check a copy: clone the source at the commit, then `diff -r -x __pycache__ <clone>/auto_backup oca/auto_backup` prints nothing (Odoo writes `__pycache__` into the mounted folder).
