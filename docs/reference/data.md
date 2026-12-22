# Data

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

Commit: e01972646adeacf01809946bb6b03097b97fda56

This page lists every model, field and record that the TecBase modules add or change, and where the data is kept.
The server methods are in [the interfaces reference](interfaces.md). How the parts fit is in [ARCHITECTURE.md](../../ARCHITECTURE.md).

## Models

- The module `tecbase_kitchen` adds three database models. No other TecBase module adds one: each other class of `addons/*/models/` extends an Odoo model with `_inherit` (inferred: only the three classes of the table have a `_name`).

| Model | What one record is | Evidence |
|---|---|---|
| `tecbase.kitchen.station` | A Station: a place that makes dishes, for example Kitchen or Bar | (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:5-8) |
| `tecbase.kitchen.ticket` | A Kitchen ticket: the dishes of one course that one press of Order sends to one Station | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:13-18) |
| `tecbase.kitchen.dish` | A dish on a Kitchen ticket: it points at one of Odoo's preparation lines (`pos.prep.line`) and does not copy it | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:14, 232-239) |

- Only `tecbase_kitchen` has an access rights file (inferred: `security/` exists only in `tecbase_kitchen`). See [Access rights](#access-rights).
- One more model in the repo is new: `db.backup` of OCA `auto_backup` (confirmed: oca/auto_backup/models/db_backup.py:45-48).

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

### `tecbase_kitchen`

| Model | Field | Type | Kind | Evidence |
|---|---|---|---|---|
| `tecbase.kitchen.station` | `name` | Char | Stored, required, translated | (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:10) |
| `tecbase.kitchen.station` | `sequence` | Integer | Stored, default 10; the Stations are in this order | (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:8, 11) |
| `tecbase.kitchen.station` | `active` | Boolean | Stored, default on; an archived Station takes no new ticket | (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:12, 24, 30) |
| `tecbase.kitchen.station` | `config_ids` ("Tills") | Many2many to `pos.config` | Stored; empty means each restaurant till | (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:13, 26-34) |
| `tecbase.kitchen.station` | `category_ids` ("Categories") | Many2many to `pos.category` | Stored; a category counts with its subcategories | (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:14, 36-42) |
| `tecbase.kitchen.station` | `takes_other` ("Takes all other categories") | Boolean | Stored | (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:15, 43) |
| `tecbase.kitchen.station` | `late_minutes` ("Late after (minutes)") | Integer | Stored, required, default 15; the database refuses less than 1 | (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:16-18, test TestKitchenStations.test_late_time) |
| `tecbase.kitchen.ticket` | `order_id` | Many2one to `pos.order` | Stored, required; when the order is deleted, the ticket goes too | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:20) |
| `tecbase.kitchen.ticket` | `company_id` | Many2one to `res.company` | Stored; the company of the order | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:21) |
| `tecbase.kitchen.ticket` | `station_id` | Many2one to `tecbase.kitchen.station` | Stored, required; a Station with tickets cannot be deleted | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:22, addons/tecbase_kitchen/models/kitchen_station.py:20-24) |
| `tecbase.kitchen.ticket` | `state`: `prepare`, `ready`, `served` | Selection | Stored, default `prepare` | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:23) |
| `tecbase.kitchen.ticket` | `sent_at`, `ready_at`, `served_at` | Datetime | Stored; `sent_at` is the time of Order, or the time when the course starts | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:24-26, 113-114) |
| `tecbase.kitchen.ticket` | `dish_ids` | One2many to `tecbase.kitchen.dish` | The dishes; no column | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:27) |
| `tecbase.kitchen.ticket` | `course_id` | Many2one to `restaurant.order.course` | Stored; empty for an order with no courses | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:28, 86) |
| `tecbase.kitchen.ticket` | `waits` | Boolean | Stored; on until the waiter fires the course or the order is paid | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:29, 104-114) |
| `tecbase.kitchen.ticket` | `cancelled` | Boolean | Stored and computed; on when no dish is left to make | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:30, 49-52) |
| `tecbase.kitchen.ticket` | `seen_note` | Text | Stored; the notes of the order that the chef knows | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:31, 193-195) |
| `tecbase.kitchen.ticket` | `order_name` ("Order"), `table_name` ("Table"), `station_name` ("Station") | Char | Computed from the order, the table and the Station; columns of the Tickets list | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:33-36) |
| `tecbase.kitchen.ticket` | `dish_count` ("Dishes"), `minutes_to_ready` ("Minutes to ready") | Integer | Computed | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:37-38, 54-62) |
| `tecbase.kitchen.dish` | `ticket_id`, `prep_line_id` | Many2one to `tecbase.kitchen.ticket` and to `pos.prep.line` | Stored, required; when one of the two is deleted, the dish goes too | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:238-239) |
| `tecbase.kitchen.dish` | `done` | Boolean | Stored | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:240) |
| `tecbase.kitchen.dish` | `seen_note` | Text | Stored; the notes of the dish that the chef knows | (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:193-197, 241) |
| `pos.prep.line` | `tecbase_split_from` | Char | Stored, not copied; the `uuid` of the line that this line is a part of, after a split bill or a new combo | (confirmed: addons/tecbase_kitchen/models/pos_order.py:98-101) |

