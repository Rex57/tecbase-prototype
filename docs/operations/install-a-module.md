# Install a module

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

Commit: e01972646adeacf01809946bb6b03097b97fda56

This guide is for the Host's operator. Only the Host installs a module on the server of a Business, with `tecbase install <module>`. This page says why, and how.

GitHub installs a module with this command on real Ubuntu servers, in each test run. It also proves that a module that fails, or that does not exist, changes nothing (confirmed: .github/workflows/test.yml:531).

## Why only the Host installs modules

- An app that TecBase did not test or theme can break screens and flows. A paid module must not reach a server without payment (not confirmed: design only, docs/design/2026-12-08-tecbase-base-design.md:191).
- Paid TecBase modules, for example the AI modules later, stay off a server until the Host installs them (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:216).
- An uninstall deletes the app's data, and removes each module that depends on it (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:190).

## What a Business user sees

- There is no Apps menu (confirmed: addons/tecbase/data/tecbase_data.xml:7-10) (confirmed: test TestInstallBlock.test_apps_menu_hidden).
- Install, Upgrade and Uninstall refuse each user but the superuser, also through `sudo()`. The message is "Ask TecBase to switch this on" (confirmed: addons/tecbase/models/ir_module.py:12-16, 24-54) (confirmed: test TestInstallBlock.test_business_users_refused) (confirmed: test TestInstallBlock.test_module_uninstall_refused).
- A Settings box that needs a new module gives the same message (confirmed: test TestInstallBlock.test_settings_switch_refused).
- A change of a module's state is refused too (confirmed: addons/tecbase/models/ir_module.py:56-65) (confirmed: test TestInstallBlock.test_state_write_and_create_refused).
- Settings hides the boxes of modules that the image does not have, and the boxes that sell Odoo Enterprise (confirmed: addons/tecbase/models/res_config_settings.py:40-66) (confirmed: test TestNoUpgrade.test_settings).

When a Business sees "Ask TecBase to switch this on", it asks the Host. The Host decides, tries the module on a trial server, and installs it.

## Known limit

The block checks only the user ID (confirmed: addons/tecbase/models/ir_module.py:15). Code that runs as the superuser goes through it. A Business admin with Settings rights can switch on developer mode and write such code in a server action or a scheduled action (inferred: addons/tecbase/models/ir_module.py:12-16) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:217). The owner accepts this for now. A stricter check comes before paid modules ship (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:217).

## Before you install

1. Find the technical name of the module, such as `hr_holidays` for Time Off.
2. Check that the image holds the module. It holds Odoo's own modules, the TecBase modules and the OCA modules (confirmed: Dockerfile:30-36). For a new TecBase or OCA module, [release a version](release-a-version.md) with it and [update the Business](update-a-business.md) first.
3. Do not install again the modules that `tecbase` removes: `partner_autocomplete`, `crm_iap_enrich`, `crm_iap_mine`, `iap_crm`, `web_unsplash`, `mysubscription` and `base_import_module`. They are Odoo's online services and the module upload (confirmed: addons/tecbase/__init__.py:4-13).
4. Install the module on a trial server first, and look at its screens. `tecbase` has no command that removes a module.
5. Check the free disk: an install needs 4 times the size of the data, plus 1 GB (confirmed: deploy/tecbase.sh:799). The command checks it before it stops TecBase.
6. Tell the Business that TecBase stops. An install takes about as long as an [update](update-a-business.md#before-you-update), because it also works on a second copy of the data.

## Install

1. Log in to the server.
2. Install the module:

   ```bash
   sudo tecbase install <module>
   ```

   The command makes a backup, installs the module in a second copy of the data, checks that TecBase answers with it, and puts the copy in place (confirmed: deploy/tecbase.sh:785). Odoo's command line runs as the superuser, so the block lets it through (confirmed: test TestInstallBlock.test_superuser_allowed).
3. Wait for the line `Installed <module>: TecBase answers at https://<domain>` (confirmed: deploy/tecbase.sh:923).
4. Ask the Business admin to check the new app or setting.

| Another line | What it means |
|---|---|
| `<module> is already installed. Nothing changed.` | There is nothing to do |
| `TecBase 1.0.1 has no module <module> to install. Nothing changed.` | The name is wrong, or the image does not hold the module |
| `The module <module> did not install: ...`, then `Install stopped ... The data from before the install is back and TecBase answers. ...` | The module failed. The Business works as before. Send the end of `/var/log/tecbase.log` to the developers |

After a power loss, see [After a stop or a power loss](update-a-business.md#after-a-stop-or-a-power-loss).

Do not use `odoo module install` or `odoo module upgrade`: they fail on a TecBase database (not confirmed: the traps in AGENTS.md).

## Hide an app in place of an uninstall

A Business admin hides an app that the Business does not use. The admin does it in **Settings**, under **TecBase apps**, with no Host step (confirmed: addons/tecbase/views/res_config_settings_views.xml:9-19). Off hides the app's menus and its Apps home tile, and deletes no data. On shows it again (confirmed: addons/tecbase/models/res_config_settings.py:5-17, 84-90) (confirmed: test TestAppSwitches.test_pos_off_and_on) (confirmed: test TestAppSwitchKeepsData.test_order_still_opens). A user without Settings rights cannot change it (confirmed: test TestAppSwitches.test_refused_without_settings_rights). The Kitchen Display has no switch of its own: it goes and comes back with that of the Point of Sale (confirmed: addons/tecbase_kitchen/models/ir_ui_menu.py:7-28) (confirmed: test TestAppSwitches.test_pos_off_takes_the_kitchen_display_along).

## Remove a module

- The `tecbase` command has no uninstall (confirmed: deploy/tecbase.sh:34).
- An uninstall deletes the module's data. Ask the developers before you remove a module.
- Do not remove the Kitchen Display (`tecbase_kitchen`): `tecbase` needs it (confirmed: addons/tecbase/__manifest__.py:34), so Odoo removes `tecbase` with it (inferred: Odoo removes each module that depends on the one that goes).
- The pop-up forms module is the exception. Its uninstall brings back Odoo's full-page forms, and `tecbase` and the records stay (confirmed: addons/tecbase/__init__.py:24-25) (confirmed: test TestRollback.test_full_page_form).

## Related pages

- [Set up a Business](set-up-a-business.md)
- [Update a Business](update-a-business.md)
- [Environments](environments.md)
