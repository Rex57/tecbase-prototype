# Decision log

> Status: draft · Owner: Rex57 · Reviewed: 2026-12-18

Commit: 4467349e0aa0f18fa5b3abe0bc7235337b42a327

## About this page

This page is a proposal. The owner confirms each entry.

Each entry has a date, the decision, the reason and the evidence. The newest entry is on top. The numbers rise with time.

A date is the day of the first commit that adds the code (inferred: git log with the search option on the cited file). The decision names come from the design document and the run plan. These two documents are leads, not evidence. A decision counts as confirmed only where code or a test shows it. Where nothing shows it, the entry says not confirmed.

The short name "D-n" in a run note (for example run 4, D10) is the owner's decision number in that run.

## Entries

### 47. The Kitchen Display is a module of our own

- Date: 2026-12-22.
- Decision: v1.0.1 brings a Kitchen Display module of our own, on Odoo Community's own preparation records (the owner's word, 2026-12-22; not built yet).
- Reason: Odoo's kitchen display is in Odoo Enterprise, which needs a paid licence. The free Cybrosys module blocks the payment until the kitchen is done, and it can drop an order without a message.
- Evidence: no kitchen module, menu or action was in the databases `tecbase` and `tecbase_demo` on 2026-12-22 (inferred: a query of that day).

### 46. The saved list moves from v1.0.1 to v1.0.2, and v1.0.1 holds the fixes from the QA team

- Date: 2026-12-22.
- Decision: each part of the old v1.0.1 list, also the MyInvois proof of entry 33, is in the v1.0.2 cycle (not confirmed: only the roadmap and the backlog page say it).
- Reason: the QA team reported a serious gap, and the owner wants that work first (not confirmed: the owner's message of that day).
- Evidence: the backlog page holds the parts (inferred: docs/design/v1.0.2-backlog.md:1-5).

### 45. No command drops, moves or serves data in a state that it has not proven (run 10, the review of T-5)

- Date: 2026-12-18.
- Decision: no command drops, moves or serves a customer's data in a state that it has not proven, and no advice costs work. The old data stays until the new data answers (confirmed: deploy/tecbase.sh:609-636, 830-833). After a cut, data that people can have worked on goes back only after a "y" (confirmed: deploy/tecbase.sh:86-97).
- Reason: the first restore could put older data in place of a week of work, and its line said that all was well (not confirmed: only the notes of run 10 say it).
- Evidence: the script test stops a restore, an update and an install at each step, and a power loss does so on the GitHub servers (confirmed: deploy/tecbase.test.sh:879-938, 1190-1314, .github/workflows/test.yml:328-396, 502-527).

### 44. TecBase runs on Ubuntu 24.04 and 26.04 (run 10, D18)

- Date: 2026-12-18.
- Decision: `tecbase setup` takes these two systems and refuses each other one (confirmed: deploy/tecbase.sh:160-163).
- Reason: the owner wants both systems in v1.0.0 (not confirmed: only the notes of run 10 say it).
- Evidence: the deploy job runs on both (confirmed: .github/workflows/test.yml:53-55). A check keeps its list the same as that of `setup` (confirmed: dev/parts.test.sh:51).

### 43. `tecbase update` updates the ERP and the `tecbase` command (run 10, D17)

- Date: 2026-12-18.
- Decision: each image holds the `tecbase` command of its release, and the update puts it on the server after the new version answers (confirmed: Dockerfile:34-35, deploy/tecbase.sh:874-892).
- Reason: a server had no way to get a newer command when a release needs one (not confirmed: only the notes of run 10 say it).
- Evidence: the deploy job compares the command with that of the image after each update (confirmed: .github/workflows/test.yml:439-444, 482, 523-527).

### 42. A release is `<version>` and `latest`, and a server records the exact version (run 10, D16)

- Date: 2026-12-18.
- Decision: the one line takes `latest` and writes its exact version in `compose.yaml`. `tecbase update` with no version finds the newest one and asks first (confirmed: deploy/tecbase.sh:383-391, 858-871).
- Reason: the version of a server changes only when an operator updates it (inferred: deploy/tecbase.sh:349, 862-869).
- Evidence: (confirmed: deploy/tecbase.test.sh:306-308, 364-373, 1038-1047). (confirmed: .github/workflows/test.yml:466-469).

### 41. A failed update brings the old version and its data back by itself (run 10, D11)

- Date: 2026-12-18.
- Decision: an update makes a backup first and works on a second copy of the data. When a step fails, the version and the data from before come back with no question (confirmed: deploy/tecbase.sh:785-787, 809-828, 655-674).
- Reason: an update must never leave a Business broken (not confirmed: only the notes of run 10 say it).
- Evidence: the deploy job updates to three broken images, and the record and the files stay (confirmed: .github/workflows/test.yml:491-501).

### 40. GitHub builds the release image when a version tag is pushed (run 10, D10)

- Date: 2026-12-18.
- Decision: a tag such as `v1.2.3` starts `deploy/release.sh` on an amd64 runner. The same script runs on the Mac (confirmed: .github/workflows/release.yml:5-7, 14, 29, deploy/release.sh:7-8).
- Reason: the servers are amd64 and the Mac is arm64 (inferred: deploy/release.sh:42, and the Mac's processor).
- Evidence: each test run does a dry run of the script (confirmed: .github/workflows/test.yml:81-90). The first release, 1.0.0, ran from the Mac on 2026-12-19, because the package that GitHub made was public. No release has run to its end on GitHub yet.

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
- Decision: the click test runs as the admin and as Odoo's demo user, in Light and in Dark, one browser run per root app (confirmed: addons/tecbase/tests/test_click.py:80-101).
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
- Decision: a build stage `dev-test` adds Chromium. The shipped image is the default stage with no browser (confirmed: Dockerfile:16-33).
- Reason: Odoo's browser tests need Chromium on the Mac (inferred: comment at Dockerfile:16).
- Evidence: the last stage copies `addons`, `oca` and the `tecbase` command only (confirmed: Dockerfile:31-35).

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
- Decision: the product is three Odoo modules. The image copies only `addons` and `oca` into `/mnt`, and Odoo's source copy is git-ignored (confirmed: Dockerfile:31-33, .gitignore:13-14).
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
