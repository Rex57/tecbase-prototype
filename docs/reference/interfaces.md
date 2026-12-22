# Interfaces

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

Commit: e01972646adeacf01809946bb6b03097b97fda56

This page lists what a person or another module uses: the HTTP routes, the `/app` web address, the server methods, the live messages, the till's data, the settings, the user menu and the dev commands.
The `tecbase` command of a server is in the [README](../../README.md#the-tecbase-command), and the release script is in [Release a version](../operations/release-a-version.md).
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
| `kitchen` | `tecbase_kitchen.action_board`, tag `tecbase_kitchen.board` | The Kitchen Display (confirmed: addons/tecbase_kitchen/views/kitchen_menus.xml:3-7, test TestKitchen1440.test_work_light) |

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

### The Kitchen Display

These methods are on the model `tecbase.kitchen.ticket`. Each one needs the right to read the tickets: the group "Kitchen" (confirmed: test TestKitchenActions.test_a_user_with_no_kitchen_right).

| Method | What it does | Callers |
|---|---|---|
| `get_board()` | Gives `stations` (`id`, `name`, `late_minutes`) and `tickets` (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:141-158) | The board (confirmed: addons/tecbase_kitchen/static/src/board/board.js:37, 57-62) |
| `set_state(state)` | The buttons All done (`ready`), Served (`served`) and Recall (`prepare`). It gives the new board (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:160-174) | The board (confirmed: addons/tecbase_kitchen/static/src/board/board.js:10-14, 136-138) |
| `set_dish(dish_id, done)` | A tap on a dish of a ticket in To prepare. When the last dish is done, the ticket is Ready to serve. It gives the new board (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:176-187, 116-119) | The board (confirmed: addons/tecbase_kitchen/static/src/board/board.js:132-134) |
| `get_tables()` | Gives `{table id: {"state", "minutes"}}` for each table whose open order has a ticket in To prepare or Ready to serve. The state is `ready`, `late` or `cooking`; only `late` has `minutes` (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:125-139) | The floor plan of the till (confirmed: addons/tecbase_kitchen/static/src/pos/floor_plan.js:20-30) |

- A ticket of the board has `id`, `state`, `station`, `name`, `floor`, `guests`, `course`, `waits`, `age` (seconds), `notes`, `changed` and `dishes` (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:208-229).
- A dish has `id`, `done`, `cancelled`, `changed`, `name`, `combo`, `quantity`, `options` and `notes` (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:247-263).
- The board holds no price, phone number, email or address (confirmed: test TestKitchenActions.test_the_board_holds_no_private_data).
- A method finds the tickets with the user's own right, in the user's companies. Then it reads and writes with full rights, because a chef may not read an order (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:130-131, 145-157, 199-206).
- An action names the state that it wants. So two screens that press the same button give one result, and a screen that is behind changes nothing (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:7-8, 160-169, test TestKitchenSameTime.test_all_done_two_times).
- A name that is not a state gives an error (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:162-163, test TestKitchenActions.test_no_such_state).
- A ticket whose course waits takes no action (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:166, 180, 189-191, test TestKitchenCourses.test_an_action_on_a_course_that_waits).
- The tickets come from Odoo's own preparation records. The module reads the new ones in `pos.order._process_order` (the sync of a till) and in `pos.prep.order.update_last_order_change` (a self-order, or a paid order) (confirmed: addons/tecbase_kitchen/models/pos_order.py:31-53, 87-95).
- The models, their fields and the rights are in [the data reference](data.md#access-rights).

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

## Live messages

TecBase sends one live message of its own, on Odoo's bus (inferred: `_bus_send` is in `addons/` one time).

| Message | To | When | Who reads it |
|---|---|---|---|
| `tecbase_kitchen/changed` | Each user with the group "Kitchen" (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:99-102) | A press of Order or another change of the order, a tap on a dish, a button of a ticket, a payment, a cancel, the close of the register (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:97, 173, 186, addons/tecbase_kitchen/models/pos_order.py:25-29, test TestKitchenBoardTime.test_the_live_message) | The board and the floor plan of a till with Stations: each one asks the server again (confirmed: addons/tecbase_kitchen/static/src/board/board.js:40, addons/tecbase_kitchen/static/src/pos/floor_plan.js:14, 33) |

- The message is empty (`{}`). It holds no data of the order (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:100-102, test TestKitchenBoardTime.test_the_live_message).
- The board and the floor plan also ask every 30 seconds, so a lost message does no harm (confirmed: addons/tecbase_kitchen/static/src/board/board.js:16, 42-45, addons/tecbase_kitchen/static/src/pos/floor_plan.js:8, 34, tests TestKitchenLive.test_no_live_message, TestKitchenOrder.test_floor_plan_with_no_live_message).
- When a read fails, or has no answer after 20 seconds, the board shows "No connection. The tickets can be old." (confirmed: addons/tecbase_kitchen/static/src/board/board.js:17, 69-95, addons/tecbase_kitchen/static/src/board/board.xml:18, test TestKitchenLive.test_no_connection).

## The till's data

The module `tecbase_kitchen` adds these values to the data that Odoo's till reads and sends.

| Record | Name | What it holds |
|---|---|---|
| `pos.config` | `_tecbase_kitchen_categories` | The ids of the categories that a Station of this till makes; empty at a till that is not a restaurant. It is a key of the till's data, not a field (confirmed: addons/tecbase_kitchen/models/pos_config.py:19-26, test TestKitchenTickets.test_categories_of_the_till) |
| `pos.prep.line` | `tecbase_split_from` | The `uuid` of the line that this line is a part of. The till writes it at a split bill (confirmed: addons/tecbase_kitchen/static/src/pos/split_bill.js:4-13, test TestKitchenOrder.test_split_bill); the server writes it when dishes become a combo (confirmed: addons/tecbase_kitchen/models/pos_order.py:74-80, test TestKitchenChanges.test_dishes_become_a_combo) |

- The till adds the categories to Odoo's `preparationCategories`. So the Order button shows with or without a printer (confirmed: addons/tecbase_kitchen/static/src/pos/pos_config.js:4-9, test TestKitchen1440.test_order_of_the_till).
- When the list is empty, the till prints and syncs as Odoo does, and the floor plan asks for no kitchen state (confirmed: addons/tecbase_kitchen/static/src/pos/pos_store.js:91-93, 130-136, addons/tecbase_kitchen/static/src/pos/floor_plan.js:14-16).
- When the list has categories, the till prints and syncs an order at the same time. So a printer that does not answer does not hold back the kitchen ticket (confirmed: addons/tecbase_kitchen/static/src/pos/pos_store.js:51-76, 104-118, 133-140, test TestKitchenOrder.test_printer_that_does_not_answer).
- An open till keeps its list until it loads its data again (inferred: addons/tecbase_kitchen/models/pos_config.py:19-26 runs when the till loads). The server uses the new Stations from the next Order on (confirmed: tests TestKitchenStations.test_a_change_counts_for_the_next_order, test_a_till_that_is_open_during_the_change).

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

### Settings of the Kitchen Display

- The Kitchen Display has no switch of its own. Its app shows when at least one active till has Odoo's setting "Is a Bar/Restaurant" (`module_pos_restaurant`) on, and the switch "Point of Sale app" is on (confirmed: addons/tecbase_kitchen/models/ir_ui_menu.py:19-28, tests TestKitchenApp.test_till_set_to_restaurant_and_back, TestAppSwitches.test_pos_off_takes_the_kitchen_display_along).
- Only a Point of Sale manager sees and changes the Stations, in Kitchen Display, Configuration, Stations (confirmed: addons/tecbase_kitchen/views/kitchen_menus.xml:16-17, addons/tecbase_kitchen/security/ir.access.csv:4, test TestKitchenStations.test_the_rights).

| Setting of a Station | Field | What it does |
|---|---|---|
| Name | `name` | The name on the board and in the Tickets list (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:36, 156, 218) |
| Order | `sequence` | When two Stations have the category of a dish, the first one in the list makes it (confirmed: addons/tecbase_kitchen/views/kitchen_views.xml:8, 28, addons/tecbase_kitchen/models/kitchen_station.py:8, 36-43) |
| Tills | `config_ids` | The tills that send dishes to the Station; none chosen means every restaurant till (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:13, 26-34) |
| Categories | `category_ids` | The Station makes the dishes of these categories and of their subcategories (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:36-42) |
| Takes all other categories | `takes_other` | The Station also makes the dishes whose category no other Station of the till has (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:36-43) |
| Late after (minutes) | `late_minutes` | A ticket in To prepare that waits so long is late: red on the board, with its minutes on the floor plan (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:16, addons/tecbase_kitchen/static/src/board/board.js:160-162, addons/tecbase_kitchen/models/kitchen_ticket.py:137-138) |

- A product with no category goes to no Station (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:37-43, addons/tecbase_kitchen/views/kitchen_views.xml:34, test TestKitchenTickets.test_the_station_of_a_dish).
- A Station with tickets cannot be deleted. The manager archives it, and it takes no new ticket (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:20-24, test TestKitchenStations.test_delete_and_archive).
- The Sound switch of the board is a choice of each browser. See [the data reference](data.md#the-browser).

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

Each script prints its usage and exits 2 on a wrong call (confirmed: dev/start.sh:19, dev/test.sh:28, dev/test-one.sh:6, dev/github-test.sh:20).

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

The usage line; the commit is HEAD when none is given (confirmed: dev/github-test.sh:3, 16-23).

| Option | What it does |
|---|---|
| (none) | Pushes the commit to `ci/<short sha>` and waits for one PASS line (confirmed: dev/github-test.sh:4-5, 28-29) |
| `--full` | Pushes to `ci-full/<short sha>`: `--all`, `--image` and Odoo's till tests; waits for two PASS lines (confirmed: dev/github-test.sh:4-5, 19, 28-29) |
| `GT_POLL` (environment) | Seconds between two asks, default 20 (confirmed: dev/github-test.sh:12, 32) |
| `GT_WAIT` (environment) | Gives up after this many seconds, default 7200 (confirmed: dev/github-test.sh:12, 55, 74) |

- It refuses a commit whose tree has no `.github/workflows/test.yml` (confirmed: dev/github-test.sh:26-27).
- The push, the delete of the branch and a rerun use a fixed gh account; every other call uses the active gh account (confirmed: dev/github-test.sh:11, 35-36, 70).
- When the only failure is a GitHub server that holds port 80 or 443 itself, the script runs the failed jobs again, up to 3 times. It prints a `RERUN` line each time (confirmed: dev/github-test.sh:9-10, 33, 57-73).
- It deletes the remote branch at the end (confirmed: dev/github-test.sh:38).
- It checks that each PASS line names the full sha, and adds it to `.kiss/proofs.log` of the main checkout (confirmed: dev/github-test.sh:90-99).
- Exit 1: the run failed. It prints the failed tests and keeps the logs in `.kiss/github/<short sha>/`, with `--full` in `.kiss/github/<short sha>-full/` (confirmed: dev/github-test.sh:7-8, 78-88).

### Other dev commands

| Command | Usage |
|---|---|
| `dev/odoo-till-tests.sh` | No option, `--read <log>`, `--part <part> [--read <log>]` or `--join <summary>...` (confirmed: dev/odoo-till-tests.sh:3-10) |
| `dev/screens.sh <app>` | One app of `dev/screens/`, or `till` (confirmed: dev/screens.sh:3-7, 10) |
| `dev/probe.sh` | Exit 0 when the Odoo container answers, 1 when it does not (confirmed: dev/probe.sh:3) |
| `dev/proof-check.sh` | Lists commits with no PASS line (confirmed: dev/proof-check.sh:2-6) |
| `dev/odoo-src.sh` | No option; needs the image `tecbase:dev` (confirmed: dev/odoo-src.sh:3) |
