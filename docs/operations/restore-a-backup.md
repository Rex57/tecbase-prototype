# Restore a backup

> Status: draft · Owner: Rex57 · Reviewed: 2026-12-18

Commit: 1854b79f951abe98551cead01cce2fbe85906302

This runbook is for the Host's operator. It says where the backups of a Business are, how many days they stay, and how to restore one.

**Draft.** The daily backup is in the code at this commit. The VM folders and the restore commands come with run 10, which tests this page on a test VM (not confirmed: plan only, docs/design/2026-12-08-tecbase-base-run-plan.md:108-111). Each step marked **(planned: run 10)** waits for run 10. Run 10 also sets the final names of the folders and services.

## The two kinds of backup

**The daily backup.** The `tecbase` module makes it with the OCA module `auto_backup` (confirmed: addons/tecbase/data/tecbase_data.xml:47-52).

- It runs once a day (confirmed: oca/auto_backup/data/ir_cron.xml:3-14) (confirmed: test TestDailyBackup.test_backup_record_and_job). The first run is at 03:00 on the day after the install (confirmed: oca/auto_backup/data/ir_cron.xml:8-11). This time is in UTC, so it is 11:00 in Malaysia (inferred: Odoo keeps the times of its scheduled actions in UTC).
- Each backup is one zip file with the database and the uploaded files, the filestore (confirmed: oca/auto_backup/models/db_backup.py:31-36, 109-116) (confirmed: test TestDailyBackup.test_backup_writes_one_zip).
- The file name is the time of the backup in UTC: `YYYY_MM_DD_HH_MM_SS.dump.zip` (confirmed: oca/auto_backup/models/db_backup.py:176, 293-303).
- A failed backup posts "Database backup failed." on the backup record, and Odoo's log gets the error (confirmed: oca/auto_backup/models/db_backup.py:228-243) (confirmed: test TestDailyBackup.test_backup_unwritable_folder).
- A Business admin switches it off and on in **Settings**, under **Backup**, **Daily backup** (confirmed: addons/tecbase/models/res_config_settings.py:84-94) (confirmed: test TestDailyBackup.test_settings_switch).

**The update backup.** `tecbase update` makes one more backup with `odoo db dump` before each update, in the backups folder (planned: run 10) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:125).

## Where the backups are

- In the Odoo container: `<Odoo data folder>/backups/<database name>/` (confirmed: oca/auto_backup/models/db_backup.py:118-121) (confirmed: test TestDailyBackup.test_backup_record_and_job). Odoo's data folder is `/var/lib/odoo` (inferred: the development containers keep Odoo's data folder there, dev/start.sh:73, 90).
- On the VM: `/var/backups/tecbase/<database name>/` (planned: run 10) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:100, 145).
- Only on the VM. A lost VM loses its backups too. A copy outside the VM is later work, and the owner accepts this risk (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:203).

## How many days

- The daily backup keeps 14 days (confirmed: addons/tecbase/data/tecbase_data.xml:51) (confirmed: test TestDailyBackup.test_backup_record_and_job).
- After each good backup, `auto_backup` deletes the backups in its folder that are older than 14 days. It compares each file name with the date 14 days ago (confirmed: oca/auto_backup/models/db_backup.py:220-221, 248-262).
- To keep more days, change **Days to keep** on the **Automated Backups** record (confirmed: oca/auto_backup/view/db_backup_view.xml:23, 88-96). This menu shows in developer mode only (inferred: its parent menu is in Odoo's Technical menu). Each day kept needs the disk space of one full backup (inferred: each file is a full copy).

## Restore a backup

A restore replaces the whole database and its files with the backup. Each change after the time of the backup is lost.

The steps use `odoo` for the Odoo service of the compose file and `<db>` for the database name (planned: run 10). `odoo db dump` and `odoo db load` are Odoo's own commands (not confirmed: named in docs/design/2026-12-08-tecbase-base-design.md:125, 211; Odoo's source is not in this repo).

1. Tell the Business: Odoo stops, and each change after the backup time is lost.
2. Log in to the Business VM as root.
3. Go to the TecBase folder (planned: run 10):

   ```bash
   cd /opt/tecbase
   ```

4. List the backups (planned: run 10):

   ```bash
   ls -l /var/backups/tecbase/<db>/
   ```

5. Choose one backup file. The file names are times in UTC.
6. Make a backup of the data as it is now, so that you can go back to it (planned: run 10):

   ```bash
   docker compose exec odoo odoo db dump <db> "/var/lib/odoo/backups/<db>/$(date -u +%Y_%m_%d_%H_%M_%S).dump.zip"
   ```

7. Stop Odoo (planned: run 10):

   ```bash
   docker compose stop odoo
   ```

8. Load the backup in place of the database (planned: run 10). `--force` deletes the current database first.

   ```bash
   docker compose run --rm odoo odoo db load --force <db> /var/lib/odoo/backups/<db>/<backup file>
   ```

9. Start Odoo (planned: run 10):

   ```bash
   docker compose start odoo
   ```

10. Do the [health check](update-a-business.md#health-check).
11. Ask the Business admin to check that the newest records are from before the backup time.
12. Tell the Business the time of the data that it has now. Its users enter again each change after that time.

## Related pages

- [Update a Business](update-a-business.md)
- [Set up a Business](set-up-a-business.md)
