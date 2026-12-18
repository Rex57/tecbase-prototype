# Update a Business

> Status: draft · Owner: Rex57 · Reviewed: 2026-12-18

Commit: 1854b79f951abe98551cead01cce2fbe85906302

This runbook is for the Host's operator. It updates one Business VM to a new TecBase version, checks its health, and rolls it back when the update fails.

**Draft.** The deploy commands do not exist yet: the repo has no `deploy/` folder at this commit (inferred: `git ls-tree HEAD deploy` lists no file). Run 10 builds them and tests this page on a test VM (not confirmed: plan only, docs/design/2026-12-08-tecbase-base-run-plan.md:106-111). Each step marked **(planned: run 10)** waits for run 10. Run 10 also sets the final names of the command options, folders and services.

## Before you update

- A version is a tag of the TecBase image, for example `1.0.1`. Each release raises the number (not confirmed: design only, docs/design/2026-12-08-tecbase-base-design.md:116).
- A release goes to the test VM first. Update a Business VM only after the click test and the flow tests pass on the test VM (planned: run 10) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:210).
- Update the Business VMs one at a time (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:210).
- Odoo stops during the update. Choose a quiet time, and tell the Business before you start (inferred: the update stops Odoo, docs/design/2026-12-08-tecbase-base-design.md:125).

## Update

1. Write down the version that runs now: a rollback needs it. **Settings** shows it under **About** as "TecBase v<version>", and the login page shows it at the bottom (confirmed: addons/tecbase_theme/models/ir_http.py:14-17) (confirmed: test TestNoUpgrade.test_version) (confirmed: test TestLoginPage.test_version_in_footer).
2. Log in to the Business VM as root.
3. Check that the disk has space for one more full backup (planned: run 10):

   ```bash
   df -h /var/backups/tecbase
   ```

   The update writes a full backup before it changes the database (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:125).
4. Update to the new version (planned: run 10):

   ```bash
   tecbase update <new version>
   ```

   The command does these steps (not confirmed: design only, docs/design/2026-12-08-tecbase-base-design.md:125):
   1. It makes a backup with `odoo db dump` into the backups folder.
   2. It pulls the new image.
   3. It stops Odoo.
   4. It runs `odoo -d <db> -u base --stop-after-init`. This updates every installed module, so Odoo's own view changes also reach the database.
   5. It starts Odoo and checks `/web/health`.
   6. When the check fails, it prints the restore steps.
5. Write down the name of the backup file that the update made, from the end of the output (planned: run 10).
6. Do the [health check](#health-check).
7. Open the login page. It must show the new version (confirmed: test TestVersion.test_login_footer_version).
8. Ask the Business admin to open the main apps, for example Sales, Point of Sale and Invoicing. The Host has no web login on a Business VM (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:192).

Do not update one app module alone with `odoo -u <app>`. It puts that app's pages back to Odoo's own pages until `tecbase` is updated too (not confirmed: a note of the developers, written after this commit). Do not use `odoo module upgrade`: it fails on a TecBase database (not confirmed: a note of the developers, written after this commit).

### What an update keeps

- Apps that the Business switched off under **TecBase apps** stay off (confirmed: addons/tecbase/models/res_config_settings.py:89-90).
- The **Daily backup** switch and the number of days kept stay as the admin set them. Odoo loads these two records on the first install only (inferred: `noupdate` in oca/auto_backup/data/ir_cron.xml:2 and addons/tecbase/data/tecbase_data.xml:40, 47-52).
- The update ping to odoo.com stays off: each update switches it off again (confirmed: addons/tecbase/data/tecbase_data.xml:3-6).

## Health check

1. Check Odoo from outside the VM (planned: run 10):

   ```bash
   curl -fsS https://<domain>/web/health
   ```

   Exit code 0 means that Odoo answers. Another exit code means that it does not (inferred: `curl -f` exits with an error on an HTTP error status). `/web/health` is Odoo's own route (confirmed: dev/start.sh:93-95 uses it).
2. When the check fails, read the last lines of Odoo's log on the VM (planned: run 10). The compose file rotates the log (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:121, 232).

   ```bash
   cd /opt/tecbase && docker compose logs --tail 200 odoo
   ```

3. When you cannot fix the cause in a few minutes, roll back.

TecBase v1 sends no uptime alerts (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:235). Check each Business after each change.

## Roll back

Start with the first step. Do the restore only when the old version does not work.

1. Go back to the old version (planned: run 10) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:211):

   ```bash
   tecbase update <old version>
   ```

2. Do the [health check](#health-check).
3. Ask the Business admin to open the main apps.
4. When the old version does not work on the updated data, restore the backup that `tecbase update` made just before the update. Follow [Restore a backup](restore-a-backup.md) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:211).

**Warning:** a restore loses each change that users made after that backup. Roll back soon after the update, or not at all (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:211).

When only the pop-up forms break a flow, a smaller rollback is possible. See [Install a module](install-a-module.md#remove-a-module).

## Related pages

- [Set up a Business](set-up-a-business.md)
- [Restore a backup](restore-a-backup.md)
- [Environments](environments.md)
