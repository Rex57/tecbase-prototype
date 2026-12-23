# Decision log

> Status: draft · Owner: Rex57 · Reviewed: 2026-12-23

Commit: e01972646adeacf01809946bb6b03097b97fda56

## About this page

This page is a proposal. The owner confirms each entry.

Each entry has a date, the decision, the reason and the evidence. The newest entry is on top. The numbers rise with time.

A date is the day of the first commit that adds the code (inferred: git log with the search option on the cited file). The decision names come from the design document and the run plan. These two documents are leads, not evidence. A decision counts as confirmed only where code or a test shows it. Where nothing shows it, the entry says not confirmed.

The short name "D-n" in a run note (for example run 4, D10, or v1.0.1, D4) is the owner's decision number in that run.

## Entries

### 56. The image holds the TecBase modules outside Odoo's volume (v1.0.1, U1)

- Date: 2026-12-23.
- Decision: the shipped image has the TecBase modules in `/mnt/tecbase`, and `ODOO_ADDONS_PATH` names that folder (confirmed: Dockerfile:32-36).
- Reason: Odoo's image makes `/mnt/extra-addons` a volume, and `docker compose up` gives the old volume to the new container (inferred: comment at Dockerfile:32-33). The command of 1.0.0 does the update to 1.0.1, and nobody can change that command on a server. So the new image itself must hold the fix.
- Evidence: after an update, the running Odoo finds a module that only the new image has (confirmed: .github/workflows/test.yml:483-485).

### 55. The backup tries Odoo's dump up to three times (v1.0.1, D11)

- Date: 2026-12-22.
- Decision: when Odoo's dump fails, the command runs it again, up to three times, and nothing of a failed try stays. `tecbase backup`, `update` and `install` use the same step (confirmed: deploy/tecbase.sh:571-580, 812).
- Reason: an upload that moves its file away can stop the dump (inferred: comment at deploy/tecbase.sh:576). It stopped a backup on a GitHub server; that cause is likely, not proven (not confirmed: the log of that server is lost).
- Evidence: the script test lets the dump fail one, two and three times (confirmed: deploy/tecbase.test.sh:1347-1359). The deploy job shows the server's log after a failed step (confirmed: .github/workflows/test.yml:549-551). The daily backup makes one try and stays as it is, because `oca/` is an unchanged copy (confirmed: oca/auto_backup/models/db_backup.py:22-39).

### 54. After a failed print the order counts as sent, and Reprint has the lost ticket (v1.0.1, D10)

- Date: 2026-12-22.
- Decision: at a till with kitchen stations, a printer that fails does not stop the kitchen ticket. After Continue, the order counts as sent, and Reprint prints the lost paper (confirmed: addons/tecbase_kitchen/static/src/pos/pos_store.js:94-119).
- Reason: the kitchen has the dishes already, and the paper must not be lost (not confirmed: only the notes of the run say it).
- Evidence: (confirmed: test TestKitchenOrder.test_window_of_a_failed_print). (confirmed: test TestKitchenOrder.test_reprint_after_a_failed_print). Odoo's own test_01_pos_restaurant expects the dishes to wait for Order again, so its tries run with the stations off (confirmed: dev/odoo-till-tests.sh:36-39, addons/tecbase/tests/test_kitchen.py:373-380).

### 53. A table shows the number of its unsent dishes, also at a till with no printer (v1.0.1, D9)

- Date: 2026-12-22.
- Decision: the product stays as it is, and Odoo's own test_user_on_residual_order, which expects no number, is on the list of known failures (confirmed: dev/odoo-till-tests.sh:20-26).
- Reason: with the kitchen stations the dish waits for Order, so the number is right (inferred: comment at dev/odoo-till-tests.sh:20-21).
- Evidence: the same test runs with the stations off, and must pass there (confirmed: test TestResidualOrder.test_user_on_residual_order).

### 52. A browser test and a server test prove the Kitchen Display (v1.0.1, D8)

- Date: 2026-12-22.
- Decision: the browser test has the till, the board and the floor plan in one browser, in Light and Dark, at 1440x900 and 390x844 (confirmed: addons/tecbase/tests/test_kitchen.py:68-77, 140-144, 174-178). The server test sends the till's own sync, and reads the board as a user with only the Kitchen right (confirmed: addons/tecbase_kitchen/tests/common.py:34-37, 58).
- Reason: the first finds a break in the flow and the look; the second finds a lost dish, a double dish and a price in reach (not confirmed: only the notes of the run say it).
- Evidence: (confirmed: test TestKitchen1440.test_flow_light). (confirmed: test TestKitchenActions.test_a_chef_opens_nothing_more). No test uses a real kitchen printer or a real tablet.

