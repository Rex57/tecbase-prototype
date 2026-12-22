# Architecture

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

Commit: e01972646adeacf01809946bb6b03097b97fda56

This page tells how the parts of TecBase fit, and where the code is.
The options of each script and each server method are in [the interfaces reference](docs/reference/interfaces.md).
The models, fields and data stores are in [the data reference](docs/reference/data.md).

## The parts

TecBase is the Odoo 20 Community image with four TecBase modules and one OCA module.

| Part | Where | What it does |
|---|---|---|
| The TecBase image | `Dockerfile` | Odoo's image, the Python packages of `auto_backup`, the module folders, and the `tecbase` command of its release (confirmed: Dockerfile:1-38) |
| `tecbase` | `addons/tecbase/` | The product: the Base apps, their menus, figure cards, Dashboard views, count columns, settings and the module lock (confirmed: addons/tecbase/__manifest__.py:1-35) |
| `tecbase_theme` | `addons/tecbase_theme/` | The look of the web client: colours, DM Sans, Light and Dark, the Apps home, the top bar, the `/app` address (confirmed: addons/tecbase_theme/__manifest__.py:1-7) |
| `tecbase_form_dialog` | `addons/tecbase_form_dialog/` | The Pop-up: a record opens over its list, kanban or calendar (confirmed: addons/tecbase_form_dialog/__manifest__.py:2-3) |
| `tecbase_kitchen` | `addons/tecbase_kitchen/` | The Kitchen Display: its app, its right, its board, its stations and tickets, and the kitchen state of a table in the till (confirmed: addons/tecbase_kitchen/__manifest__.py:2-3) |
| `auto_backup` (OCA) | `oca/auto_backup/` | The daily database backup (confirmed: oca/auto_backup/__manifest__.py:7-8) |
| The dev scripts | `dev/` | Start TecBase on a Mac, run the tests, run the tests on GitHub (confirmed: dev/start.sh:2, dev/test.sh:2, dev/github-test.sh:2) |
| The server scripts | `deploy/` | The one line that installs TecBase on a server, the `tecbase` command, and the release script (confirmed: deploy/install.sh:2-3, deploy/tecbase.sh:2-3, deploy/release.sh:2) |
| The GitHub test workflow | `.github/workflows/test.yml` | The full test run on GitHub's arm64 runner, and the life of a server on its amd64 runner (confirmed: .github/workflows/test.yml:1-6) |
| The GitHub release workflow | `.github/workflows/release.yml` | Builds and pushes the image when a version tag is pushed (confirmed: .github/workflows/release.yml:1-7) |
| The GitHub docs workflow | `.github/workflows/docs.yml`, `tools/check_docs.py` | Checks the links, the status lines, the map and the names of the docs on each push and pull request (confirmed: .github/workflows/docs.yml:1-6) |

## The image

- The base is `odoo:20.0-20261203` (confirmed: Dockerfile:2).
- The image installs `python3-paramiko`, `python3-packaging` and `pysftp` for `auto_backup` (confirmed: Dockerfile:8-12).
- In the shipped image, the TecBase modules are in `/mnt/tecbase` and the OCA module is in `/mnt/oca`. The variable `ODOO_ADDONS_PATH` names both folders, and Odoo ranks it above the settings file of the server (confirmed: Dockerfile:32-36).
- The TecBase modules are not in Odoo's own folder `/mnt/extra-addons`. Odoo's image makes that folder a volume, and Docker Compose gives the old volume to the container of an update. So the old modules hid the new ones after an update of 1.0.0 (confirmed: .github/workflows/test.yml:483-485).
- The build argument `TECBASE_VERSION` becomes an environment variable; a dev build shows "dev" (confirmed: Dockerfile:4-6).
- The image has three stages (confirmed: Dockerfile:2, 19, 31):
  1. `base`: Odoo and the packages above (confirmed: Dockerfile:2-14).
  2. `dev-test`: `base` plus Playwright's Chromium, for Odoo's browser tests. `dev/start.sh` builds this stage (confirmed: Dockerfile:16-28, dev/start.sh:71).
  3. The default stage is the shipped image: `base` plus copies of `addons/`, `oca/` and `deploy/tecbase.sh`, and no browser (confirmed: Dockerfile:30-38).
