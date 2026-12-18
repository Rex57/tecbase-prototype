# Interfaces

> Status: current · Owner: Rex57 · Reviewed: 2026-12-18

Commit: 1854b79f951abe98551cead01cce2fbe85906302

This page lists what a person or another module uses: the HTTP routes, the `/app` web address, the server methods, the Settings switches, the user menu and the dev commands.
How the parts fit is in [ARCHITECTURE.md](../../ARCHITECTURE.md). The fields and records are in [the data reference](data.md).

## HTTP routes

TecBase has one controller file: `addons/tecbase_theme/controllers/main.py` (inferred: `controllers/` exists only in `tecbase_theme`).

| Route | Kind | What it does |
|---|---|---|
| `/web`, `/app`, `/app/<path>`, `/scoped_app/<path>` | `http`, `auth="none"` | Serves Odoo's web client (confirmed: addons/tecbase_theme/controllers/main.py:10-12, 18) |
| `/odoo`, `/odoo/<path>` | `http`, `auth="none"` | Answers 302 to the same address under `/app`, with the query kept (confirmed: addons/tecbase_theme/controllers/main.py:13-17) |
| `/web/manifest.webmanifest` | Odoo's route | Gives the name "TecBase" when Settings has no name, the TecBase colours and the TecBase icons (confirmed: addons/tecbase_theme/controllers/main.py:21-29, addons/tecbase_theme/tests/test_brand.py:71) |
| The scoped app manifest | Odoo's route | Adds the TecBase colours to Odoo's answer (confirmed: addons/tecbase_theme/controllers/main.py:34-37) |
| `/web/service-worker.js` | Odoo's route | Adds the header `Service-Worker-Allowed: /app` (confirmed: addons/tecbase_theme/controllers/main.py:39-44, addons/tecbase_theme/tests/test_app_address.py:39-42) |

- A redirect always stays on the same host (confirmed: addons/tecbase_theme/controllers/main.py:16, test TestAppAddress.test_redirect_stays_on_this_host).
- Odoo's offline page `/odoo/offline` is not redirected (confirmed: test TestAppAddress.test_offline_page_not_redirected).
- The offline page and the app install pages use the TecBase icon (confirmed: addons/tecbase_theme/controllers/main.py:31-32).

Odoo routes that TecBase code calls:

| Route | Who calls it | Why |
|---|---|---|
| `/web/health` | `dev/start.sh` | To wait until Odoo answers (confirmed: dev/start.sh:93-96) |
| `/web/session/get_session_info` | The web client | Its answer holds `tecbase_role` (confirmed: addons/tecbase_theme/models/ir_http.py:19-23, addons/tecbase_theme/tests/test_theme.py:78) |
| `/report/pdf/point_of_sale.report_saledetails` | The Session Report | The PDF link of the chosen session (confirmed: addons/tecbase/models/pos_session.py:62) |

## The /app web address