### 51. Each station completes its own part of an order (v1.0.1, D7)

- Date: 2026-12-22.
- Decision: one press of Order makes one ticket for each station and each course. The table shows Ready when one of its tickets is ready, then the minutes of a late one, then Cooking (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:67-94, 125-139).
- Reason: the drinks are ready before the food, and the waiter brings them first (not confirmed: only the notes of the run say it).
- Evidence: (confirmed: test TestKitchenActions.test_the_bar_is_ready_first). (confirmed: test TestKitchenTables.test_ready_then_what_is_left).

### 50. The Kitchen Display shows only for a bar or restaurant (v1.0.1, D5)

- Date: 2026-12-22.
- Decision: the app is on the Apps home while at least one active till has "Is a Bar/Restaurant" on and the Point of Sale app is on (confirmed: addons/tecbase_kitchen/models/ir_ui_menu.py:7-28, addons/tecbase_kitchen/models/pos_config.py:7-17, 28-34).
- Reason: a shop sees no app that it does not use (not confirmed: only the notes of the run say it).
- Evidence: (confirmed: test TestKitchenApp.test_till_set_to_restaurant_and_back). (confirmed: test TestAppSwitches.test_pos_off_takes_the_kitchen_display_along). An existing server gets the app with `tecbase update`, because `tecbase` depends on the module (confirmed: addons/tecbase/__manifest__.py:34, deploy/tecbase.sh:874).

### 49. A Kitchen right opens only the Kitchen Display (v1.0.1, D4)

- Date: 2026-12-22.
- Decision: the group `tecbase_kitchen.group_kitchen` adds this one app to a user, with no till and no price. Each user of the Point of Sale has it too, and only a manager of the Point of Sale changes the stations (confirmed: addons/tecbase_kitchen/security/kitchen_security.xml:3-16, addons/tecbase_kitchen/security/ir.access.csv:2-4, addons/tecbase_kitchen/models/res_groups.py:7-9).
- Reason: the money stays with the cashiers (not confirmed: only the notes of the run say it).
- Evidence: (confirmed: test TestKitchenApp.test_who_sees_the_app). (confirmed: test TestKitchenActions.test_a_chef_opens_nothing_more). (confirmed: test TestKitchenActions.test_the_board_holds_no_private_data). Odoo's own rules for each internal user stay: such a user can read products and contacts by a direct address or call (not confirmed: the review of the run tried it, and no test holds it).

### 48. What the first Kitchen Display has, and what comes in v1.0.2 (v1.0.1, D3)

- Date: 2026-12-22.
- Decision: v1.0.1 has the three columns, the stations Kitchen and Bar, the late time, the sound, the state on the floor plan, the list of tickets and the settings of the stations (confirmed: addons/tecbase_kitchen/static/src/board/board.js:10-19, addons/tecbase_kitchen/data/kitchen_stations.xml:5-13, addons/tecbase_kitchen/views/kitchen_menus.xml:15-17). The preparation time report, own stage names and a kitchen screen for shop tills are in the v1.0.2 cycle (inferred: docs/design/v1.0.2-backlog.md:50-56).
- Reason: a restaurant can work with this part first (not confirmed: only the notes of the run say it).
- Evidence: the kitchen never blocks a payment (KEEP-3) (confirmed: test TestKitchenOrder.test_payment_with_no_order). (confirmed: test TestKitchenStations.test_the_list_of_tickets).

### 47. The Kitchen Display is a module of our own

- Date: 2026-12-22.
- Decision: v1.0.1 brings a Kitchen Display module of our own, `tecbase_kitchen`, on Odoo Community's own preparation records (v1.0.1, D1) (confirmed: addons/tecbase_kitchen/__manifest__.py:2-7, addons/tecbase_kitchen/models/kitchen_ticket.py:13-14). No code of Odoo Enterprise or of the Cybrosys module is read or copied (D6) (not confirmed: only the notes of the run say it).
- Reason: Odoo's kitchen display is in Odoo Enterprise, which needs a paid licence. The free Cybrosys module blocks the payment until the kitchen is done, and it can drop an order without a message.
- Evidence: before it, no kitchen module, menu or action was in the databases `tecbase` and `tecbase_demo` (inferred: a query of 2026-12-22). Now a new restaurant till brings the app (confirmed: test TestKitchenApp.test_new_restaurant_till).