- The dev containers mount `addons/` at `/mnt/extra-addons` and `oca/` at `/mnt/oca`, so the `dev-test` stage copies neither (confirmed: Dockerfile:13, 17, dev/start.sh:90).
- The build context holds only `addons/`, `deploy/` and `oca/` (confirmed: .dockerignore:2-5). It holds `deploy/` whole, because Apple's builder fails on one file of a folder (confirmed: .dockerignore:1).

## The modules and their depends

| Module | Depends on | Installed by |
|---|---|---|
| `tecbase_theme` | `web`, `mail`, `mail_bot`, `auth_signup`, `portal`, `auth_totp_portal` (confirmed: addons/tecbase_theme/__manifest__.py:7) | `tecbase`, as a dependency (confirmed: addons/tecbase/__manifest__.py:35) |
| `tecbase` | The Base apps (CRM, Sales, Point of Sale with restaurant mode, Purchase, Inventory, Invoicing, Expenses; Contacts and Employees come with them), the Malaysian localisation and e-invoice modules (`l10n_my`, `l10n_my_edi`, `l10n_my_edi_pos`, `l10n_my_ubl_pint`, confirmed: addons/tecbase/__manifest__.py:17-20), more of Odoo's modules, `auto_backup`, `tecbase_kitchen` and `tecbase_theme` (confirmed: addons/tecbase/__manifest__.py:8-36) | The Host, from Odoo's command line (confirmed: dev/start.sh:119); on a server, `tecbase setup` runs it (confirmed: deploy/tecbase.sh:414-415) |
| `tecbase_form_dialog` | `web`, `mail`, `sale_management`, `sale_stock`, `crm`, `stock`, `contacts` (confirmed: addons/tecbase_form_dialog/__manifest__.py:9) | The install hook of `tecbase`, not a dependency (confirmed: addons/tecbase/__init__.py:24-25) |
| `tecbase_kitchen` | `pos_restaurant`, `tecbase_theme` (confirmed: addons/tecbase_kitchen/__manifest__.py:7) | `tecbase`, as a dependency (confirmed: addons/tecbase/__manifest__.py:34) |
| `auto_backup` | `mail` (confirmed: oca/auto_backup/__manifest__.py:19) | `tecbase`, as a dependency (confirmed: addons/tecbase/__manifest__.py:33) |

