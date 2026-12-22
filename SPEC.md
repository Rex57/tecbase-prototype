# Rules that must always hold

> Status: draft · Owner: Rex57 · Reviewed: 2026-12-23

Commit: e01972646adeacf01809946bb6b03097b97fda56

## About this page

This page is a proposal. The owner confirms each entry.

Each rule says what must stay true. Each rule names the test that checks it, where one exists. The keep rules KEEP-1 to KEEP-7 come from the design document, which is a lead. A rule counts as confirmed only where code or a test shows it. A rule with no test says so.

## The keep rules

- **KEEP-1** Odoo's own code never changes. Odoo changes only through modules: QWeb inherit, SCSS bundles, OWL patch and Python inheritance (inferred: docs/design/2026-12-08-tecbase-base-design.md:85).
  - The image adds only the two module folders and, outside Odoo, the `tecbase` command (confirmed: Dockerfile:31-38). Odoo's source copy is git-ignored (confirmed: .gitignore:13-14).
  - No test checks this rule. The design says "review" (not confirmed: no test for KEEP-1 was found).
- **KEEP-2** Odoo and OCA files keep their licence files and headers (inferred: docs/design/2026-12-08-tecbase-base-design.md:86).
  - The OCA copy keeps its AGPL-3 header and licence field (confirmed: oca/auto_backup/__manifest__.py:4, 16).
  - No test checks this rule (not confirmed: no test for KEEP-2 was found).
