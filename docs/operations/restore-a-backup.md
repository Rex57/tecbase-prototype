# Back up and restore a Business

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

Commit: e01972646adeacf01809946bb6b03097b97fda56

This guide is for the Host's operator. It says which backups there are, how to make one, how to keep a copy on another machine, and how to put one back.

GitHub runs the backup and the restore on real Ubuntu servers, in each test run, also with a power loss and a broken file (confirmed: .github/workflows/test.yml:328). A backup larger than 2 GB and a real power cut are on the [go-live check list](set-up-a-business.md#go-live-check-list).

## The backups

| | The daily backup | Your own backup |
|---|---|---|
| Who makes it | TecBase, once a day (confirmed: oca/auto_backup/data/ir_cron.xml:3-14) (confirmed: test TestDailyBackup.test_backup_record_and_job) | You, with `sudo tecbase backup`. An update and an install make one too |
| Where | `/var/backups/tecbase/tecbase/` (confirmed: oca/auto_backup/models/db_backup.py:118-121, deploy/tecbase.sh:273) | `/var/backups/tecbase/` (confirmed: deploy/tecbase.sh:577) |
| How long | 14 days (confirmed: addons/tecbase/data/tecbase_data.xml:51) | Until you delete it |
| What is in it | The database and the uploaded files (confirmed: oca/auto_backup/models/db_backup.py:31-36, 109-116) | The same |

- The name of each file is its time in UTC: `2026_12_18_03_00_00.dump.zip` is 03:00 UTC, 11:00 in Malaysia (confirmed: oca/auto_backup/models/db_backup.py:176, 293-303).
- Your own backup has a second file beside it, `....dump.zip.info`, with the TecBase version (confirmed: deploy/tecbase.sh:595). Keep the two together.
- A Business admin can turn the daily backup off, in **Settings**, under **Backup** (confirmed: addons/tecbase/models/res_config_settings.py:84-94) (confirmed: test TestDailyBackup.test_settings_switch). `tecbase status` warns when the newest backup is 48 hours old (confirmed: deploy/tecbase.sh:533).
- The daily backup is Odoo's own dump. A file that a user uploads while it runs can be missing in it. `tecbase backup` adds such a file (confirmed: deploy/tecbase.sh:579).
- An upload can also stop Odoo's dump. `tecbase backup` then tries again, up to 3 times in all (confirmed: deploy/tecbase.sh:576-580) (confirmed: deploy/tecbase.test.sh:1347-1359). The daily backup tries only once. When it fails, it leaves a file that is not whole, and `tecbase status` warns with `... is not whole: a backup runs now, or it failed` (confirmed: oca/auto_backup/models/db_backup.py:184-192, 228-243, deploy/tecbase.sh:529-531). Before important work, make your own.
- The daily files take disk: 14 full copies. To change the number of days, ask the developers.

## Make a backup

1. Log in to the server.
2. Run:

   ```bash
   sudo tecbase backup
   ```

   TecBase goes on while it works.
3. Read the name of the file:

   ```text
   Backup made: /var/backups/tecbase/2026_12_18_08_30_00.dump.zip
   To put it back: tecbase restore /var/backups/tecbase/2026_12_18_08_30_00.dump.zip
   ```

   With the line `The backup failed: see /var/log/tecbase.log.`, there is no new backup, and no half file stays (confirmed: deploy/tecbase.sh:571-574, 580, 594). Run the command again. When the line comes back, send the end of that log to the developers.

4. Delete your old backups from time to time. They do not go by themselves:

   ```bash
   sudo ls -lh /var/backups/tecbase
   sudo rm /var/backups/tecbase/<name>.dump.zip /var/backups/tecbase/<name>.dump.zip.info
   ```

## Keep a copy on another machine

**A lost server loses its backups too: the daily ones and your own.** TecBase makes no copy outside the server. Do this each week, and before each change of the server.

1. On the server, make a backup, as above.
2. On the other machine, copy the two files. Use the address of the server itself, not the domain: behind a proxy, the domain is the proxy.

   When you log in to the server as root:

   ```bash
   scp "root@<address of the server>:/var/backups/tecbase/<name>.dump.zip*" .
   ```

   When you log in as a user with `sudo`, first put a copy in your home folder, on the server:

   ```bash
   sudo sh -c 'install -o "$SUDO_USER" -m 600 /var/backups/tecbase/<name>.dump.zip* "$(getent passwd "$SUDO_USER" | cut -d: -f6)"'
   ```

   Then copy the two files on the other machine, and delete the copy in the home folder:

   ```bash
   scp "<user>@<address of the server>:<name>.dump.zip*" .
   ssh <user>@<address of the server> 'rm <name>.dump.zip*'
   ```

3. Compare the size of the copy with the size on the server.
4. Keep the copy where only the Host can read it: it holds all data of the Business.

## Restore a backup

**A restore replaces all data. Every change after the backup is lost.** TecBase is down while it works.

The restore needs free disk: 3 times the size of the unpacked backup, plus 1 GB (confirmed: deploy/tecbase.sh:737, deploy/tecbase.sh:693). The command checks this first, and says how many GB it needs.

1. Tell the Business that TecBase stops, and which time the data will have.
2. Log in to the server.
3. Make a backup of the data as it is now. With it you can go back:

   ```bash
   sudo tecbase backup
   ```

4. List the backups:

   ```bash
   sudo ls -lh /var/backups/tecbase /var/backups/tecbase/tecbase
   ```

5. Restore the one that you choose:

   ```bash
   sudo tecbase restore /var/backups/tecbase/<name>.dump.zip
   ```

6. Read the question. It shows the Business of the server, the Business of the backup, the time and the version (confirmed: deploy/tecbase.sh:742). With the line `WARNING: this is not a backup of <Business>.`, type `n`, and look for the right file.
7. Type `y` and press Enter.
8. Wait for the line `Restored <file>: TecBase answers at https://<domain>` (confirmed: deploy/tecbase.sh:782).
9. Log in, or ask the Business to log in. The newest records are from before the time of the backup.
10. Tell the Business the time of its data. Its users type in again each change after that time.

When the restore fails, the data from before it comes back by itself, and the last line says so (confirmed: deploy/tecbase.sh:663). After a power loss, see [After a stop or a power loss](update-a-business.md#after-a-stop-or-a-power-loss).

### When the restore refuses a file

Each of these lines ends with `Nothing changed.`

| The line | What to do |
|---|---|
| `There is no file ...` | Check the name |
| `... is not a whole TecBase backup, or Odoo's user cannot read it ...` | Run `sudo chmod 644 <file>` and try again. When the line stays, the file is broken: use another one |
| `This backup is from TecBase 1.0.1, newer than this server's ...` | Run the `tecbase update` command of the line, and restore again |
| `This restore needs 12 GB of free disk on /; ...` | Delete old backups of your own, or make the disk larger |

## Restore on a new server

Use these steps when the old server is lost, or when the Business moves.

1. [Set up the new server](set-up-a-business.md), with the same Business name. The setup installs the newest TecBase, and that reads each older backup: the restore updates the data (confirmed: deploy/tecbase.sh:771).
2. Copy the two files of the backup to the new server:

   ```bash
   scp <name>.dump.zip <name>.dump.zip.info root@<address of the new server>:/var/backups/tecbase/
   ```

   As a user with `sudo`, copy them to your home folder (`<user>@<address of the new server>:`). Then, on the new server, run `sudo mv <name>.dump.zip* /var/backups/tecbase/`.

3. On the new server, let TecBase read the file:

   ```bash
   sudo chmod 644 /var/backups/tecbase/<name>.dump.zip
   ```

4. Do the steps of [Restore a backup](#restore-a-backup), from step 5.
5. Log in with a login and a password of the old server. The first password of the new setup does not work after the restore.

**To go back to an older TecBase version**, use a new server too. Set it up with `--version <the old version>`, and restore a backup of that version there. A daily backup has no version beside it, so the command compares the versions of Odoo and of the modules in it (confirmed: deploy/tecbase.sh:729-735). Take one from before the update.

## Related pages

- [Update a Business](update-a-business.md)
- [Set up a Business](set-up-a-business.md)