### 46. The saved list moves from v1.0.1 to v1.0.2, and v1.0.1 holds the fixes from the QA team

- Date: 2026-12-22.
- Decision: each part of the old v1.0.1 list, also the MyInvois proof of entry 33, is in the v1.0.2 cycle (not confirmed: only the roadmap and the backlog page say it).
- Reason: the QA team reported a serious gap, and the owner wants that work first (not confirmed: the owner's message of that day).
- Evidence: the backlog page holds the parts (inferred: docs/design/v1.0.2-backlog.md:1-5).

### 45. No command drops, moves or serves data in a state that it has not proven (run 10, the review of T-5)

- Date: 2026-12-18.
- Decision: no command drops, moves or serves a customer's data in a state that it has not proven, and no advice costs work. The old data stays until the new data answers (confirmed: deploy/tecbase.sh:609-636, 830-833). After a cut, data that people can have worked on goes back only after a "y" (confirmed: deploy/tecbase.sh:86-97).
- Reason: the first restore could put older data in place of a week of work, and its line said that all was well (not confirmed: only the notes of run 10 say it).
- Evidence: the script test stops a restore, an update and an install at each step, and a power loss does so on the GitHub servers (confirmed: deploy/tecbase.test.sh:879-938, 1190-1314, .github/workflows/test.yml:328-396, 505-530).

### 44. TecBase runs on Ubuntu 24.04 and 26.04 (run 10, D18)

- Date: 2026-12-18.
- Decision: `tecbase setup` takes these two systems and refuses each other one (confirmed: deploy/tecbase.sh:160-163).
- Reason: the owner wants both systems in v1.0.0 (not confirmed: only the notes of run 10 say it).
- Evidence: the deploy job runs on both (confirmed: .github/workflows/test.yml:53-55). A check keeps its list the same as that of `setup` (confirmed: dev/parts.test.sh:51).

### 43. `tecbase update` updates the ERP and the `tecbase` command (run 10, D17)

- Date: 2026-12-18.
- Decision: each image holds the `tecbase` command of its release, and the update puts it on the server after the new version answers (confirmed: Dockerfile:37-38, deploy/tecbase.sh:874-892).
- Reason: a server had no way to get a newer command when a release needs one (not confirmed: only the notes of run 10 say it).
- Evidence: the deploy job compares the command with that of the image after each update (confirmed: .github/workflows/test.yml:439-444, 482, 526-530).

### 42. A release is `<version>` and `latest`, and a server records the exact version (run 10, D16)

- Date: 2026-12-18.
- Decision: the one line takes `latest` and writes its exact version in `compose.yaml`. `tecbase update` with no version finds the newest one and asks first (confirmed: deploy/tecbase.sh:383-391, 858-871).
- Reason: the version of a server changes only when an operator updates it (inferred: deploy/tecbase.sh:349, 862-869).
- Evidence: (confirmed: deploy/tecbase.test.sh:306-308, 364-373, 1038-1047). (confirmed: .github/workflows/test.yml:466-469).

### 41. A failed update brings the old version and its data back by itself (run 10, D11)

- Date: 2026-12-18.
- Decision: an update makes a backup first and works on a second copy of the data. When a step fails, the version and the data from before come back with no question (confirmed: deploy/tecbase.sh:785-787, 809-828, 655-674).
- Reason: an update must never leave a Business broken (not confirmed: only the notes of run 10 say it).
- Evidence: the deploy job updates to three broken images, and the record and the files stay (confirmed: .github/workflows/test.yml:494-504).

### 40. GitHub builds the release image when a version tag is pushed (run 10, D10)

- Date: 2026-12-18.
- Decision: a tag such as `v1.2.3` starts `deploy/release.sh` on an amd64 runner. The same script runs on the Mac (confirmed: .github/workflows/release.yml:5-7, 14, 29, deploy/release.sh:7-8).
- Reason: the servers are amd64 and the Mac is arm64 (inferred: deploy/release.sh:42, and the Mac's processor).
- Evidence: each test run does a dry run of the script (confirmed: .github/workflows/test.yml:81-90). The first release, 1.0.0, ran from the Mac on 2026-12-19, because the package that GitHub made was public. Release 1.0.1 ran on GitHub on 2026-12-23 (not confirmed: run 51207287703 of release.yml).

### 39. Setup does not ask for the email server (run 10, D7)

- Date: 2026-12-18.
- Decision: the operator sets the email in Odoo with a guide page, and `tecbase status` shows whether a server is set (confirmed: deploy/tecbase.sh:498-502, 316-336).
- Reason: each provider has its own values and steps (inferred: docs/operations/set-up-email.md:24).
- Evidence: (confirmed: .github/workflows/test.yml:171).

### 38. The image is private, and a server has a token that only reads it (run 10, D6)

- Date: 2026-12-18.
- Decision: the image is in GitHub's registry. Setup asks for the token once, and only Docker's root-only file keeps it (confirmed: deploy/tecbase.sh:15, 336, 373-382). The script comes from the public repo (confirmed: deploy/install.sh:12).
- Reason: the owner wants the product closed. GitHub's registry takes only a classic token, with `read:packages` (inferred: docs/operations/set-up-a-business.md:26-30).
- Evidence: the release stops when anyone can read the package (confirmed: deploy/release.sh:13-26, 50-58). The token does not show on the screen or in the log (confirmed: deploy/tecbase.test.sh:464-472).

### 37. Caddy stands in front of Odoo and gets the certificate (run 10, D4)

- Date: 2026-12-18.
- Decision: Caddy has ports 80 and 443, and Odoo publishes no port. In public mode, setup first checks that the domain points at the server (confirmed: deploy/tecbase.sh:197-207, 234-239, 275-281, 328).
- Reason: the owner added HTTPS to run 10; the design had left the reverse proxy out (inferred: docs/design/2026-12-08-tecbase-base-design.md:194).
- Evidence: port 8069 does not answer, and http goes to https (confirmed: .github/workflows/test.yml:112-118). No run has used a real domain (not confirmed: the deploy job uses Caddy's own test certificate).

### 36. One line installs the `tecbase` command and starts its setup (run 10, D3)

- Date: 2026-12-18.
- Decision: the commands are `help`, `setup`, `status`, `update`, `install`, `backup`, `restore` and `logs`. A setup that stops says how to continue (confirmed: deploy/tecbase.sh:26-39, 139-143, deploy/install.sh:2-3, 15-17).
- Reason: the operator needs one command for the whole life of a server (not confirmed: only the notes of run 10 say it).
- Evidence: the deploy job runs the one line, with a failure, and then setup again (confirmed: .github/workflows/test.yml:93-109).

### 35. `tecbase setup` asks one question at a time, and makes the owner's account (run 10, D2)

- Date: 2026-12-18.
- Decision: setup asks for the name, the owner, the domain and its mode, the logo and the demo data. It shows a first password once. Each answer is also an option (confirmed: deploy/tecbase.sh:286-344, 434-443). The modes are public and proxy; there is none with only an IP address (confirmed: deploy/tecbase.sh:321-327, 187-196).
- Reason: the owner wants a short setup that a script can do too (not confirmed: only the notes of run 10 say it).
- Evidence: (confirmed: deploy/tecbase.test.sh:409-486). The owner logs in with that password as Owner (confirmed: .github/workflows/test.yml:119-126).

### 34. Odoo's click test runs with the TecBase modules, in Light and Dark (run 9)

- Date: 2026-12-18.
- Decision: the click test runs as the admin and as Odoo's demo user, in Light and in Dark, one browser run per root app (confirmed: addons/tecbase/tests/test_click.py:79-100).
- Reason: the design asks for the click test with the TecBase modules in both modes (inferred: docs/design/2026-12-08-tecbase-base-design.md:246).
- Evidence: the page mode is checked before the bot starts, so a Light page cannot pass as Dark (confirmed: addons/tecbase/tests/test_click.py:12-21). Odoo's own "To Post" error is skipped for the demo user only (confirmed: addons/tecbase/tests/test_click.py:26-33).

### 33. The MyInvois proof moves to the v1.0.1 cycle (run 9b)

- Date: 2026-12-18.
- Decision: the MyInvois flow tour and the invoice to the pre-production system are not in v1.0.0 (not confirmed: only the run plan and the backlog page say it, and no tour for it exists in the code).
- Reason: the owner needs a pre-production account for a real tax number first (inferred: docs/design/2026-12-08-tecbase-base-run-plan.md:9-11).
- Evidence: the backlog page holds the item (inferred: docs/design/v1.0.2-backlog.md:22-26). The module list still has Odoo's MyInvois modules (confirmed: addons/tecbase/__manifest__.py:17-20).

### 32. The Expenses split wizard respects the right to read the expense (run 8, D19, F25)

- Date: 2026-12-17.
- Decision: the Invoicing roles do not read any open expense in the split wizard, and its lines follow the right to read the expense (confirmed: addons/tecbase/data/tecbase_data.xml:29-36).
- Reason: Odoo's own wizard showed the name and amount of any open expense (inferred: comment at addons/tecbase/data/tecbase_data.xml:29, 33).
- Evidence: no test cited here; see the expense tests for the wizard (not confirmed: no test was read that names these two access records).

### 31. The Invoicing Dashboard shows TecBase's own figures (run 8, D8)

- Date: 2026-12-16.
- Decision: Odoo's five dashboard figures are off, and TecBase's figures take their place (confirmed: addons/tecbase/data/tecbase_data.xml:37-38).
- Reason: the prototype's dashboard has other figures (inferred: docs/design/2026-12-08-tecbase-base-run-plan.md:78-80).
- Evidence: the Dashboard shows only for users with the Invoicing groups (confirmed: addons/tecbase/models/figures.py:346-348).

### 30. The Invoicing role "Administrator" sees the Dashboard, Accounting and Review (run 8, D7, D15)

- Date: 2026-12-16.
- Decision: the group `account.group_account_manager` implies the basic and read-only Invoicing groups, and not Odoo's full-accounting group (confirmed: addons/tecbase/data/tecbase_data.xml:24-28).
- Reason: the full-accounting group also opens every employee's expenses (inferred: comment at addons/tecbase/data/tecbase_data.xml:24-25).
- Evidence: (confirmed: test TestInvoicingRights.test_administrator).

### 29. A figure shows only when the user may read its data (run 8b)

- Date: 2026-12-16.
- Decision: the Customers page shows "Sales this year" only with read access to sales orders, and "Owed" only with read access to the credit field (confirmed: addons/tecbase/models/figures.py:299, 310).
- Reason: the owner's rule says "Owed" keeps Odoo's rights (inferred: docs/design/2026-12-08-tecbase-base-run-plan.md:94).
- Evidence: (confirmed: test TestCustomerFigures.test_rights). A seller without Invoicing rights gets AccessError on the credit field (confirmed: test TestCustomerAndTeamFigures.test_rights).

### 28. Tests run on GitHub on test branches only (run 7, D21)

- Date: 2026-12-15.
- Decision: a workflow runs the tests when someone pushes a branch named ci/ or ci-full/ (confirmed: .github/workflows/test.yml:11-13).
- Reason: the full test run is long, and the Mac is slow for it (inferred: .github/workflows/test.yml:1-3).
- Evidence: the workflow only tests. Its deploy job builds the release image as a dry run, and pushes none (confirmed: .github/workflows/test.yml:81-90). Its token only reads the repo (confirmed: .github/workflows/test.yml:14-15).

### 27. Odoo's Settings never sell Enterprise (REQ-3)

- Date: 2026-12-15.
- Decision: a Settings option that opens Odoo's upgrade window is hidden, and so is the box of a module that this Odoo lacks (confirmed: addons/tecbase/models/res_config_settings.py:40-63).
- Reason: Enterprise is not in the product (inferred: docs/design/2026-12-08-tecbase-base-design.md:164-165).
- Evidence: (confirmed: test TestNoUpgrade.test_settings). No text in Settings promises an AI (confirmed: test TestNoUpgrade.test_icons_and_texts).

### 26. Leads and Recurring revenues are on at first install (run 1, D6, D7)

- Date: 2026-12-12.
- Decision: the internal user group implies Leads and Recurring revenues, on install only (confirmed: addons/tecbase/data/tecbase_data.xml:40-46).
- Reason: the prototype's CRM uses both (inferred: comment at addons/tecbase/data/tecbase_data.xml:44).
- Evidence: (confirmed: test TestCrmSettings.test_leads_and_recurring_on). A Business that switches one off keeps it off after an update (confirmed: test TestCrmSettings.test_switched_off_stays_off_after_update).

### 25. Web addresses start with /app (run 4, D16; built in run 5)

- Date: 2026-12-11.
- Decision: the web client answers on /app and /app/..., and /odoo/... redirects to /app/... with a 302 (confirmed: addons/tecbase_theme/controllers/main.py:9-18).
- Reason: the Odoo name must not show in the address (inferred: docs/design/2026-12-08-tecbase-base-design.md:105).
- Evidence: (confirmed: test TestAppAddress.test_odoo_redirects_to_app). A redirect never leaves the host (confirmed: test TestAppAddress.test_redirect_stays_on_this_host).

### 24. An app switch in Settings archives the app's root menu (run 5)

- Date: 2026-12-11.
- Decision: off archives the root menu and on restores it, for nine apps, and no data is deleted (confirmed: addons/tecbase/models/res_config_settings.py:5-17, 84-94).
- Reason: uninstalling an app deletes its data and the modules that depend on it (inferred: docs/design/2026-12-08-tecbase-base-design.md:190).
- Evidence: a module update keeps a hidden app hidden (confirmed: addons/tecbase/models/ir_ui_menu.py:89-100). (confirmed: test TestAppSwitches.test_pos_off_and_on). A POS order still opens after the switch (confirmed: test TestAppSwitchKeepsData.test_order_still_opens).

### 23. The Base apps get their Apps home group, colour and icon from `tecbase` (run 5)

- Date: 2026-12-11.
- Decision: `tecbase` sets `tecbase_group` on nine root menus. The theme only holds the field, because it installs before the apps (confirmed: addons/tecbase/data/tecbase_data.xml:11-21).
- Reason: the theme does not depend on the Base apps (inferred: comment at addons/tecbase/data/tecbase_data.xml:12).
- Evidence: a menu with a group shows in it, and a menu with no group shows in Other (confirmed: test TestAppsHome.test_group_and_other in addons/tecbase_theme/tests/test_apps_home.py). Discuss, Calendar, Dashboards and Settings stay off the Apps home (confirmed: addons/tecbase_theme/models/ir_ui_menu.py:3-9).

### 22. The pop-up module is installed by the install step, not by the depends list (run 4, D10)

- Date: 2026-12-10.
- Decision: `tecbase` installs `tecbase_form_dialog` in its post-install hook, and does not depend on it (confirmed: addons/tecbase/__init__.py:24-25).
- Reason: Odoo removes every module that depends on a removed module. The rollback switch must keep `tecbase` (inferred: docs/design/2026-12-08-tecbase-base-design.md:99).
- Evidence: (confirmed: test TestTecbase.test_popup_module_installed_by_hook). After the uninstall, Odoo's full-page form returns (confirmed: test TestRollback.test_full_page_form).

### 21. Pop-up forms use a few small patches around one opener (run 4, D6)

- Date: 2026-12-10.
- Decision: the module patches the form compiler, the button box and the form, list, kanban and calendar controllers (confirmed: addons/tecbase_form_dialog/static/src/form_dialog.js:158-276).
- Reason: Odoo hides the chatter and the smart buttons in every dialog (inferred: docs/design/2026-12-08-tecbase-base-design.md:114).
- Evidence: (confirmed: test TestPopup.test_chatter_and_links). (confirmed: test TestPopup.test_smart_buttons).

### 20. The dark Point of Sale has its own bundles (run 3, D14; built in run 7)

- Date: 2026-12-09.
- Decision: the POS and its customer display have dark asset bundles (confirmed: addons/tecbase_theme/__manifest__.py:90-101).
- Reason: Odoo Community has no dark POS styles (inferred: docs/design/2026-12-08-tecbase-base-run-plan.md:64).
- Evidence: (confirmed: test TestPosBundles.test_light_and_dark).

### 19. The login, reset and portal pages stay light (run 3, D10, D11)

- Date: 2026-12-09.
- Decision: only light styles load on the frontend bundle (confirmed: addons/tecbase_theme/__manifest__.py:24-29).
- Reason: the prototype's login has one look (inferred: comment at addons/tecbase_theme/__manifest__.py:24).
- Evidence: the login page has no Odoo mark (confirmed: test TestLoginPage.test_no_odoo_brand).

### 18. The image version shows in the login footer and in Settings (run 3, D13)

- Date: 2026-12-09.
- Decision: the image build argument `TECBASE_VERSION` becomes an environment variable, and a build with no version shows "dev" (confirmed: Dockerfile:4-6).
- Reason: the Host must see which version a Business runs (inferred: docs/design/2026-12-08-tecbase-base-run-plan.md:112).
- Evidence: (confirmed: test TestVersion.test_login_footer_version). (confirmed: test TestNoUpgrade.test_version).

### 17. Odoo's chat bot stays hidden, and its user stays as it is (run 2, D10)

- Date: 2026-12-09.
- Decision: a new user gets no chat with the bot, and a message to the bot gets no answer. The bot user keeps its partner and has the name "TecBase Bot" (confirmed: test TestBot.test_no_chat_no_answer).
- Reason: scheduled actions and later AI modules run as this user (inferred: docs/design/2026-12-08-tecbase-base-design.md:91).
- Evidence: (confirmed: test TestBot.test_bot_user_kept). (confirmed: test TestTecbase.test_system_user_kept).

### 16. Customer accounts are "On invitation" (run 1, D5)

- Date: 2026-12-09.
- Decision: the sign-up scope is set to b2b, and an admin's later choice stays through updates (confirmed: addons/tecbase/data/tecbase_data.xml:40-42).
- Reason: a Business does not want strangers to open accounts (inferred: comment at addons/tecbase/data/tecbase_data.xml:41).
- Evidence: (confirmed: test TestSignup.test_on_invitation_after_install). Free sign-up stays possible by choice (confirmed: test TestSignup.test_free_signup_kept).

### 15. The brand is removed inside the theme module, not in a module of its own

- Date: 2026-12-09.
- Decision: the theme hides the brand promotion node and keeps the node for modules that extend it (confirmed: addons/tecbase_theme/views/webclient_templates.xml:122-127).
- Reason: the look and the brand change together (inferred: docs/design/2026-12-08-tecbase-base-design.md:194).
- Evidence: the repo has three TecBase modules and none for debranding (inferred: addons/ holds tecbase, tecbase_theme and tecbase_form_dialog, listed by git ls-files).

### 14. DM Sans is the font

- Date: 2026-12-09.
- Decision: DM Sans, under the SIL Open Font License, is the first system font (confirmed: addons/tecbase_theme/static/src/scss/primary_variables.scss:35).
- Reason: the Gendy font forbids commercial use and logos (inferred: docs/design/2026-12-08-tecbase-base-design.md:177).
- Evidence: the font licence is named in the font rules (confirmed: addons/tecbase_theme/static/src/scss/fonts.scss:1).

### 13. The image has a development test stage with a browser (run 1, D8)

- Date: 2026-12-09.
- Decision: a build stage `dev-test` adds Chromium. The shipped image is the default stage with no browser (confirmed: Dockerfile:16-35).
- Reason: Odoo's browser tests need Chromium on the Mac (inferred: comment at Dockerfile:16).
- Evidence: the last stage copies `addons`, `oca` and the `tecbase` command only (confirmed: Dockerfile:31-38).

### 12. The Odoo update ping is off (run 1)

- Date: 2026-12-08.
- Decision: the scheduled action that sends the database ID and user counts to odoo.com is inactive (confirmed: addons/tecbase/data/tecbase_data.xml:3-6).
- Reason: Business data must not leave the VM without need (inferred: docs/design/2026-12-08-tecbase-base-design.md:227).
- Evidence: (confirmed: test TestTecbase.test_update_ping_off).

### 11. Odoo's online services and the module upload are removed (run 1, D3, D4)

- Date: 2026-12-08.
- Decision: seven modules are uninstalled after install, among them partner autocomplete, IAP lead mining and the module import (confirmed: addons/tecbase/__init__.py:4-13).
- Reason: they send data to Odoo S.A. or add modules from outside (inferred: docs/design/2026-12-08-tecbase-base-design.md:227).
- Evidence: (confirmed: test TestTecbase.test_online_services_removed). Odoo's MyInvois proxy client stays (confirmed: addons/tecbase/tests/test_tecbase.py:16).

### 10. The daily backup is Odoo's OCA module, set to 14 days (run 1)

- Date: 2026-12-08.
- Decision: one backup record runs daily, in zip format, and keeps 14 days (confirmed: addons/tecbase/data/tecbase_data.xml:47-52).
- Reason: the owner wants the admin to switch the backup on and off inside Odoo (inferred: docs/design/2026-12-08-tecbase-base-design.md:185).
- Evidence: (confirmed: test TestDailyBackup.test_backup_record_and_job). (confirmed: test TestDailyBackup.test_settings_switch).

### 9. OCA modules are unchanged copies in oca/ with their source commit (run 1)

- Date: 2026-12-08.
- Decision: `auto_backup` sits in `oca/`, and the page `oca/README.md` names its source branch and commit (confirmed: oca/README.md:5-9).
- Reason: a changed AGPL-3 module would oblige the Host to offer its source (inferred: docs/design/2026-12-08-tecbase-base-design.md:89).
- Evidence: the check is a manual diff (confirmed: oca/README.md:11). No automatic test checks the copy (not confirmed: no test for KEEP-5 was found).

### 8. Only the Host installs, upgrades or uninstalls modules, and the Apps menu is hidden (run 1)

- Date: 2026-12-08.
- Decision: every install, upgrade and uninstall button, and a write of a module's state, refuses any user except the superuser (confirmed: addons/tecbase/models/ir_module.py:12-65). The Apps menu is inactive for everyone (confirmed: addons/tecbase/data/tecbase_data.xml:7-10).
- Reason: Business admins would install untested and paid modules (inferred: docs/design/2026-12-08-tecbase-base-design.md:191).
- Evidence: (confirmed: test TestInstallBlock.test_business_users_refused). (confirmed: test TestInstallBlock.test_apps_menu_hidden).

### 7. Local development runs in Apple containers

- Date: 2026-12-08.
- Decision: `dev/start.sh` starts PostgreSQL and Odoo with the `container` command, and `--demo` makes a demo database (confirmed: dev/start.sh:3-4, 54-55).
- Reason: the Mac has no Docker (inferred: docs/design/2026-12-08-tecbase-base-design.md:24).
- Evidence: the script builds the image with `container build` (confirmed: dev/start.sh:71).

### 6. The three TecBase modules have a closed licence

- Date: 2026-12-08.
- Decision: `tecbase`, `tecbase_theme` and `tecbase_form_dialog` name "Other proprietary" (confirmed: addons/tecbase/__manifest__.py:5, addons/tecbase_theme/__manifest__.py:5, addons/tecbase_form_dialog/__manifest__.py:5).
- Reason: the owner wants the code closed (inferred: docs/design/2026-12-08-tecbase-base-design.md:189).
- Evidence: the OCA module keeps its AGPL-3 licence (confirmed: oca/auto_backup/__manifest__.py:16).

### 5. Odoo changes only through modules, on our own TecBase modules (KEEP-1)

- Date: 2026-12-08.
- Decision: the product is three Odoo modules. The image copies only `addons` and `oca` into `/mnt`, and Odoo's source copy is git-ignored (confirmed: Dockerfile:31-35, .gitignore:13-14).
- Reason: an edit of Odoo's code would collide with each Odoo update (inferred: docs/design/2026-12-08-tecbase-base-design.md:178).
- Evidence: the addons path names only the two folders (confirmed: Dockerfile:13).

### 4. The base is Odoo 20.0 Community, from one dated official image

- Date: 2026-12-08.
- Decision: the image starts from `odoo:20.0-20261203`, and a label records it (confirmed: Dockerfile:2-3).
- Reason: the owner chose the latest version and the free edition. Odoo 19 and Enterprise were rejected (inferred: docs/design/2026-12-08-tecbase-base-design.md:164-165).
- Evidence: the module versions follow Odoo's form `20.0.x.y.z` (confirmed: addons/tecbase/__manifest__.py:4). The depends list holds Community modules only (inferred: addons/tecbase/__manifest__.py:8-35).

### 3. One Business has one VM, one database and one image (hosting model)

- Date: 2026-12-08.
- Decision: one `tecbase setup` makes one server for one Business, with one database from one image (confirmed: deploy/tecbase.sh:19, 253-282).
- Reason: one database with many companies leaks data more easily (inferred: docs/design/2026-12-08-tecbase-base-design.md:170).
- Evidence: Odoo serves only the database `tecbase` (confirmed: deploy/tecbase.sh:223-231). The deploy job runs such a server (confirmed: .github/workflows/test.yml:47-58).

### 2. The Apps home leaves out AI figures and Inbox, Broadcasts and Discuss

- Date: 2026-12-08.
- Decision: Discuss is not an app tile (confirmed: addons/tecbase_theme/models/ir_ui_menu.py:3-9).
- Reason: there are no AI modules yet, and Discuss belongs to the Inbox (inferred: docs/design/2026-12-08-tecbase-base-design.md:166-168, 183).
- Evidence: no AI count exists in the count functions (confirmed: addons/tecbase/models/ir_ui_menu.py:71-83).

### 1. A separate web app over Odoo's API, and Odoo's own source edits, are rejected

- Date: 2026-12-08.
- Decision: the product has no web app of its own (inferred: the repo holds only Odoo modules and scripts, from git ls-files).
- Reason: a web app must rebuild login, live updates, access rights and POS offline sync (inferred: docs/design/2026-12-08-tecbase-base-design.md:163).
- Evidence: Odoo patches use inheritance and `patch()` in modules (confirmed: addons/tecbase_form_dialog/static/src/form_dialog.js:158).

## Open questions

- Which of the rejected options in the design have no sign in the code? The Malay and Chinese texts, the document chains page and the small extras are examples (not confirmed: no entry above checks them).
- The owner confirms or removes each entry.