- **KEEP-3** Odoo's business rules stay Odoo's. The modules change the look, the menus shown and where forms open, and they add the Kitchen Display. They do not change how orders, stock, taxes, invoices or payments work (inferred: docs/design/2026-12-08-tecbase-base-design.md:87).
  - The sales flow tour runs lead, quotation, order, delivery, invoice and payment with the pop-up module installed (confirmed: test TestSalesFlow.test_sales_flow).
  - The purchase and expense flow tours run (confirmed: test TestPurchaseExpenseFlow.test_purchase_flow). (confirmed: test TestPurchaseExpenseFlow.test_expense_flow).
  - The till flow runs from the opening to the Session Report (confirmed: test TestTillFlow.test_till_flow).
  - An order or a payment never waits for the kitchen: see KITCHEN-1 in [the Kitchen Display](#the-kitchen-display).
- **KEEP-4** Customer documents carry the Business's own name, logo and colours. They carry no TecBase name and no Odoo mark (inferred: docs/design/2026-12-08-tecbase-base-design.md:88).
  - A quotation PDF in eight layouts shows the Business name (confirmed: test TestQuotationDocuments.test_pdf_placeholder_logo). It also shows a real logo (confirmed: test TestQuotationDocuments.test_pdf_real_logo).
  - A quotation email shows the Business name and logo (confirmed: test TestQuotationEmail.test_business_brand_only).
  - A POS receipt has the Business brand (confirmed: test TestPosReceipt.test_receipt_business_brand).
- **KEEP-5** OCA modules stay unchanged (inferred: docs/design/2026-12-08-tecbase-base-design.md:89).
  - The page oca/README.md names the commit and the manual diff check (confirmed: oca/README.md:7-11).
  - No test runs that diff (not confirmed: no test for KEEP-5 was found).
- **KEEP-6** Only the Host installs, upgrades or uninstalls modules on a Business VM (inferred: docs/design/2026-12-08-tecbase-base-design.md:90).
  - Each button and the module write refuse every user except the superuser, with the text "Ask TecBase to switch this on" (confirmed: addons/tecbase/models/ir_module.py:12-16).
  - Admins and plain users are refused, also through sudo (confirmed: test TestInstallBlock.test_business_users_refused). A Settings switch that needs a new module is refused (confirmed: test TestInstallBlock.test_settings_switch_refused). The superuser is allowed (confirmed: test TestInstallBlock.test_superuser_allowed).
  - On a server the Host runs `tecbase install <module>`, and the command needs root (confirmed: deploy/tecbase.sh:913-924, 472-477). The deploy job installs a module with it (confirmed: .github/workflows/test.yml:531-548).
- **KEEP-7** The system user stays as it is: user 1, its login "__system__" and its partner. No module changes its login or moves a scheduled action to another user (inferred: docs/design/2026-12-08-tecbase-base-design.md:91).
  - (confirmed: test TestTecbase.test_system_user_kept). (confirmed: test TestBot.test_bot_user_kept).

## Module installs are for the Host only

- **HOST-1** The Apps menu is hidden from every user (inferred: docs/design/2026-12-08-tecbase-base-design.md:216).
  - (confirmed: addons/tecbase/data/tecbase_data.xml:7-10). (confirmed: test TestInstallBlock.test_apps_menu_hidden).
- **HOST-2** Settings boxes for the removed online modules stay hidden (inferred: docs/design/2026-12-08-tecbase-base-design.md:216).
  - (confirmed: test TestInstallBlock.test_removed_module_switches_hidden).
- **HOST-3** The six online-service modules and the module import stay uninstalled (inferred: docs/design/2026-12-08-tecbase-base-design.md:227).
  - (confirmed: addons/tecbase/__init__.py:4-13). (confirmed: test TestTecbase.test_online_services_removed).
- **HOST-4** Known limit: a Business admin in developer mode can run Python as the superuser and so change a module (inferred: docs/design/2026-12-08-tecbase-base-design.md:217).
  - No test or code closes this limit (not confirmed: the check named in the design is not in the code).

## No Odoo brand shows

- **BRAND-1** The browser tab shows "TecBase" and has TecBase's icon (inferred: docs/design/2026-12-08-tecbase-base-design.md:111).
  - (confirmed: addons/tecbase_theme/static/src/debrand.js:28). (confirmed: test TestBrandPages.test_tab_title_and_icon).
- **BRAND-2** The login and reset password pages carry no Odoo mark (inferred: docs/design/2026-12-08-tecbase-base-design.md:110).
  - (confirmed: test TestLoginPage.test_no_odoo_brand).
- **BRAND-3** The portal carries no Odoo mark and no "Powered by" (inferred: docs/design/2026-12-08-tecbase-base-design.md:111).
  - (confirmed: test TestPortal.test_no_odoo_brand).
- **BRAND-4** Emails carry no "Powered by Odoo" (inferred: docs/design/2026-12-08-tecbase-base-design.md:111).
  - (confirmed: addons/tecbase_theme/views/mail_templates.xml:9). (confirmed: test TestEmails.test_no_powered_by).
- **BRAND-5** Error dialog titles do not say Odoo (inferred: docs/design/2026-12-08-tecbase-base-design.md:111).
  - (confirmed: addons/tecbase_theme/static/src/debrand.js:31-34). (confirmed: the unit tests at addons/tecbase_theme/static/tests/debrand.test.js:45-61).
- **BRAND-6** The installed app and the till's install page carry no Odoo name, and the app has TecBase's icon and colours (inferred: docs/design/2026-12-08-tecbase-base-design.md:111).
  - (confirmed: test TestBrandPages.test_installed_app_look). (confirmed: test TestBrandPages.test_install_page).
- **BRAND-7** The brand promotion node is off (inferred: docs/design/2026-12-08-tecbase-base-design.md:111).
  - (confirmed: addons/tecbase_theme/views/webclient_templates.xml:122-127). (confirmed: test TestBrandPages.test_brand_promotion_hidden).
- **BRAND-8** Settings never sells an Enterprise feature, and no text promises an AI that does not exist (inferred: docs/design/2026-12-08-tecbase-base-design.md:165, 168).
  - (confirmed: test TestNoUpgrade.test_settings). (confirmed: test TestNoUpgrade.test_icons_and_texts).
- **BRAND-9** A web address starts with /app. An old /odoo link redirects and stays on the same host (inferred: docs/design/2026-12-08-tecbase-base-design.md:105).
  - (confirmed: addons/tecbase_theme/controllers/main.py:9-18). (confirmed: test TestAppAddress.test_redirect_stays_on_this_host).

## A figure respects the user's rights

- **RIGHTS-1** "Sales this year" and "Repeat rate" show only to a user who may read sales orders (inferred: docs/design/2026-12-08-tecbase-base-run-plan.md:93).
  - (confirmed: addons/tecbase/models/figures.py:299). (confirmed: test TestCustomerFigures.test_rights).
- **RIGHTS-2** "Owed" shows only to a user who may read the credit field. A read or an export of the field is refused for others (inferred: docs/design/2026-12-08-tecbase-base-run-plan.md:94).
  - (confirmed: addons/tecbase/models/figures.py:310). (confirmed: test TestCustomerAndTeamFigures.test_rights).
- **RIGHTS-3** The Invoicing Dashboard shows only to users in the Invoicing groups (inferred: docs/design/2026-12-08-tecbase-base-run-plan.md:93).
  - (confirmed: addons/tecbase/models/figures.py:346-348). (confirmed: test TestAccountingFigures.test_rights).
- **RIGHTS-4** The stock value shows only to stock managers (inferred: docs/design/2026-12-08-tecbase-base-run-plan.md:72).
  - (confirmed: test TestStockFigures.test_rights).
- **RIGHTS-5** An Apps home count uses the user's own record rules, and an app the user cannot see is not counted (inferred: docs/design/2026-12-08-tecbase-base-design.md:112).
  - (confirmed: test TestAppsHomeCounts.test_own_documents_only). (confirmed: test TestAppsHomeCounts.test_only_visible_apps_counted).
- **RIGHTS-6** CRM figures count the user's own documents only, when the record rules say so (inferred: docs/design/2026-12-08-tecbase-base-run-plan.md:72).
  - (confirmed: test TestCrmFigures.test_own_documents_only).
- **RIGHTS-7** The dashboards check the user's rights (inferred: docs/design/2026-12-08-tecbase-base-run-plan.md:93).
  - (confirmed: test TestSalesDashboard.test_rights). (confirmed: test TestCrmDashboard.test_rights). (confirmed: test TestSupplyDashboard.test_rights). (confirmed: test TestPosDashboard.test_rights). (confirmed: test TestFinanceDashboard.test_rights). (confirmed: test TestExpenseDashboard.test_rights).
- **RIGHTS-8** Only users with Settings rights see or change the app switches (inferred: docs/design/2026-12-08-tecbase-base-design.md:102).
  - (confirmed: test TestAppSwitches.test_refused_without_settings_rights).

## Other rules that must hold

- **APPS-1** An app switch hides the app and deletes no data. A module update keeps a hidden app hidden (inferred: docs/design/2026-12-08-tecbase-base-design.md:102).
  - (confirmed: addons/tecbase/models/ir_ui_menu.py:89-100). (confirmed: test TestAppSwitchKeepsData.test_order_still_opens).
- **APPS-2** A menu with an Apps home group shows in that group, and one with no group shows in Other (inferred: docs/design/2026-12-08-tecbase-base-design.md:112).
  - (confirmed: test TestAppsHome.test_group_and_other in addons/tecbase_theme/tests/test_apps_home.py).
- **POPUP-1** Uninstalling the pop-up module brings back Odoo's full-page forms and leaves `tecbase` installed (inferred: docs/design/2026-12-08-tecbase-base-design.md:114).
  - (confirmed: addons/tecbase/__init__.py:24-25). (confirmed: test TestRollback.test_full_page_form). (confirmed: test TestTecbase.test_popup_module_installed_by_hook).
- **DARK-1** The dark bundle loads when the cookie `color_scheme` is "dark" (inferred: docs/design/2026-12-08-tecbase-base-design.md:107).
  - (confirmed: addons/tecbase_theme/models/ir_http.py:10-12). (confirmed: test TestColorScheme.test_cookie_loads_dark_bundle).
- **CLICK-1** Odoo's click test passes with the TecBase modules, as admin and as demo user, in Light and Dark (inferred: docs/design/2026-12-08-tecbase-base-run-plan.md:99).
  - (confirmed: test TestClickAdmin.test_click). (confirmed: test TestClickAdminDark.test_click). (confirmed: test TestClickDemo.test_click). (confirmed: test TestClickDemoDark.test_click).
- **PRIVACY-1** Odoo's update ping to odoo.com stays off (inferred: docs/design/2026-12-08-tecbase-base-design.md:227).
  - (confirmed: addons/tecbase/data/tecbase_data.xml:3-6). (confirmed: test TestTecbase.test_update_ping_off).
- **BACKUP-1** One daily backup record keeps 14 days, and the admin can switch it on and off in Settings (inferred: docs/design/2026-12-08-tecbase-base-design.md:100).
  - (confirmed: addons/tecbase/data/tecbase_data.xml:47-52). (confirmed: test TestDailyBackup.test_settings_switch).
- **SIGNUP-1** Customer accounts are on invitation after install (inferred: docs/decisions.md, entry 16).
  - (confirmed: test TestSignup.test_on_invitation_after_install).
- **MYINVOIS-1** An invoice reaches the MyInvois pre-production system through Odoo's proxy (inferred: docs/design/2026-12-08-tecbase-base-design.md:246).
  - No test for this exists in the repo. It moves to the v1.0.2 cycle (not confirmed: no MyInvois tour is in the code).
- **DEPLOY-1** One command sets up a Business VM, and one command updates it (inferred: docs/design/2026-12-08-tecbase-base-design.md:118-125).
  - `tecbase setup` and `tecbase update` do it (confirmed: deploy/tecbase.sh:286-444, 851-879).
  - The deploy job runs both on Ubuntu 24.04 and 26.04 in each test run (confirmed: .github/workflows/test.yml:53-55, 93-108, 434-493).

## The Kitchen Display

- **KITCHEN-1** The kitchen never blocks an order or a payment. A dish that the cashier did not send before the payment still gets to the kitchen (inferred: v1.0.1, KEEP-3).
  - The till takes the payment of a table while its food still cooks (confirmed: test TestKitchen1440.test_flow_light). (confirmed: test TestKitchenOrder.test_payment_with_no_order).
- **KITCHEN-2** A printer that fails or does not answer holds no dish back (inferred: v1.0.1, D10).
  - (confirmed: test TestKitchenOrder.test_printer_that_does_not_answer). (confirmed: test TestKitchenOrder.test_window_of_a_failed_print).
- **KITCHEN-3** Each dish is on the board one time, also after a split bill, after a merge of two tables, and when the till sends an order again (inferred: v1.0.1, T-3).
  - (confirmed: test TestKitchenChanges.test_split_bill). (confirmed: test TestKitchenChanges.test_merged_orders_with_two_presses). (confirmed: test TestKitchenOrder.test_sync_that_gets_no_answer).
- **KITCHEN-4** The Kitchen right adds one app, the Kitchen Display. Its user cannot read an order, a payment or a station. The board holds no price, phone number, email or address (inferred: v1.0.1, D4).
  - (confirmed: addons/tecbase_kitchen/security/ir.access.csv:2-4). (confirmed: test TestKitchenApp.test_who_sees_the_app). (confirmed: test TestKitchenActions.test_a_chef_opens_nothing_more). (confirmed: test TestKitchenActions.test_the_board_holds_no_private_data).
  - Known limit: Odoo lets each internal user read the products with their sales price through a direct call (inferred: v1.0.1, a try on a copy of the demo database).
- **KITCHEN-5** The app shows only while an active till is a bar or restaurant and the Point of Sale app is on (inferred: v1.0.1, D5).
  - (confirmed: addons/tecbase_kitchen/models/ir_ui_menu.py:19-28). (confirmed: test TestKitchenApp.test_till_set_to_restaurant_and_back). (confirmed: test TestAppSwitches.test_pos_off_takes_the_kitchen_display_along).

## Open questions

- The owner decides which rules are real guarantees and which are goals. KEEP-1, KEEP-2, KEEP-5, HOST-4 and MYINVOIS-1 have no automatic test.
