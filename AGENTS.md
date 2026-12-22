# AGENTS.md

TecBase is Odoo 20 Community with four modules of its own (`addons/tecbase`, `addons/tecbase_theme`, `addons/tecbase_form_dialog`, `addons/tecbase_kitchen`) and one OCA module (`oca/auto_backup`). Every doc page is on the [docs map](docs/README.md); how the parts fit is in [ARCHITECTURE.md](ARCHITECTURE.md).

## Commands

The Mac runs Apple's `container` CLI (no Docker): run `container system start` first. Each script prints its usage.

- Start, with Odoo's demo data: `dev/start.sh --demo`; your own database: `dev/start.sh --db <name>`.
- One module's tests (a fresh test database from a saved copy): `dev/test.sh <module> [--db <name>_test]`.
- A few tests on a database that has the modules: `dev/test-one.sh <db> /<module>:<TestClass>[,...]`.
- Every test, on GitHub: `dev/github-test.sh <commit>`; the full check with the image: `dev/github-test.sh --full <commit>`.
- The full check on the Mac: `dev/test.sh --all`, then `dev/test.sh --image`.
- The docs gate: `python3 -I tools/check_docs.py .`.

## Rules

- Change Odoo only through the TecBase modules; Odoo's own code stays as Odoo ships it (KEEP-1), so an Odoo image update stays a one-line change.
- Keep `oca/` an exact copy of the OCA commit in [oca/README.md](oca/README.md) (KEEP-5).
- TecBase changes the look, the menus and where forms open, and adds the Kitchen Display; Odoo's business rules stay Odoo's, and the kitchen never blocks an order or a payment (KEEP-3).
- Only the Host installs, upgrades or uninstalls modules, from Odoo's command line (KEEP-6): `odoo -d <db> -i <module> --stop-after-init`.
- Keep the system user (user 1, "TecBase Bot") as it is: automation runs as it (KEEP-7).
- Manifests: `"license": "Other proprietary"`, version `20.0.x.y.z`; at a release, `tecbase` gets `20.0.` and the release number, so that a restore refuses a newer backup.
- The repo is public: a commit holds no secret, password, token or personal address.
- Every test runs in each GitHub run and in the full check: a speed change moves setup steps, and each test stays.
- A width is measured on the longest value of the demo data, and the test data holds a value as long.
- A change to a shared tour file or to a list's columns runs every class of `addons/tecbase/tests/test_screens.py` and `TestPopup`.

## Traps

- `container exec` from a script waits on stdin: add `< /dev/null`.
- `tecbase-dev-odoo` serves the `addons/` of the checkout whose `dev/start.sh` ran last; `dev/start.sh` restarts it.
- An existing database keeps the old module code until `odoo -d <db> -u <module> --stop-after-init`.
- `odoo module install` and `odoo module upgrade` fail on a TecBase database: use `-i` and `-u` with `--stop-after-init`.
- Odoo puts the chatter at the side only from about 1400 px: a test of that layout sets 1440x900.
- Dark mode in a browser test: the user menu's Appearance item, or the screen tours' own switch; a cookie the browser sets alone does not switch it.
- Odoo's click test cannot leave TecBase's record pop-up: use `POPUP_BACK` of `addons/tecbase/tests/test_click.py`.
- An `-u` of one Odoo app module puts that app's actions back to Odoo's pages until `tecbase` is updated too.
- A change of `addons/tecbase/static/src/new_button.js` needs `/tecbase:TestNewButtonTable`: a Python test reads that file.