- The till also gets a list of categories that is not a field. See [The till's data](interfaces.md#the-tills-data).

## Access rights

Only `tecbase_kitchen` makes access records (`ir.access`). The other modules use Odoo's, and `tecbase` changes two of them: see [the records of `tecbase`](#tecbase-datatecbase_dataxml).

| Model | Who | Operations | Evidence |
|---|---|---|---|
| `tecbase.kitchen.ticket` | The group "Kitchen" (`tecbase_kitchen.group_kitchen`) | Read | (confirmed: addons/tecbase_kitchen/security/ir.access.csv:2) |
| `tecbase.kitchen.ticket` | Every user: a record rule with no group | All, but only for the tickets of the user's companies | (confirmed: addons/tecbase_kitchen/security/ir.access.csv:3, test TestKitchenTickets.test_other_company) |
| `tecbase.kitchen.station` | A Point of Sale manager (`point_of_sale.group_pos_manager`) | Create, read, change, delete | (confirmed: addons/tecbase_kitchen/security/ir.access.csv:4) |
| `tecbase.kitchen.dish` | Nobody | None: only the server methods read and change a dish | (inferred: addons/tecbase_kitchen/security/ir.access.csv has no row for this model) |

- Each user of the Point of Sale also has the group "Kitchen" (confirmed: addons/tecbase_kitchen/security/kitchen_security.xml:14-16).
- The group "Kitchen" alone opens only the Kitchen Display. It does not give Odoo's group `base.group_user_regular`, which opens Contacts and more apps (confirmed: addons/tecbase_kitchen/models/res_groups.py:7-9, test TestKitchenApp.test_who_sees_the_app).
- A user with only this group cannot read an order, a payment or a Station, and cannot create, change or delete a ticket record (confirmed: test TestKitchenActions.test_a_chef_opens_nothing_more).
- The buttons of the board work through [server methods](interfaces.md#the-kitchen-display). They check the right to read the ticket, then write with full rights (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:199-206).
- A Station has no company. The board shows the Stations of the tills of the user's companies, and the Stations with no till (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:155-156, test TestKitchenTickets.test_stations_of_another_company).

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
| The other view files | Settings (2 views), Invoicing (3), Expenses (4), Inventory (1), Point of Sale (1 view, 4 templates) | (confirmed: addons/tecbase/__manifest__.py:40-49) |

### `tecbase_theme`: `data/`

| Record | What it sets | Evidence |
|---|---|---|
| `base.partner_root` (`res.partner`) | The name "TecBase Bot" and the TecBase logo, at install | (confirmed: addons/tecbase_theme/data/res_partner_data.xml:3-7) |
| The TecBase Bot's e-mail address (`res.partner`) | Odoo's address changes to a TecBase address, also at each update | (confirmed: addons/tecbase_theme/data/res_partner_data.xml:8-12) |
| The group "Receive notifications in Odoo" (`res.groups`) | Renamed to "Receive notifications in TecBase" | (confirmed: addons/tecbase_theme/data/res_partner_data.xml:13-16) |
| `auth_signup.set_password_email` (`mail.template`) | The staff invite without Odoo's name, at install only | (confirmed: addons/tecbase_theme/data/mail_template_data.xml:3-29) |
| `tecbase_theme.action_apps_home` (`ir.actions.client`) | The Apps home | (confirmed: addons/tecbase_theme/data/apps_home_data.xml:4-8) |
| `tecbase_theme.action_profile`, `action_overview`, `action_notifications` (`ir.actions.client`) | The account pages | (confirmed: addons/tecbase_theme/data/account_page_data.xml:4-22) |

### `tecbase_kitchen`: `security/`, `data/` and `views/`

| Record | What it sets | Updates | Evidence |
|---|---|---|---|
| `tecbase_kitchen.privilege_kitchen` (`res.groups.privilege`), `tecbase_kitchen.group_kitchen` (`res.groups`) | The right "Kitchen", under "Kitchen Display"; it implies the internal user | Each update | (confirmed: addons/tecbase_kitchen/security/kitchen_security.xml:4-13) |
| `point_of_sale.group_pos_user` (`res.groups`) | Implies the group "Kitchen" | Each update | (confirmed: addons/tecbase_kitchen/security/kitchen_security.xml:14-16) |
| Three `ir.access` records | See [Access rights](#access-rights) | Each update | (confirmed: addons/tecbase_kitchen/security/ir.access.csv:2-4) |
| `tecbase_kitchen.station_kitchen` (`tecbase.kitchen.station`) | "Kitchen", order 10, takes all other categories | Install only; an update does not create a deleted one again (`forcecreate="0"`) | (confirmed: addons/tecbase_kitchen/data/kitchen_stations.xml:3-9) |
| `tecbase_kitchen.station_bar` (`tecbase.kitchen.station`) | "Bar", order 20, with no category | Install only, as above | (confirmed: addons/tecbase_kitchen/data/kitchen_stations.xml:10-13) |
| `tecbase_kitchen.action_board` (`ir.actions.client`) | The board, with the path `kitchen` | Each update | (confirmed: addons/tecbase_kitchen/views/kitchen_menus.xml:3-7) |
| `tecbase_kitchen.menu_root` (`ir.ui.menu`) | The app's root menu: the Sales group, its colour and its icon | Each update; `active` follows the tills, see [Changes at run time](#changes-at-run-time) | (confirmed: addons/tecbase_kitchen/views/kitchen_menus.xml:8-14) |
| `menu_tickets`, `menu_configuration`, `menu_stations` (`ir.ui.menu`) | Tickets for each user of the app; Configuration and Stations for a Point of Sale manager | Each update | (confirmed: addons/tecbase_kitchen/views/kitchen_menus.xml:15-17) |
| `views/kitchen_views.xml` | 5 views (list, form and search of the Stations; list and search of the tickets) and 2 window actions | Each update | (confirmed: addons/tecbase_kitchen/views/kitchen_views.xml:1-97) |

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
- A press of Order at a restaurant till creates the Kitchen tickets: one for each Station and each course (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:67-97, addons/tecbase_kitchen/models/pos_order.py:52, test TestKitchenTickets.test_one_ticket_for_each_station).
- The server creates them for a self-order, and for a paid order whose dishes the till did not send (confirmed: addons/tecbase_kitchen/models/pos_order.py:59-63, 87-95, tests TestKitchenSelfOrder.test_kiosk, TestKitchenChanges.test_payment_with_no_order).
- A ticket stays until its order is deleted (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:20) (inferred: no code of the module deletes a ticket). The board does not show a ticket after 12 hours, and it does not show a Ready or Served ticket when the register is closed (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:9, 121-123, 144-151, tests TestKitchenBoardTime.test_twelve_hours, test_the_register_closes).
- A new, changed, archived or deleted till, the Point of Sale switch and each start of the registry set `active` on the menu `tecbase_kitchen.menu_root` (confirmed: addons/tecbase_kitchen/models/pos_config.py:7-17, 28-34, addons/tecbase_kitchen/models/ir_ui_menu.py:7-28).
- The delete of a till archives each Station that has only this till (confirmed: addons/tecbase_kitchen/models/pos_config.py:28-32, test TestKitchenTickets.test_the_only_till_of_a_station_is_deleted).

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
- Odoo's base image makes volumes of `/var/lib/odoo` and `/mnt/extra-addons` (inferred: the build history of the base image that Dockerfile:2 names, and comment at Dockerfile:32-33). The Dockerfile adds none (confirmed: Dockerfile:1-38).
- On the server of a Business, the Docker volumes `db` and `odoo` hold the database and the filestore, and the host folder `/var/backups/tecbase` holds the backups (confirmed: deploy/tecbase.sh:24, 264, 273, 282). See [Environments](../operations/environments.md#the-server-of-a-business).

### The image and its settings

- The image sets `addons_path` in `/etc/odoo/odoo.conf` (confirmed: Dockerfile:13). In the shipped image, the variable `ODOO_ADDONS_PATH` ranks above it, and above the `odoo.conf` of a server (confirmed: Dockerfile:32-36, deploy/tecbase.sh:223-224).
- The image keeps the product version in the environment variable `TECBASE_VERSION` (confirmed: Dockerfile:4-6, addons/tecbase_theme/models/ir_http.py:14-17).

### The browser

- The Appearance choice is in the browser's local storage, key `tecbase.appearance`; no entry means System (confirmed: addons/tecbase_theme/static/src/appearance.js:7-8).
- The cookies `color_scheme` and `pos_color_scheme` tell the server and the till to load Light or Dark (confirmed: addons/tecbase_theme/static/src/appearance.js:10-20, addons/tecbase_theme/models/ir_http.py:10-12).
- The Sound switch of the Kitchen Display is in the browser's local storage, key `tecbase.kitchen_sound`, value `on` or `off`; no entry means On (confirmed: addons/tecbase_kitchen/static/src/board/board.js:18, 30, 122-124).

### Dev files

| Path | What is in it | Evidence |
|---|---|---|
| `.kiss/proofs.log` of the main checkout | The PASS lines of the test runs | (confirmed: dev/test.sh:173-175, dev/github-test.sh:95-99) |
| `.kiss/github/<short sha>/`, with `--full` `.kiss/github/<short sha>-full/` | The logs of a failed GitHub run | (confirmed: dev/github-test.sh:78-88) |
| `.kiss/test.log` | The log of a run on the GitHub runner | (confirmed: dev/ci/logged:5-6) |
| `.screens/<app>/index.html` | The side-by-side page of an app | (confirmed: dev/screens.sh:7) |
| `odoo-src/` | A read-only copy of Odoo's code from the image | (confirmed: dev/odoo-src.sh:2) |
