# Data

> Status: current · Owner: Rex57 · Reviewed: 2026-12-18

Commit: 1854b79f951abe98551cead01cce2fbe85906302

This page lists every model, field and record that the TecBase modules add or change, and where the data is kept.
The server methods are in [the interfaces reference](interfaces.md). How the parts fit is in [ARCHITECTURE.md](../../ARCHITECTURE.md).

## Models

- TecBase adds no new database model. Each class of `addons/*/models/` extends an Odoo model with `_inherit` (inferred: every model class read at this commit has `_inherit` and no `_name`).
- So TecBase has no access rights file of its own (inferred: no `security/` folder in `addons/`).
- The only new model in the repo is `db.backup` of OCA `auto_backup` (confirmed: oca/auto_backup/models/db_backup.py:45-48).

## New and changed fields

"Computed" means a computed field with no `store=True`: Odoo computes it on each read and keeps no column. "Stored" means a database column.

### `tecbase`

| Model | Field | Type | Kind | Evidence |
|---|---|---|---|---|
| `account.move`, `sale.order`, `purchase.order`, `stock.picking` | `tecbase_effect` ("Effect") | Char | Computed | (confirmed: addons/tecbase/models/effects.py:9-12, 24-27, 39-42, 57-60) |
| `account.move` | `nb_expenses` (Odoo's) | Integer | Changed: computed with the user's rights | (confirmed: addons/tecbase/models/account_move.py:7) |
| `account_edi_proxy_client.user` | `private_key_id`, `refresh_token` (Odoo's) | Many2one, Char | Changed: not exportable; the record's name is `edi_identification` | (confirmed: addons/tecbase/models/account_edi_proxy_user.py:4-9) |
| `hr.expense`, `hr.expense.split` | `product_id` (Odoo's) | Many2one | Changed: label "Category" | (confirmed: addons/tecbase/models/hr_expense.py:4-13) |
| `hr.expense.split.wizard` | `total_amount_currency_original`, `currency_id` (Odoo's) | Monetary, Many2one | Changed: read with the user's rights | (confirmed: addons/tecbase/models/hr_expense.py:16-22) |
| `ir.ui.view` | `type` (Odoo's) | Selection | Changed: adds `dashboard` | (confirmed: addons/tecbase/models/dashboard.py:9-12) |
| `ir.actions.act_window.view` | `view_mode` (Odoo's) | Selection | Changed: adds `dashboard`; its rows go when the module goes | (confirmed: addons/tecbase/models/dashboard.py:18-21) |
| `ir.ui.menu` | `tecbase_hidden` | Boolean | Stored | (confirmed: addons/tecbase/models/ir_ui_menu.py:86-89) |
| `loyalty.program` | `tecbase_balance` ("Balance") | Monetary | Computed | (confirmed: addons/tecbase/models/loyalty_program.py:4-7) |
| `myinvois.document` | `tecbase_total` ("Total") | Monetary | Computed | (confirmed: addons/tecbase/models/myinvois_document.py:4-7) |
| `pos.config` | `tecbase_card` ("Card on the dashboard") | Json | Computed | (confirmed: addons/tecbase/models/pos_config.py:7-10) |
| `pos.session` | `tecbase_sales` ("Sales") | Monetary | Computed | (confirmed: addons/tecbase/models/pos_session.py:11-15) |
| `pos.session` | `tecbase_cash_difference` ("Cash Difference") | Monetary | Stored, read only, not copied; written at the close | (confirmed: addons/tecbase/models/pos_session.py:16-17, 65-72) |
| `res.config.settings` | `tecbase_version` ("Version") | Char | Computed | (confirmed: addons/tecbase/models/res_config_settings.py:25-28) |
| `res.config.settings` | `tecbase_daily_backup`, `tecbase_app_crm`, `tecbase_app_sale`, `tecbase_app_point_of_sale`, `tecbase_app_contacts`, `tecbase_app_purchase`, `tecbase_app_stock`, `tecbase_app_account`, `tecbase_app_hr_expense`, `tecbase_app_hr` | Boolean | Settings fields: read from the menus and the backup job, written back to them | (confirmed: addons/tecbase/models/res_config_settings.py:29-38, 76-94) |
| `stock.picking.type` | `tecbase_week` ("Done this week") | Json | Computed | (confirmed: addons/tecbase/models/stock_picking_type.py:10-13) |
| `stock.picking.type` | `tecbase_till` ("Operation of a till") | Boolean | Computed | (confirmed: addons/tecbase/models/stock_picking_type.py:14) |

The count columns of the set-up lists are computed fields with no column. Each is one grouped read with the user's rights; a user who may not read the counted model sees 0 (confirmed: addons/tecbase/models/counts.py:1-6, 18-25).

| Model | Field | Type | Evidence |
|---|---|---|---|
| `crm.recurring.plan` | `tecbase_opportunity_count` | Integer | (confirmed: addons/tecbase/models/counts.py:28-31) |
| `crm.tag` | `tecbase_lead_count`, `tecbase_order_count` | Integer | (confirmed: addons/tecbase/models/counts.py:37-41) |
| `product.pricelist` | `tecbase_rule_count` | Integer | (confirmed: addons/tecbase/models/counts.py:50-53) |
| `sale.order.template` | `tecbase_line_count`, `tecbase_order_count` | Integer | (confirmed: addons/tecbase/models/counts.py:59-63) |
| `account.payment.term` | `tecbase_partner_count` | Integer | (confirmed: addons/tecbase/models/counts.py:72-75) |
| `restaurant.floor` | `tecbase_table_count`, `tecbase_seat_count` | Integer | (confirmed: addons/tecbase/models/counts.py:91-95) |
| `stock.warehouse` | `tecbase_location_count` | Integer | (confirmed: addons/tecbase/models/counts.py:104-107) |
| `stock.location` | `tecbase_product_count` | Integer | (confirmed: addons/tecbase/models/counts.py:113-116) |
| `stock.route` | `tecbase_applies_to`, `tecbase_steps` | Char | (confirmed: addons/tecbase/models/counts.py:131-135) |
| `barcode.nomenclature` | `tecbase_rule_count` | Integer | (confirmed: addons/tecbase/models/counts.py:162-165) |
| `account.journal.group` | `tecbase_journal_count` | Integer | (confirmed: addons/tecbase/models/counts.py:171-174) |
| `account.tax.group` | `tecbase_tax_count` | Integer | (confirmed: addons/tecbase/models/counts.py:180-183) |
| `product.category` | `tecbase_product_count` | Integer | (confirmed: addons/tecbase/models/counts.py:189-192) |
| `pos.category` | `tecbase_product_count` | Integer | (confirmed: addons/tecbase/models/counts.py:206-209) |
| `res.partner` | `tecbase_order_count`, `tecbase_quote_count` (Integer), `tecbase_last_order` (Date), `tecbase_sales_year` (Monetary) | See the field | (confirmed: addons/tecbase/models/counts.py:225-234) |
| `crm.team` | `tecbase_member_count`, `tecbase_open_count` (Integer), `tecbase_pipeline`, `tecbase_invoiced` (Monetary), `tecbase_currency_id` (Many2one to `res.currency`) | See the field | (confirmed: addons/tecbase/models/counts.py:260-269) |

- The `crm.team` list shows "Invoiced this month" only to a user who may read invoices (confirmed: addons/tecbase/models/counts.py:302-314).

### `tecbase_theme`

| Model | Field | Type | Kind | Evidence |
|---|---|---|---|---|
| `ir.ui.menu` | `tecbase_group`: `sales`, `customers`, `marketing`, `supply_chain`, `finance`, `other` | Selection | Stored; empty means Other | (confirmed: addons/tecbase_theme/models/ir_ui_menu.py:15-23) |
| `ir.ui.menu` | `tecbase_color` | Char | Stored; empty means TecBase blue | (confirmed: addons/tecbase_theme/models/ir_ui_menu.py:24-25) |
| `res.company` | `email_secondary_color` (Odoo's) | Char | Changed: default `#205ad2` | (confirmed: addons/tecbase_theme/models/res_company.py:4-8) |
| `res.users` | `odoobot_state`, `odoobot_failed` (Odoo's fields of the TecBase Bot) | Selection, Boolean | Changed: labels "Bot Status" and "Bot Failed" | (confirmed: addons/tecbase_theme/models/res_users.py:7-8) |
| `res.users` | `notification_type` (Odoo's) | Selection | Changed: the value `inbox` reads "In TecBase" | (confirmed: addons/tecbase_theme/models/res_users.py:9-13) |

### `tecbase_form_dialog`

- The module adds no field and no record. It has no Python models and no data files (confirmed: addons/tecbase_form_dialog/__manifest__.py:1-20).

## Records

### `tecbase`: `data/tecbase_data.xml`

| Record | What it sets | Updates | Evidence |
|---|---|---|---|
| `mail.ir_cron_module_update_notification` (`ir.cron`) | Off: no update ping to odoo.com | Each module update sets it again | (confirmed: addons/tecbase/data/tecbase_data.xml:3-6) |
| `base.menu_management` (`ir.ui.menu`) | The Apps menu is archived for every user | Each update | (confirmed: addons/tecbase/data/tecbase_data.xml:7-10) |
| The root menus of the nine Base apps (`ir.ui.menu`) | `tecbase_group`, `tecbase_color` and the app icon | Each update | (confirmed: addons/tecbase/data/tecbase_data.xml:11-21) |
| `calendar.mail_menu_calendar`, `base.menu_administration` (`ir.ui.menu`) | The TecBase app icon | Each update | (confirmed: addons/tecbase/data/tecbase_data.xml:22-23) |
| `account.group_account_manager` (`res.groups`) | Implies the basic and read-only Invoicing groups | Each update | (confirmed: addons/tecbase/data/tecbase_data.xml:24-28) |
| `hr_expense.ir_rule_hr_expense_split_accountant`, `hr_expense.access_hr_expense_split_manager` (`ir.access`) | The split wizard's lines need the right to read the expense | Each update | (confirmed: addons/tecbase/data/tecbase_data.xml:29-36) |
| `account.disable_dashboard_kpis` (`ir.config_parameter`) | True: the Invoicing Dashboard shows TecBase's figures | Each update | (confirmed: addons/tecbase/data/tecbase_data.xml:37-38) |
| `auth_signup.invitation_scope` (`ir.config_parameter`) | `b2b`: customer accounts on invitation | Install only (`noupdate`) | (confirmed: addons/tecbase/data/tecbase_data.xml:40-42) |
| `base.group_user` (`res.groups`) | Implies product variants, leads and recurring revenues | Install only | (confirmed: addons/tecbase/data/tecbase_data.xml:43-46) |
| `tecbase.db_backup_daily` (`db.backup`) | Method `local`, format `zip`, kept 14 days, the module's default folder | Install only | (confirmed: addons/tecbase/data/tecbase_data.xml:47-52, test TestDailyBackup.test_backup_record_and_job) |

### `tecbase`: `data/menus.xml` and the views

| File | What it adds or changes | Evidence |
|---|---|---|
| `data/menus.xml` | 14 window actions (new ones, and changes to Odoo's), 26 menus, 1 server action (Register), and changes to 11 of Odoo's menus: groups, parent, name | (confirmed: addons/tecbase/data/menus.xml:1-202) |
| `views/dashboard_views.xml` | 19 Dashboard views, 18 window actions (mostly Odoo's report actions, now with `dashboard` first), 16 action views, and Odoo's Session Report menu pointed at TecBase's action | (confirmed: addons/tecbase/views/dashboard_views.xml:1-307) |
| `views/list_views.xml` | 51 list views and 1 window action | (confirmed: addons/tecbase/views/list_views.xml:1-739) |
| `views/odoo_texts.xml` | Odoo's texts in TecBase words: 15 views, 2 templates, 7 window actions (their help texts), 2 group comments, the digest name, and the barcode install action taken off the Action menu | (confirmed: addons/tecbase/views/odoo_texts.xml:1-264) |
| `views/contact_views.xml` | 2 views, 1 window action and 3 action views of the Contacts page | (confirmed: addons/tecbase/views/contact_views.xml:1-97) |
| The other view files | Settings (2 views), Invoicing (3), Expenses (4), Inventory (1), Point of Sale (1 view, 4 templates) | (confirmed: addons/tecbase/__manifest__.py:39-48) |

### `tecbase_theme`: `data/`

| Record | What it sets | Evidence |
|---|---|---|
| `base.partner_root` (`res.partner`) | The name "TecBase Bot" and the TecBase logo, at install | (confirmed: addons/tecbase_theme/data/res_partner_data.xml:3-7) |
| The TecBase Bot's e-mail address (`res.partner`) | Odoo's address changes to a TecBase address, also at each update | (confirmed: addons/tecbase_theme/data/res_partner_data.xml:8-12) |
| The group "Receive notifications in Odoo" (`res.groups`) | Renamed to "Receive notifications in TecBase" | (confirmed: addons/tecbase_theme/data/res_partner_data.xml:13-16) |
| `auth_signup.set_password_email` (`mail.template`) | The staff invite without Odoo's name, at install only | (confirmed: addons/tecbase_theme/data/mail_template_data.xml:3-29) |
| `tecbase_theme.action_apps_home` (`ir.actions.client`) | The Apps home | (confirmed: addons/tecbase_theme/data/apps_home_data.xml:4-8) |
| `tecbase_theme.action_profile`, `action_overview`, `action_notifications` (`ir.actions.client`) | The account pages | (confirmed: addons/tecbase_theme/data/account_page_data.xml:4-22) |

### Install hooks

| Hook | What it changes in the database | Evidence |
|---|---|---|
| `tecbase` | Uninstalls seven modules: Odoo's online services and the module upload | (confirmed: addons/tecbase/__init__.py:5-13, 20-23, test TestTecbase.test_online_services_removed) |
| `tecbase` | Installs `tecbase_form_dialog` | (confirmed: addons/tecbase/__init__.py:24-25, test TestTecbase.test_popup_module_installed_by_hook) |
| `tecbase` | Takes Odoo's placeholder logo off the existing tills | (confirmed: addons/tecbase/__init__.py:26-27, addons/tecbase/models/pos_config.py:54-59) |
| `tecbase_theme` | Sets `email_secondary_color` to `#205ad2` where it is Odoo's purple or empty | (confirmed: addons/tecbase_theme/hooks.py:1-5) |

### Changes at run time

- A Settings switch writes `active` and `tecbase_hidden` on the app's root menu (confirmed: addons/tecbase/models/res_config_settings.py:84-90).
- At each start of the registry, each menu with `tecbase_hidden` is archived again (confirmed: addons/tecbase/models/ir_ui_menu.py:97-100).
- The Daily backup switch writes `active` on the job `auto_backup.ir_cron_backup_scheduler_0` (confirmed: addons/tecbase/models/res_config_settings.py:71-74, 91-94).
- The close of a till session writes `tecbase_cash_difference` (confirmed: addons/tecbase/models/pos_session.py:65-72).

## Data stores

### The database

- Odoo keeps all records in PostgreSQL (inferred: Odoo's own design; the dev scripts start PostgreSQL for it).
- On the Mac, the container `tecbase-dev-db` runs `postgres:17`, published on port 5433 of the network gateway (confirmed: dev/start.sh:30-32, 80-82).
- The dev databases are `tecbase` and, with demo data, `tecbase_demo` (confirmed: dev/start.sh:28).
- A database is made with the country MY, so it gets the chart of accounts for Malaysia (confirmed: dev/start.sh:107, addons/tecbase/__init__.py:17-19).
- The test databases end in `_test`; `dev/test.sh` deletes and makes them again (confirmed: dev/test.sh:16, 46-47).
- `dev/test.sh` keeps a saved database `core_<image id>_<hash>` with Odoo's own modules, and copies it for each run (confirmed: dev/test.sh:196-240).
- `dev/odoo-till-tests.sh` uses `tecbase_till_test`, and `dev/screens.sh till` uses a copy `tecbase_till` (confirmed: dev/odoo-till-tests.sh:14, dev/screens.sh:4-5).
- The database also holds the cached asset bundles, as attachments with a `/web/assets/` address (confirmed: dev/test-one.sh:17-19).

### The filestore and the backups

- Odoo's data folder `/var/lib/odoo` holds the filestore and the backups. On the Mac it is the volume `tecbase-dev-data`, so a new Odoo container keeps it (confirmed: dev/start.sh:73-77, 90).
- A backup goes to `<data folder>/backups/<database>` by default (confirmed: oca/auto_backup/models/db_backup.py:118-121, test TestDailyBackup.test_backup_record_and_job).
- The `zip` format holds the database and its filestore (confirmed: oca/auto_backup/models/db_backup.py:31-36, 109-116, test TestDailyBackup.test_backup_writes_one_zip).
- The job runs once a day; its first run is the next day (confirmed: oca/auto_backup/data/ir_cron.xml:3-15).
- Backups older than `days_to_keep` are deleted; TecBase sets 14 (confirmed: oca/auto_backup/models/db_backup.py:68-73, addons/tecbase/data/tecbase_data.xml:51).
- The shipped image does not say where its data folder is kept (not confirmed: the Dockerfile declares no volume; the base image's settings are outside the repo).

### The image and its settings

- The image sets `addons_path` in `/etc/odoo/odoo.conf` (confirmed: Dockerfile:13).
- The image keeps the product version in the environment variable `TECBASE_VERSION` (confirmed: Dockerfile:4-6, addons/tecbase_theme/models/ir_http.py:14-17).

### The browser

- The Appearance choice is in the browser's local storage, key `tecbase.appearance`; no entry means System (confirmed: addons/tecbase_theme/static/src/appearance.js:7-8).
- The cookies `color_scheme` and `pos_color_scheme` tell the server and the till to load Light or Dark (confirmed: addons/tecbase_theme/static/src/appearance.js:10-20, addons/tecbase_theme/models/ir_http.py:10-12).

### Dev files

| Path | What is in it | Evidence |
|---|---|---|
| `.kiss/proofs.log` of the main checkout | The PASS lines of the test runs | (confirmed: dev/test.sh:173-175, dev/github-test.sh:78-82) |
| `.kiss/github/<short sha>/` | The logs of a failed GitHub run | (confirmed: dev/github-test.sh:62-69) |
| `.kiss/test.log` | The log of a run on the GitHub runner | (confirmed: dev/ci/logged:5-6) |
| `.screens/<app>/index.html` | The side-by-side page of an app | (confirmed: dev/screens.sh:7) |
| `odoo-src/` | A read-only copy of Odoo's code from the image | (confirmed: dev/odoo-src.sh:2) |
