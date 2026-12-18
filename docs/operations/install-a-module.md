# Install a module

> Status: draft · Owner: Rex57 · Reviewed: 2026-12-18

Commit: 1854b79f951abe98551cead01cce2fbe85906302

This runbook is for the Host's operator. Only the Host installs a module on a Business VM, with `tecbase install <module>`. This page says why, and how.

**Draft.** The block in Odoo is in the code at this commit. The `tecbase install` command does not exist yet: the repo has no `deploy/` folder at this commit (inferred: `git ls-tree HEAD deploy` lists no file). Run 10 builds it and tests this page on a test VM (not confirmed: plan only, docs/design/2026-12-08-tecbase-base-run-plan.md:108-111). Each step marked **(planned: run 10)** waits for run 10.

## Why only the Host installs modules

- An app that TecBase did not test or theme can break screens and flows. A paid module must not reach a VM without payment (not confirmed: design only, docs/design/2026-12-08-tecbase-base-design.md:191).
- Paid TecBase modules, for example the AI modules later, stay off a VM until the Host installs them (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:216).
- An uninstall deletes the app's data, and removes each module that depends on it (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:190).

## What a Business user sees

- There is no Apps menu (confirmed: addons/tecbase/data/tecbase_data.xml:7-10) (confirmed: test TestInstallBlock.test_apps_menu_hidden).
- Install, Upgrade and Uninstall refuse each user but the superuser, also through `sudo()`. The message is "Ask TecBase to switch this on" (confirmed: addons/tecbase/models/ir_module.py:12-16, 24-54) (confirmed: test TestInstallBlock.test_business_users_refused) (confirmed: test TestInstallBlock.test_module_uninstall_refused).
- A Settings box that needs a new module gives the same message (confirmed: test TestInstallBlock.test_settings_switch_refused).
- A change of a module's state is refused too (confirmed: addons/tecbase/models/ir_module.py:56-65) (confirmed: test TestInstallBlock.test_state_write_and_create_refused).
- Settings hides the boxes of modules that the image does not have, and the boxes that sell Odoo Enterprise (confirmed: addons/tecbase/models/res_config_settings.py:40-66) (confirmed: test TestNoUpgrade.test_settings).

When a Business sees "Ask TecBase to switch this on", it asks the Host. The Host decides, tests the module on the test VM, and installs it.

## Known limit

The block checks only the user ID (confirmed: addons/tecbase/models/ir_module.py:15). Code that runs as the superuser goes through it. A Business admin with Settings rights can switch on developer mode and write such code in a server action or a scheduled action (inferred: addons/tecbase/models/ir_module.py:12-16) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:217). The owner accepts this for now. A stricter check comes before paid modules ship (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:217).

## Before you install

1. Check that the module is in the image that the VM runs. The image holds Odoo's own modules, the TecBase modules in `/mnt/extra-addons` and the OCA modules in `/mnt/oca` (confirmed: Dockerfile:13, 30-33).
2. For a new TecBase or OCA module, release a new image and update the VM first (inferred: the image copies `addons/` and `oca/` when it is built, Dockerfile:32-33). See [Update a Business](update-a-business.md).
3. Do not install again the modules that `tecbase` removes: `partner_autocomplete`, `crm_iap_enrich`, `crm_iap_mine`, `iap_crm`, `web_unsplash`, `mysubscription` and `base_import_module`. They are Odoo's online services and the module upload (confirmed: addons/tecbase/__init__.py:4-13).
4. Install the module on the test VM first, and check its screens (not confirmed: the release order of docs/design/2026-12-08-tecbase-base-design.md:210).
5. Tell the Business: Odoo stops for a few minutes (not confirmed: the install stops Odoo, docs/design/2026-12-08-tecbase-base-design.md:216).

## Install

1. Log in to the Business VM as root.
2. Install the module (planned: run 10):

   ```bash
   tecbase install <module>
   ```

   The command stops Odoo, runs `odoo -d <db> -i <module> --stop-after-init`, and starts Odoo again (not confirmed: design only, docs/design/2026-12-08-tecbase-base-design.md:216). Odoo's command line runs as the superuser, so the block lets it through (confirmed: test TestInstallBlock.test_superuser_allowed).
3. Do the [health check](update-a-business.md#health-check).
4. Ask the Business admin to check the new app or setting.

Do not use `odoo module install` or `odoo module upgrade` (inferred: the development scripts do not use them, dev/start.sh:117-119). They fail on a TecBase database (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:122 names `odoo module install`).

## Hide an app in place of an uninstall

A Business admin hides an app that the Business does not use. The admin does it in **Settings**, under **TecBase apps**, with no Host step (confirmed: addons/tecbase/views/res_config_settings_views.xml:9-19). Off hides the app's menus and its Apps home tile, and deletes no data. On shows it again (confirmed: addons/tecbase/models/res_config_settings.py:5-17, 84-90) (confirmed: test TestAppSwitches.test_pos_off_and_on) (confirmed: test TestAppSwitchKeepsData.test_order_still_opens). A user without Settings rights cannot change it (confirmed: test TestAppSwitches.test_refused_without_settings_rights).

## Remove a module

- The `tecbase` command has no uninstall in v1 (not confirmed: the design names only setup, update and install, docs/design/2026-12-08-tecbase-base-design.md:78).
- An uninstall deletes the module's data. Ask the developers before you remove a module.
- The pop-up forms module is the exception. Its uninstall brings back Odoo's full-page forms, and `tecbase` and the records stay (confirmed: addons/tecbase/__init__.py:24-25) (confirmed: test TestRollback.test_full_page_form).

## Related pages

- [Set up a Business](set-up-a-business.md)
- [Update a Business](update-a-business.md)
- [Environments](environments.md)