- The address bar shows `/app` in place of `/odoo`. The router of the web client writes `/app` and reads both (confirmed: addons/tecbase_theme/static/src/app_address.js:7-26).
- The service worker registers with the scope `/app` (confirmed: addons/tecbase_theme/static/src/app_address.js:28-33).
- A click on an internal `/app` link stays in the web client (confirmed: addons/tecbase_theme/static/src/app_address.js:64-102).
- These client actions have their own path, so their address is `/app/<path>` (inferred: Odoo puts an action's path after `/odoo`, and app_address.js shows `/odoo` as `/app`):

| Path | Action | Page |
|---|---|---|
| `apps-home` | `tecbase_theme.action_apps_home`, tag `tecbase.apps_home` | The Apps home (confirmed: addons/tecbase_theme/data/apps_home_data.xml:4-8) |
| `profile` | `tecbase_theme.action_profile`, tag `tecbase.account` | Profile (confirmed: addons/tecbase_theme/data/account_page_data.xml:4-9) |
| `account-settings` | `tecbase_theme.action_overview`, tag `tecbase.account` | Overview (confirmed: addons/tecbase_theme/data/account_page_data.xml:11-16) |
| `notification-settings` | `tecbase_theme.action_notifications`, tag `tecbase.account` | Notification settings (confirmed: addons/tecbase_theme/data/account_page_data.xml:17-22) |
| `settings` | `base_setup.action_general_configuration` | General Settings, from the user menu (confirmed: addons/tecbase_theme/static/src/user_menu.js:28-30) |

## Server methods

Each method reads with the rights of the user who calls it, unless the table says otherwise (confirmed: addons/tecbase/models/figures.py:3-6).

### The Apps home

| Method | Returns | Callers |
|---|---|---|
| `ir.ui.menu.get_tecbase_home()` | The groups in order. Each group has its visible apps: `id`, `name`, `color`, `xmlid`, `icon` and `lines` (confirmed: addons/tecbase_theme/models/ir_ui_menu.py:27-46) | The Apps home, the Menu sheet and the account page (confirmed: addons/tecbase_theme/static/src/apps_home/apps_home.js:31, addons/tecbase_theme/static/src/menu_sheet.js:21, addons/tecbase_theme/static/src/account_page/account_page.js:120) |
| `ir.ui.menu._tecbase_home_counts()` | `{menu id: [lines]}`; `tecbase_theme` returns `{}` (confirmed: addons/tecbase_theme/models/ir_ui_menu.py:48-50) | `get_tecbase_home` (confirmed: addons/tecbase_theme/models/ir_ui_menu.py:32) |

- A module adds count lines to its app tile when it overrides `_tecbase_home_counts` (confirmed: addons/tecbase_theme/models/ir_ui_menu.py:49, test TestAppsHomeCounts.test_later_module_adds_a_line).
- `tecbase` adds the lines of the nine Base apps. Each line is a `{"text", "warning"}` dict (confirmed: addons/tecbase/models/ir_ui_menu.py:8-10, 71-83, 102-113).
- A count that fails is left out and written to the log; the other tiles still show (confirmed: addons/tecbase/models/ir_ui_menu.py:108-112, test TestAppsHomeCounts.test_failed_count).
- The Apps home leaves out Discuss, Calendar, Dashboards and Settings (confirmed: addons/tecbase_theme/models/ir_ui_menu.py:3-9).

### Figure cards: `tecbase_figures(domain)`

- It returns the cards for the records of the screen's search: `[{"key", "label", "value", "note", "tone"}]`, with the value as text (confirmed: addons/tecbase/models/figures.py:3-4).
- A figure that the user may not read has no card (confirmed: addons/tecbase/models/figures.py:4).
- The web client asks for it on the screens of its `SCREENS` list (confirmed: addons/tecbase/static/src/figure_cards.js:11-29, 78).
- A model with more than one set of cards also takes `page` (confirmed: addons/tecbase/models/figures.py:177, 417, addons/tecbase/static/src/figure_cards.js:31-36).

| Model | Line |
|---|---|
| `crm.lead` | (confirmed: addons/tecbase/models/figures.py:176-177) |
| `crm.activity.report` | (confirmed: addons/tecbase/models/figures.py:255-256) |
| `res.partner` | (confirmed: addons/tecbase/models/figures.py:289-290) |
| `account.journal` | (confirmed: addons/tecbase/models/figures.py:361-362) |
| `hr.expense` | (confirmed: addons/tecbase/models/figures.py:416-417) |
| `pos.config` | (confirmed: addons/tecbase/models/figures.py:458-459) |
| `stock.picking.type` | (confirmed: addons/tecbase/models/figures.py:511-512) |
| `sale.report` | (confirmed: addons/tecbase/models/figures.py:549-550) |
| `purchase.report` | (confirmed: addons/tecbase/models/figures.py:625-626) |
| `stock.move` | (confirmed: addons/tecbase/models/figures.py:679-680) |
| `report.pos.order` | (confirmed: addons/tecbase/models/figures.py:712-713) |
| `account.invoice.report` | (confirmed: addons/tecbase/models/figures.py:752-753) |

Two more methods fill parts of these screens:

- `stock.picking.type.tecbase_stock_value(domain)` gives the stock value card. The web client asks for it alone, because it can take seconds (confirmed: addons/tecbase/models/figures.py:522-523, addons/tecbase/static/src/figure_cards.js:41-42).
- `account.journal.tecbase_todo()` gives the "To do" strip of the Invoicing Dashboard (confirmed: addons/tecbase/models/figures.py:389-390, addons/tecbase/static/src/figure_cards.js:140-142).

### Dashboard views: `tecbase_panels(domain, page)`

- TecBase adds the view type `dashboard` to Odoo's views and window actions (confirmed: addons/tecbase/models/dashboard.py:9-21).
- A Dashboard view calls `tecbase_panels` on its model and draws the panels it gets (confirmed: addons/tecbase/static/src/dashboard_view.js:30-45).
- A panel is `{"key", "kind", "title", "wide", "rows"}`. Its kind is `bars`, `columns`, `lines` or `table` (confirmed: addons/tecbase/models/figures.py:6-8).
- An error gives an empty Dashboard; the server log keeps the error (confirmed: addons/tecbase/static/src/dashboard_view.js:42-43).

| Model | Page | Line |
|---|---|---|
| `crm.lead` | CRM reports; `page` picks the set, such as `pipeline` | (confirmed: addons/tecbase/models/figures.py:228-232) |
| `crm.activity.report` | CRM activities | (confirmed: addons/tecbase/models/figures.py:250-251, 271-272) |
| `hr.expense` | Expenses, page `analysis` | (confirmed: addons/tecbase/models/figures.py:443-448) |
| `pos.config` | The tills' board: today's paid orders | (confirmed: addons/tecbase/models/figures.py:485-487) |
| `sale.report` | The four Sales reports | (confirmed: addons/tecbase/models/figures.py:540-541, 591-592) |
| `purchase.report` | Purchase analysis | (confirmed: addons/tecbase/models/figures.py:617-618, 639-640) |
| `vendor.delay.report` | Vendor performance | (confirmed: addons/tecbase/models/figures.py:652-653, 657-658) |
| `stock.move` | Moves analysis | (confirmed: addons/tecbase/models/figures.py:671-672, 693-694) |
| `report.pos.order` | Point of Sale orders | (confirmed: addons/tecbase/models/figures.py:704-705, 726-727) |
| `account.invoice.report` | Invoice analysis | (confirmed: addons/tecbase/models/figures.py:739-741, 774-775) |
| `account.bank.statement.line` | Cashflow analysis | (confirmed: addons/tecbase/models/figures.py:790-791, 795-796) |
| `account.analytic.line` | Analytic report | (confirmed: addons/tecbase/models/figures.py:802-804, 808-809) |
| `product.product` | Stock page, Items | (confirmed: addons/tecbase/models/stock_page.py:48-51) |
| `stock.quant` | Stock page, Locations | (confirmed: addons/tecbase/models/stock_page.py:95-98) |
| `stock.move.line` | Stock page, Movements | (confirmed: addons/tecbase/models/stock_page.py:124-126) |
| `pos.session` | Session Report; it also takes `session_id` | (confirmed: addons/tecbase/models/pos_session.py:24-27) |

- `product.product.tecbase_tab_counts(domain, page)` gives the count of each tab of the stock page (confirmed: addons/tecbase/models/stock_page.py:36-46, addons/tecbase/static/src/dashboard_view.js:92).
- The three stock page methods refuse a user who is not an Inventory user (confirmed: addons/tecbase/models/stock_page.py:17-20).

### Other server methods

| Method | What it does |
|---|---|
| `stock.picking.type.tecbase_new_transfer()` | Opens a new transfer of the operation; the operation card's New button calls it (confirmed: addons/tecbase/models/stock_picking_type.py:43-45, addons/tecbase/views/stock_views.xml:42) |
| `stock.quant.action_view_quants()` | Opens Stock by Location on its Dashboard page first (confirmed: addons/tecbase/models/stock_page.py:115-118) |
| `stock.quant.action_view_inventory()` | Adds the action's XML id to Odoo's action (confirmed: addons/tecbase/models/stock_quant.py:7-10) |
| `ir.http._tecbase_version()` | Gives "TecBase v<version>" from `TECBASE_VERSION`, or "TecBase dev" (confirmed: addons/tecbase_theme/models/ir_http.py:14-17) |
| `ir.http.session_info()` | Adds `tecbase_role` for a logged-in user (confirmed: addons/tecbase_theme/models/ir_http.py:19-23) |
| `res.users._tecbase_role()` | Gives "Owner" for the first admin, "Admin" for a Settings user and "User" for the others (confirmed: addons/tecbase_theme/models/res_users.py:15-20) |
| `ir.http.color_scheme()` | Gives "dark" when the cookie `color_scheme` is "dark", else "light" (confirmed: addons/tecbase_theme/models/ir_http.py:10-12) |
| `ir.module.module` install, upgrade and uninstall buttons | Refused for every user but the superuser (confirmed: addons/tecbase/models/ir_module.py:12-54, test TestInstallBlock.test_business_users_refused) |
| `ir.module.module.create()` and a write of `state` | Refused for every user but the superuser (confirmed: addons/tecbase/models/ir_module.py:56-65) |

- The version text shows in Settings and on the login page (confirmed: addons/tecbase/models/res_config_settings.py:68-69, addons/tecbase_theme/views/webclient_templates.xml:100).

## Settings switches

The switches are in General Settings (confirmed: addons/tecbase/views/res_config_settings_views.xml:3-6).

| Block | Switch | Field | What it does |
|---|---|---|---|
| TecBase apps | CRM, Sales, Point of Sale app, Contacts, Purchase, Inventory, Invoicing, Expenses, Employees | `tecbase_app_crm` … `tecbase_app_hr` (confirmed: addons/tecbase/models/res_config_settings.py:30-38) | Off archives the app's root menu for every user; on restores it. No data is deleted (confirmed: addons/tecbase/models/res_config_settings.py:5-17, 84-90, addons/tecbase/views/res_config_settings_views.xml:9-19) |
| Backup | Daily backup | `tecbase_daily_backup` (confirmed: addons/tecbase/models/res_config_settings.py:29) | Turns the job "Backup Scheduler" of `auto_backup` on or off (confirmed: addons/tecbase/models/res_config_settings.py:71-94, test TestDailyBackup.test_settings_switch) |
| (Odoo's edition line) | Version | `tecbase_version` (confirmed: addons/tecbase/models/res_config_settings.py:28) | Shows the TecBase version, read only (confirmed: addons/tecbase/views/res_config_settings_views.xml:28-31) |

- An app that is switched off stays off after a module update (confirmed: addons/tecbase/models/ir_ui_menu.py:97-100, test TestAppSwitches.test_pos_off_and_on).
- A menu that a person puts back by hand stays on (confirmed: addons/tecbase/models/ir_ui_menu.py:91-95, test TestAppSwitches.test_menu_put_back_by_hand_stays_on).
- Settings hides each box that opens Odoo's upgrade window, and each box of a module that TecBase lacks (confirmed: addons/tecbase/models/res_config_settings.py:40-66).
- Settings hides the boxes of the removed online services (confirmed: addons/tecbase/views/res_config_settings_views.xml:32-53).

## The user menu

The user menu shows these items, in this order; every other item stays out (confirmed: addons/tecbase_theme/static/src/user_menu.js:10-12, 48-53).

| Key | Item | What it does |
|---|---|---|
| `profile` | Profile | Opens the Profile page (confirmed: addons/tecbase_theme/static/src/user_menu.js:14-16) |
| `notification_settings` | Notification settings | Opens the Notification settings page (confirmed: addons/tecbase_theme/static/src/user_menu.js:18-20) |
| `im_status` | The user's status | Odoo's own item (inferred: user_menu.js lists the key, and no TecBase file adds it) |
| `appearance` | Appearance: Light, Dark or System | Keeps the choice in this browser and reloads the page (confirmed: addons/tecbase_theme/static/src/appearance.js:7-8, 25-56) |
| `settings` | Settings | Opens General Settings; only a user with Settings rights sees it (confirmed: addons/tecbase_theme/static/src/user_menu.js:22-31) |
| `log_out` | Log out | Odoo's own item (inferred: user_menu.js lists the key, and no TecBase file adds it) |

- The menu shows the user's Role from the server (confirmed: addons/tecbase_theme/static/src/user_menu.js:39-46).

## Dev commands

Each script prints its usage and exits 2 on a wrong call (confirmed: dev/start.sh:19, dev/test.sh:28, dev/test-one.sh:6, dev/github-test.sh:18).

### `dev/start.sh [--demo] [--db <name>] [--no-restart]`

The usage line (confirmed: dev/start.sh:3).

| Option | What it does |
|---|---|
| (none) | Uses the database `tecbase` (confirmed: dev/start.sh:28) |
| `--demo` | Uses the database `tecbase_demo`, made with Odoo's demo data (confirmed: dev/start.sh:17, 28, 107) |
| `--db <name>` | Uses this database. A checkout that is not the main one must give it (confirmed: dev/start.sh:16, 22-27) |
| `--no-restart` | Leaves a running Odoo server as it is, and skips the module update (confirmed: dev/start.sh:5, 18, 67, 121) |
| `START_NO_DB=1` (environment) | Starts the servers only, with no dev database (confirmed: dev/start.sh:23, 100) |

What it does, in order:

1. Starts Apple's container system when it does not run (confirmed: dev/start.sh:54-55).
2. Builds the image `tecbase:dev` from the `dev-test` stage when the Odoo container does not exist (confirmed: dev/start.sh:29, 69-72).
3. Starts `tecbase-dev-db` (PostgreSQL 17) and `tecbase-dev-odoo`, which mounts `addons/` and `oca/` (confirmed: dev/start.sh:80-91).
4. Makes the database with the country MY when it has no installed `base` module (confirmed: dev/start.sh:101-108).
5. Installs each `addons/` module that the database lacks (confirmed: dev/start.sh:110-120).
6. Updates every installed TecBase module, and restarts a server that ran before (confirmed: dev/start.sh:121-135).
7. Prints the address `http://127.0.0.1:8069` and the database name (confirmed: dev/start.sh:136).

### `dev/test.sh <module> | --all | --image [--quick | --commit | --part <part>] [--db <name>_test] [--tags <test tags>]`

The usage line (confirmed: dev/test.sh:3, 28).

| Option | What it does |
|---|---|
| `<module>` | Tests these modules, from a saved copy of a database with Odoo's own modules only (confirmed: dev/test.sh:4, 39, 196-240) |
| `--all` | Tests every module of `addons/` from a fresh database, both passes in full (confirmed: dev/test.sh:7-8, 32) |
| `--image` | Builds the shipped image and tests `tecbase` in a container of it, one pass, no upgrade (confirmed: dev/test.sh:8, 33, 182-194, 268) |
| `--quick` | Install and tests only, no update pass; not with `--all` or `--image` (confirmed: dev/test.sh:6, 34, 43, 262-265) |
| `--commit` | The tours of the areas that HEAD's files touch, and the cross-app tour (confirmed: dev/test.sh:5, 35, 63-69) |
| `--part <part>` | One part of the GitHub run: `a` to `g`, `rest`, `upa` to `upe`, `uprest`; with `--all`: `1a` to `1c`, `1rest`, `2a` to `2d`, `2rest` (confirmed: dev/test.sh:9-13, 36, 54-62, dev/tours.sh:76, 116, 132) |
| `--db <name>_test` | The test database, default `tecbase_test`. The script deletes it and makes it again, so the name must end in `_test` (confirmed: dev/test.sh:16, 19, 31, 46-47) |
| `--tags <test tags>` | Runs these tests in place of the modules' own; it implies `--quick` (confirmed: dev/test.sh:15, 37) |

- `--part` does not go with `--quick`, `--commit`, `--tags` or `--image` (confirmed: dev/test.sh:45).
- `--commit` does not go with `--all`, `--image`, `--quick` or `--tags` (confirmed: dev/test.sh:44).
- After the first pass, a full run installs and uninstalls `sale_product_matrix`, switches Point of Sale off, upgrades every module, and checks that Point of Sale stays off (confirmed: dev/test.sh:270-296).
- The second pass runs every other test and each screen and till tour once (confirmed: dev/test.sh:298-301).
- A run with `tecbase_form_dialog` ends with its uninstall and the rollback test (confirmed: dev/test.sh:303-332).
- A browser test that stopped before its first step runs once more alone (confirmed: dev/test.sh:103-155).
- Each run takes a free HTTP port from 8079 up (confirmed: dev/test.sh:90-101, 146-151).
- A full pass writes `PASS <label> at <sha>` to `.kiss/proofs.log` of the main checkout (confirmed: dev/test.sh:161-176).
- Changes in `addons/` or `dev/` that are not committed give no PASS line (confirmed: dev/test.sh:162-170).
- A part prints `PART <part> OK: <n> tests`; `--quick` prints `QUICK PASS` (confirmed: dev/test.sh:260, 263, 333).

### `dev/test-one.sh <db> <test tags>`

The usage line, for example `dev/test-one.sh tecbase_test /tecbase:TestX.test_y` (confirmed: dev/test-one.sh:3).

- It is for the work loop only, never for a ticket's proof (confirmed: dev/test-one.sh:2).
- It starts the servers with no dev database (confirmed: dev/test-one.sh:8-9).
- It installs the module of each tag when the database lacks it (confirmed: dev/test-one.sh:10-16).
- It deletes the cached asset bundles of the database (confirmed: dev/test-one.sh:17-19).
- It runs the tests on a random port from 8200 to 8899 (confirmed: dev/test-one.sh:20-21).

### `dev/github-test.sh [--full] [<commit>]`

The usage line; the commit is HEAD when none is given (confirmed: dev/github-test.sh:3, 14-21).

| Option | What it does |
|---|---|
| (none) | Pushes the commit to `ci/<short sha>` and waits for one PASS line (confirmed: dev/github-test.sh:4-5, 26-27) |
| `--full` | Pushes to `ci-full/<short sha>`: `--all`, `--image` and Odoo's till tests; waits for two PASS lines (confirmed: dev/github-test.sh:4-5, 17, 26-27) |
| `GT_POLL` (environment) | Seconds between two asks, default 20 (confirmed: dev/github-test.sh:10, 30) |
| `GT_WAIT` (environment) | Gives up after this many seconds, default 7200 (confirmed: dev/github-test.sh:10, 52, 58) |

- It refuses a commit whose tree has no `.github/workflows/test.yml` (confirmed: dev/github-test.sh:24-25).
- The push and the delete of the branch use a fixed gh account; every other call uses the active gh account (confirmed: dev/github-test.sh:9, 32-33).
- It deletes the remote branch at the end (confirmed: dev/github-test.sh:35).
- It checks that each PASS line names the full sha, and adds it to `.kiss/proofs.log` of the main checkout (confirmed: dev/github-test.sh:73-82).
- Exit 1: the run failed. It prints the failed tests and keeps the logs in `.kiss/github/<short sha>/` (confirmed: dev/github-test.sh:7-8, 62-71).

### Other dev commands

| Command | Usage |
|---|---|
| `dev/odoo-till-tests.sh` | No option, `--read <log>`, `--part <part> [--read <log>]` or `--join <summary>...` (confirmed: dev/odoo-till-tests.sh:3-10) |
| `dev/screens.sh <app>` | One app of `dev/screens/`, or `till` (confirmed: dev/screens.sh:3-7, 10) |
| `dev/probe.sh` | Exit 0 when the Odoo container answers, 1 when it does not (confirmed: dev/probe.sh:3) |
| `dev/proof-check.sh` | Lists commits with no PASS line (confirmed: dev/proof-check.sh:2-6) |
| `dev/odoo-src.sh` | No option; needs the image `tecbase:dev` (confirmed: dev/odoo-src.sh:3) |