- `tecbase` does not depend on `tecbase_form_dialog`. So the Host can uninstall the Pop-up module, and `tecbase` stays (confirmed: addons/tecbase/__init__.py:24-25, dev/test.sh:303-327).
- A server that already runs gets `tecbase_kitchen` with `tecbase update`. The command updates the module `base`, and Odoo then installs each new dependency of an installed module (confirmed: deploy/tecbase.sh:816, 874) (inferred: Odoo's `base/models/ir_module.py`, lines 720-768).
- The install hook of `tecbase` also removes Odoo's online services and the module upload (confirmed: addons/tecbase/__init__.py:4-13, 20-23).
- The install hook carries the chart of accounts that Odoo prepared over to the new registry (confirmed: addons/tecbase/__init__.py:17-19, addons/tecbase/models/ir_module.py:4-22).
- The install hook of `tecbase_theme` sets the e-mail button colour of each company that still has Odoo's colour (confirmed: addons/tecbase_theme/hooks.py:1-5).
- The four TecBase modules carry the licence `Other proprietary` (confirmed: addons/tecbase/__manifest__.py:5, addons/tecbase_theme/__manifest__.py:5, addons/tecbase_form_dialog/__manifest__.py:5, addons/tecbase_kitchen/__manifest__.py:5).
- Only the superuser installs, upgrades or uninstalls a module. Any other user gets "Ask TecBase to switch this on" (confirmed: addons/tecbase/models/ir_module.py:12-65).

## OCA auto_backup

- `oca/auto_backup/` is a copy of the OCA module, and the image puts it at `/mnt/oca` (confirmed: Dockerfile:35).
- Its job "Backup Scheduler" runs each day and backs up each `db.backup` record (confirmed: oca/auto_backup/data/ir_cron.xml:3-15).
- `tecbase` adds one record: a local zip backup, kept 14 days (confirmed: addons/tecbase/data/tecbase_data.xml:47-52).
- The Settings switch "Daily backup" turns that job on or off (confirmed: addons/tecbase/models/res_config_settings.py:71-94).

## How a screen gets its data

1. The browser opens `/app`. The controller of `tecbase_theme` serves Odoo's web client there and sends `/odoo` addresses to `/app` (confirmed: addons/tecbase_theme/controllers/main.py:8-18).
2. The web client loads the TecBase JavaScript and styles from the asset bundles of the manifests (confirmed: addons/tecbase/__manifest__.py:51-92, addons/tecbase_theme/__manifest__.py:20-109, addons/tecbase_kitchen/__manifest__.py:15-25).
3. The Apps home and the Menu sheet ask the server for `ir.ui.menu.get_tecbase_home` (confirmed: addons/tecbase_theme/static/src/apps_home/apps_home.js:31, addons/tecbase_theme/static/src/menu_sheet.js:21).
4. The figure cards ask the screen's model for `tecbase_figures` (confirmed: addons/tecbase/static/src/figure_cards.js:11-29, 78).
5. A Dashboard view asks its model for `tecbase_panels` (confirmed: addons/tecbase/static/src/dashboard_view.js:39-41).
6. Each server method reads with the user's own rights (confirmed: addons/tecbase/models/figures.py:3-6).

## How a dish gets from the till to the kitchen

1. The till opens with the categories that its kitchen stations make. So it shows **Order** with or without a printer (confirmed: addons/tecbase_kitchen/models/pos_config.py:19-26, addons/tecbase_kitchen/static/src/pos/pos_config.js:4-9).
2. At **Order**, the till prints and sends the order to the server at the same time. A printer that does not answer holds no dish back (confirmed: addons/tecbase_kitchen/static/src/pos/pos_store.js:51-76).
3. The order brings Odoo's own preparation lines. The server makes kitchen tickets from the new lines, and each dish of a ticket points at its line (confirmed: addons/tecbase_kitchen/models/pos_order.py:31-53, 70-81, addons/tecbase_kitchen/models/kitchen_ticket.py:232-239).
4. For a self-order, and for a dish that the cashier did not send before the payment, Odoo's own code makes the lines on the server. The tickets come from these lines too (confirmed: addons/tecbase_kitchen/models/pos_order.py:55-64, 87-95).
5. One ticket holds the dishes of one press of **Order**, for one station and one course. A dish goes to the first station that has its category, or else to the first station that takes all other categories (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:67-97, addons/tecbase_kitchen/models/kitchen_station.py:36-43).
6. The ticket of a later course waits on the board. It starts when the waiter fires the course or the order is paid (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:104-114).
7. The server sends a live message that holds no data. The board and the floor plan of the till then read the tickets again. They also read them each 30 seconds (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:99-102, addons/tecbase_kitchen/static/src/board/board.js:39-45, addons/tecbase_kitchen/static/src/pos/floor_plan.js:32-36).
8. A tap of the chef names the state that it wants. So two screens that press the same button give one result (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:7-8, 160-174).

- The menu of the app is on only while an active till is a bar or restaurant and the Point of Sale app is on (confirmed: addons/tecbase_kitchen/models/ir_ui_menu.py:7-28, addons/tecbase_kitchen/models/pos_config.py:7-17, 28-34).
- A chef can read only the tickets. The server reads the order and the station for the board, and the answer holds no price (confirmed: addons/tecbase_kitchen/security/ir.access.csv:2-4, addons/tecbase_kitchen/models/kitchen_ticket.py:141-158, 208-229).

## The dev scripts

| Script | What it does |
|---|---|
| `dev/start.sh` | Starts PostgreSQL and Odoo in Apple containers from the TecBase image (confirmed: dev/start.sh:2) |
| `dev/test.sh` | Runs module tests in a fresh test database, then again after an upgrade of every module (confirmed: dev/test.sh:2) |
| `dev/test-one.sh` | Runs some tests on a database that has the module (confirmed: dev/test-one.sh:2) |
| `dev/github-test.sh` | Pushes a commit to a test branch, waits for the GitHub run, and brings the PASS line back (confirmed: dev/github-test.sh:2) |
| `dev/tours.sh` | Says which tours and which test parts a run holds; `dev/test.sh` and the workflow read it (confirmed: dev/tours.sh:1-3, 76, 116, 132, 166) |
| `dev/odoo-till-tests.sh` | Runs Odoo's own till tests with the TecBase modules and compares the failures with a known list (confirmed: dev/odoo-till-tests.sh:2-10) |
| `dev/screens.sh`, `dev/screens.py`, `dev/till_screens.py` | Make a side-by-side page of the prototype and Odoo screens (confirmed: dev/screens.sh:2-7, dev/screens.py:1-3, dev/till_screens.py:1-3) |
| `dev/probe.sh` | Checks in 30 seconds or less that the Odoo container answers (confirmed: dev/probe.sh:2-3) |
| `dev/proof-check.sh` | Lists each commit that changes `addons/` or `dev/` and has no PASS line (confirmed: dev/proof-check.sh:2-6) |
| `dev/odoo-src.sh` | Copies Odoo's code out of the image into `odoo-src/`, to read it (confirmed: dev/odoo-src.sh:2-3) |
| `dev/ci/container` | Stands in for Apple's `container` on the GitHub runner; Docker does the work (confirmed: dev/ci/container:2-4) |
| `dev/ci/logged` | Puts the clock time before each log line on the GitHub runner, and writes `.kiss/test.log` (confirmed: dev/ci/logged:2-6) |
| `dev/*.test.sh`, `dev/ci/container.test.sh` | Check the scripts themselves, with no container (confirmed: dev/start.test.sh:2-4, dev/rerun.test.sh:2-3, dev/tours.test.sh:2, dev/parts.test.sh:2-3, dev/till-retry.test.sh:2-3, dev/github-test.test.sh:2-3, dev/ci/container:5) |

## The GitHub test workflow

- A push to a branch `ci/**` or `ci-full/**` starts the workflow (confirmed: .github/workflows/test.yml:11-13).
- Each job that runs the scripts of `dev/` uses `ubuntu-24.04-arm` and puts `dev/ci` first on the PATH, so these scripts run as they are (confirmed: .github/workflows/test.yml:23, 34-35).
- A `ci/` branch runs `dev/test.sh` for the four TecBase modules in 14 parts side by side (confirmed: .github/workflows/test.yml:18-37).
- Both branches also run the job `deploy`, on `ubuntu-24.04` and on `ubuntu-26.04` (confirmed: .github/workflows/test.yml:47-55). See [The deploy job](#the-deploy-job).
- Odoo's click test runs as admin and as Odoo's demo user, each in Light and in Dark (confirmed: addons/tecbase/tests/test_click.py:79-100). Part `f` runs the Light classes and part `g` the Dark classes (confirmed: dev/tours.sh:92-93); the second pass repeats them in `upd` and `upe` (confirmed: dev/tours.sh:122-123), and the full check in `1b`, `2c` (Light) and `1c`, `2d` (Dark) (confirmed: dev/tours.sh:145-146).
- The job `proof` runs only when every part and the deploy job passed. It writes `PASS <modules> at <sha>` (confirmed: .github/workflows/test.yml:553-592).
- A `ci-full/` branch runs `dev/test.sh --all` in 9 parts, `dev/test.sh --image`, and Odoo's till tests in 3 parts (confirmed: .github/workflows/test.yml:594-661).
- The job `proof-full` needs all parts and the deploy job, checks the parts together and writes two PASS lines (confirmed: .github/workflows/test.yml:672-713).
- `dev/github-test.sh` pushes the branch, waits for the run, and adds the PASS lines to `.kiss/proofs.log` of the main checkout (confirmed: dev/github-test.sh:3-8, 95-99).

## A Business server

One Business has one Ubuntu server. The operator guides are in [docs/operations](docs/operations/set-up-a-business.md).

### The one line and the `tecbase` command

1. The one line downloads `deploy/install.sh` from the branch `main` of the public repo and runs it as root (confirmed: deploy/install.sh:2-3, 9).
2. The installer puts `deploy/tecbase.sh` at `/usr/local/bin/tecbase` by one rename, so a download that fails leaves the old command (confirmed: deploy/install.sh:10-14).
3. It starts `tecbase setup` at once, with the terminal as its input (confirmed: deploy/install.sh:15-17).

- The commands are `help`, `setup`, `status`, `update`, `install`, `backup`, `restore` and `logs` (confirmed: deploy/tecbase.sh:26-39, 937-943).
- One command at a time changes the server: `setup`, `backup`, `restore`, `update` and `install` take one lock (confirmed: deploy/tecbase.sh:45-51, 939).
- `setup` checks the server before it changes anything: root, Ubuntu 24.04 or 26.04, the free disk, and ports 80 and 443 (confirmed: deploy/tecbase.sh:152-175).
- In public mode `setup` also checks that the domain points at the server (confirmed: deploy/tecbase.sh:197-207, 328).
- `setup` installs Docker when the server has none (confirmed: deploy/tecbase.sh:369-372).

### The containers and their volumes

Docker Compose runs three containers, from the file that `setup` writes (confirmed: deploy/tecbase.sh:253-282).

| Container | Image | What it keeps |
|---|---|---|
| `db` | `postgres:17` | The volume `db`: the databases (confirmed: deploy/tecbase.sh:259-265) |
| `odoo` | `ghcr.io/rex57/tecbase:<version>` | The volume `odoo`: Odoo's files; the folder `/var/backups/tecbase` of the server: the backups (confirmed: deploy/tecbase.sh:15, 24, 266-274) |
| `caddy` | `caddy:2` | The volume `caddy`: the certificates (confirmed: deploy/tecbase.sh:275-281) |

- Only Caddy publishes ports, 80 and 443. It sends each request to Odoo's port 8069 (confirmed: deploy/tecbase.sh:232-252, 279).
- In public mode Caddy gets the certificate by itself. In proxy mode a proxy in front of the server has it, and Caddy answers on port 80 only (confirmed: deploy/tecbase.sh:234-239, 244-251). A third mode, `test`, has Caddy's own certificate, and the questions do not offer it (confirmed: deploy/tecbase.sh:240-243, 321-327).
- Odoo serves the one database `tecbase`, and its database manager is off (confirmed: deploy/tecbase.sh:19, 223-231).

### The files on the server

| Path | What it holds |
|---|---|
| `/opt/tecbase/` | The files below; only root opens the folder (confirmed: deploy/tecbase.sh:13, 395) |
| `secrets` | The password of PostgreSQL (confirmed: deploy/tecbase.sh:220-221) |
| `settings` | The answers of `setup` (confirmed: deploy/tecbase.sh:222) |
| `odoo.conf`, `Caddyfile`, `compose.yaml` | The configuration of the three containers; `compose.yaml` names the exact version (confirmed: deploy/tecbase.sh:217-284) |
| `restore-cut`, `compose.next.yaml` | There only while a restore, an update or an install runs, or after one that was cut (confirmed: deploy/tecbase.sh:21-23) |
| `/var/backups/tecbase/` | The backups of `tecbase backup`, each with its version beside it; the daily backups are in its folder `tecbase` (confirmed: deploy/tecbase.sh:24, 563-598) |
| `/var/log/tecbase.log` | The output of each step (confirmed: deploy/tecbase.sh:14) |

### How an update, an install and a restore keep the data

1. `update` and `install` stop TecBase, make a backup and load it as a second database, `tecbase_new` (confirmed: deploy/tecbase.sh:20, 811-813).
2. The modules update or install in that second copy, and it must answer before it goes in place (confirmed: deploy/tecbase.sh:814-827).
3. When a step fails, the data and the version from before come back by themselves (confirmed: deploy/tecbase.sh:655-674, 835-837).
4. After a power loss, the marker `restore-cut` says what was cut (confirmed: deploy/tecbase.sh:21-23).
   - After a cut update or install, the next command that changes the server finishes or undoes it. When the new version does not answer, it asks first (confirmed: deploy/tecbase.sh:52-85, 86-97).
   - A restore that was cut in the middle of its swap is finished only by `tecbase restore`. The other commands stop and name it (confirmed: deploy/tecbase.sh:52-85, 939).

- `restore` also loads the backup beside the data in use, and puts it in place after that (confirmed: deploy/tecbase.sh:768-776).
- `update` then puts the `tecbase` command of the new image on the server (confirmed: deploy/tecbase.sh:876, 880-892).

### The release

- A pushed tag such as `v1.2.3` starts the release workflow, which runs `deploy/release.sh` (confirmed: .github/workflows/release.yml:4-7, 26-29).
- The script builds the amd64 image and pushes it to `ghcr.io/rex57/tecbase` as `<version>`. The highest version is also `latest` (confirmed: deploy/release.sh:41-45, 59-67).
- It refuses a commit that has no passed run of the test workflow, and a package that anyone can read (confirmed: deploy/release.sh:13-26, 31-40, 50-58).

### The deploy job

- The job runs the life of a server on `ubuntu-24.04` and `ubuntu-26.04`, in each test run (confirmed: .github/workflows/test.yml:47-58).
- It runs the script test `deploy/tecbase.test.sh` and a dry run of the release, which pushes nothing (confirmed: .github/workflows/test.yml:74-90).
- It runs the one line of the pushed commit, then each `tecbase` command, with failures and power losses (confirmed: .github/workflows/test.yml:93-548).
- When a step fails, the job shows the last 200 lines of the server's log (confirmed: .github/workflows/test.yml:549-551).
- It uses the mode `test`, so no run checks a real domain or a real certificate (confirmed: .github/workflows/test.yml:57-58).
- `deploy/tecbase.test.sh` and `deploy/release.test.sh` run with fakes, also on the Mac (confirmed: deploy/tecbase.test.sh:2-5, deploy/release.test.sh:2).

## Code map

### `addons/tecbase/`

| Folder | What is in it |
|---|---|
| `addons/tecbase/` | The manifest, and the install hook that removes Odoo's online services and installs the Pop-up module (confirmed: addons/tecbase/__manifest__.py:1-96, addons/tecbase/__init__.py:16-27) |
| `models/` | Python extensions of Odoo's models: figure cards, Dashboard panels, count columns, Effect texts, the settings switches, the module lock, the till card, the Session Report and the stock page (confirmed: addons/tecbase/models/__init__.py:1-20) |
| `views/` | XML views: the settings form, the till templates, stock, Invoicing, Expenses, list columns, Dashboard views, Contacts and Odoo's texts in TecBase words (confirmed: addons/tecbase/__manifest__.py:40-49) |
| `data/` | The product's records (the backup, the app tiles, the switched-off update ping) and the menus that Odoo 20 lacks (confirmed: addons/tecbase/__manifest__.py:38-39) |
| `static/src/` | The web client parts: figure cards, the Dashboard view, the Contacts page, buttons and list helpers (confirmed: addons/tecbase/__manifest__.py:52-74) |
| `static/src/pos/` | The till's own parts: order, payment, texts and the till screen (confirmed: addons/tecbase/__manifest__.py:75-78) |
| `static/tests/` | JavaScript unit tests and helpers of the browser tests (confirmed: addons/tecbase/__manifest__.py:79-91) |
| `static/tests/tours/` | The browser tours that the Python tests start (confirmed: addons/tecbase/__manifest__.py:84) |
| `tests/` | The Python tests of the module (inferred: the folder holds `test_*.py` files and an `__init__.py`) |

### `addons/tecbase_theme/`

| Folder | What is in it |
|---|---|
| `addons/tecbase_theme/` | The manifest and the install hook for the e-mail button colour (confirmed: addons/tecbase_theme/__manifest__.py:1-112, addons/tecbase_theme/hooks.py:1-5) |
| `controllers/` | The `/app` routes and the web app manifest (confirmed: addons/tecbase_theme/controllers/main.py:8-44) |
| `models/` | The Appearance cookie, the version text, the Role, the Apps home menus, list columns, avatars and mail changes (confirmed: addons/tecbase_theme/models/__init__.py:1-10) |
| `views/` | QWeb templates: the web client page, the login page, mail, portal and report layouts, and the partner views (confirmed: addons/tecbase_theme/__manifest__.py:13-17) |
| `data/` | The TecBase Bot partner, the staff invite e-mail, the Apps home action and the account page actions (confirmed: addons/tecbase_theme/__manifest__.py:9-12) |
| `static/fonts/` | The DM Sans font files and their licence (confirmed: addons/tecbase_theme/static/src/scss/fonts.scss:1-4) |
| `static/src/` | The web client parts: the top bar, the user menu, Appearance, the `/app` address, debranding, the Menu sheet and record styles (confirmed: addons/tecbase_theme/__manifest__.py:30-56) |
| `static/src/account_page/` | The Profile, Overview and Notification settings pages (confirmed: addons/tecbase_theme/data/account_page_data.xml:3-22) |
| `static/src/apps_home/` | The Apps home (confirmed: addons/tecbase_theme/static/src/apps_home/apps_home.js:19, 57) |
| `static/src/settings_page/`, `static/src/title_bar/` | The Settings page and the Title bar (confirmed: addons/tecbase_theme/__manifest__.py:53-54) |
| `static/src/img/` | The logo, the app icons and the favicon (inferred: the file names, such as `img/apps/crm.svg` and `favicon.ico`) |
| `static/src/pos/` | The till's login screen and customer display templates (confirmed: addons/tecbase_theme/__manifest__.py:80, 88) |
| `static/src/scss/` | The styles, Light and Dark, for the web client, the login page and the till (confirmed: addons/tecbase_theme/__manifest__.py:21-101) |
| `static/src/tours/` | The rollback tour and the `/app` address tour (confirmed: addons/tecbase_theme/__manifest__.py:102-105) |
| `static/tests/` | JavaScript unit tests (confirmed: addons/tecbase_theme/__manifest__.py:106-108) |
| `tests/` | The Python tests of the module (inferred: the folder holds `test_*.py` files, `common.py` and an `__init__.py`) |

### `addons/tecbase_form_dialog/`

| Folder | What is in it |
|---|---|
| `addons/tecbase_form_dialog/` | The manifest; the module has no Python models (confirmed: addons/tecbase_form_dialog/__manifest__.py:1-20) |
| `static/src/` | The Pop-up: Odoo's form dialog in which X and Escape save before the close (confirmed: addons/tecbase_form_dialog/static/src/form_dialog.js:37-39) |
| `static/tests/tours/` | The Pop-up tour (confirmed: addons/tecbase_form_dialog/__manifest__.py:14-16) |
| `tests/` | The Python tests of the Pop-up (inferred: the folder holds `test_popup.py` and `test_popup_crm.py`) |

### `addons/tecbase_kitchen/`

| Folder | What is in it |
|---|---|
| `addons/tecbase_kitchen/` | The manifest (confirmed: addons/tecbase_kitchen/__manifest__.py:1-28) |
| `models/` | The stations, the tickets and their dishes, the step from Odoo's preparation lines to tickets, the categories that the till gets, and the switch of the app's menu (confirmed: addons/tecbase_kitchen/models/__init__.py:1-6) |
| `security/` | The Kitchen right, and who can read the tickets and change the stations (confirmed: addons/tecbase_kitchen/security/kitchen_security.xml:3-16, addons/tecbase_kitchen/security/ir.access.csv:2-4) |
| `data/` | The two stations that come with the app, Kitchen and Bar (confirmed: addons/tecbase_kitchen/data/kitchen_stations.xml:3-13) |
| `views/` | The list of tickets, the list and the form of the stations, and the menus (confirmed: addons/tecbase_kitchen/views/kitchen_views.xml:3-96, addons/tecbase_kitchen/views/kitchen_menus.xml:3-17) |
| `static/src/board/` | The board: its three columns, the sound and the line that says the connection is lost (confirmed: addons/tecbase_kitchen/static/src/board/board.js:10-14, 97-120, addons/tecbase_kitchen/static/src/board/board.xml:18) |
| `static/src/pos/` | The till's part: the Order button, the print beside the sync, the split bill and the kitchen state on the floor plan (confirmed: addons/tecbase_kitchen/static/src/pos/pos_config.js:4-9, addons/tecbase_kitchen/static/src/pos/pos_store.js:23-141, addons/tecbase_kitchen/static/src/pos/split_bill.js:4-14, addons/tecbase_kitchen/static/src/pos/floor_plan.js:10-47) |
| `static/tests/tours/` | The tour of the empty board (confirmed: addons/tecbase_kitchen/static/tests/tours/kitchen_tour.js:3-11) |
| `tests/` | The server tests, as a user with only the Kitchen right (confirmed: addons/tecbase_kitchen/tests/common.py:58, 64-67). The browser tests of the till with the board are in `addons/tecbase/tests/test_kitchen.py` (confirmed: addons/tecbase/tests/test_kitchen.py:34-72) |
