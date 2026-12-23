# Update a Business

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

Commit: e01972646adeacf01809946bb6b03097b97fda56

This guide is for the Host's operator. It updates one Business to a new TecBase version. It also says what to do after any command that stopped.

GitHub runs these commands on real Ubuntu servers, in each test run, with good and with broken versions (confirmed: .github/workflows/test.yml:413). These runs use no real registry. A try by hand did it one time, with the released 1.0.1: see [The update from 1.0.0 to 1.0.1](#the-update-from-100-to-101).

## Before you update

- **TecBase is down during the update.** On GitHub's test server, with almost no data, it was down for about 90 seconds (not confirmed: one run, on 2026-12-18; each run prints its own number, .github/workflows/test.yml:480). The time grows with the data: the update makes a backup, loads it as a second copy and updates that copy. A version that does not answer keeps TecBase down longer. The command checks the new version two times, and goes back when a check fails. Each check waits about 3 minutes, or about 5 when the login page hangs (confirmed: deploy/tecbase.sh:11, 463-468, 840-849). Choose a quiet time, and tell the Business.
- **The free disk.** An update needs 5 GB for the new image (confirmed: deploy/tecbase.sh:857). It also needs 4 times the size of the data, plus 1 GB (confirmed: deploy/tecbase.sh:799, deploy/tecbase.sh:693). The command checks both before it stops TecBase. When one is too small, it says how many GB it needs, and changes nothing.
- **A version goes only up.** The command refuses an older version, because the older TecBase cannot read the newer data (confirmed: deploy/tecbase.sh:911). The way back to an older version is a backup of that time. See [Restore a backup](restore-a-backup.md#restore-on-a-new-server).
- **Update one Business first.** Wait a day, and then update the others.

## Update

1. Log in to the server.
2. Look at the state:

   ```bash
   sudo tecbase status
   ```

   The line `Odoo` must say `answers`. When it does not, see [When TecBase does not answer before the update](#when-tecbase-does-not-answer-before-the-update). The line `Version` shows the version that runs now.
3. Update to the newest version:

   ```bash
   sudo tecbase update
   ```

4. Read the question, for example `Update from 1.0.0 to 1.0.1? [y/N]`. Type `y` and press Enter.

   For a version that you choose, write it in the command: `sudo tecbase update 1.0.1`. Then the command asks no question.
5. Wait for the line `Updated from TecBase 1.0.0 to 1.0.1: it answers at https://<domain>` (confirmed: deploy/tecbase.sh:877).
6. Open the login page. It shows the new version at the bottom (confirmed: test TestLoginPage.test_version_in_footer).
7. Ask the Business to open its main apps, such as Sales, Point of Sale and Invoicing.

When the server has the newest version already, the command says `This server already runs TecBase 1.0.1, the newest release. Nothing changed.`

### The tecbase command gets newer too

`tecbase update` does both: it updates TecBase and the `tecbase` command. Then it also prints `The tecbase command is now that of TecBase 1.0.1 too.` (confirmed: deploy/tecbase.sh:888, .github/workflows/test.yml:482).

When the command on a server is broken, or a line says `The tecbase command stays as it was`, put the newest one there:

```bash
curl -fsSL https://raw.githubusercontent.com/Rex57/tecbase-prototype/main/deploy/install.sh | sudo bash
```

This line also starts the setup. At its first question, press Ctrl-C: the command is there already, and nothing else changed (confirmed: deploy/install.sh:14).

### What the update does

1. It gets the new image and checks the free disk. It also gets the newest Caddy 2, the program that takes the visits from the internet. TecBase still works.
2. It stops TecBase and makes a backup.
3. It loads the backup as a second copy, and updates each module in that copy (confirmed: deploy/tecbase.sh:874). It also installs each new module that `tecbase` needs in the new version (inferred: read in Odoo 20's source, which is not in this repo).
4. It starts the new version with the copy, where no visitor can reach it, and opens the login page.
5. It puts the copy in place of the old data, and starts TecBase.
6. It removes the old data, and each image that is older than the version before this one (confirmed: deploy/tecbase.sh:893).

So the old data does not change until the new version works (confirmed: deploy/tecbase.sh:785).

### What an update keeps

- The apps that the Business switched off stay off (confirmed: addons/tecbase/models/res_config_settings.py:89-90).
- The **Daily backup** switch and its number of days stay (inferred: `noupdate` in oca/auto_backup/data/ir_cron.xml:2 and addons/tecbase/data/tecbase_data.xml:40, 47-52).
- The backup that the update made stays in `/var/backups/tecbase/` until you delete it.
- The stations of the Kitchen Display stay as the manager set them (inferred: `noupdate` in addons/tecbase_kitchen/data/kitchen_stations.xml:4).

### The update from 1.0.0 to 1.0.1

This update brings the Kitchen Display by itself: `tecbase` needs its module (confirmed: addons/tecbase/__manifest__.py:34). Do not run `tecbase install` for it.

- A Business with a bar or restaurant till gets the new app **Kitchen Display** on its Apps home. Each other Business sees no new app (confirmed: addons/tecbase_kitchen/models/ir_ui_menu.py:19-28) (confirmed: test TestKitchenApp.test_after_a_module_update).
- A bar or restaurant till now shows **Order** with no printer too (confirmed: addons/tecbase_kitchen/models/pos_config.py:19-26) (confirmed: test TestKitchen1440.test_order_of_the_till). Tell the Business before the update.
- After the update, do the steps of [Set up and use the Kitchen Display](set-up-the-kitchen-display.md#set-the-stations), from the categories of the products on.

A try on a GitHub server did this exact update on 2026-12-23, from the real 1.0.0, with a restaurant till, an open register and an open order: the Kitchen Display opened for the cashier, and a daily backup of 1.0.0 also came back on 1.0.1 (not confirmed: a try by hand, run 51131794695, no test of each release repeats it). After the release, a second try took both images from the private registry, with GitHub's own token: `tecbase update` took 107 seconds, and a new server got 1.0.1 (not confirmed: a try by hand, run 51207640052). It had almost no data, so [update one Business first](#before-you-update).

## When an update does not start

Each of these lines ends with `Nothing changed.` TecBase goes on as before.

| The line | What to do |
|---|---|
| `Cannot get the image ...: ... denied.` or `... unauthorized.` | The registry token ended or was deleted. [Make a new one](set-up-a-business.md#make-the-registry-token). Then [run the setup again](set-up-a-business.md#run-the-setup-again): it asks for the token |
| `Cannot get the image ...: ... not found.` or `... manifest unknown.` | There is no such version. Check the number, or run `sudo tecbase update` for the newest one |
| `Cannot get the image ...`, with another end | The end of the line is the cause, such as no internet access or a full disk. Repair it, and try again |
| `This server has no right image ...` | The image is not a release of TecBase. Tell the developers |
| `An update needs ... GB of free disk on /; ...` or `This update needs ... GB ...` | Delete old backups of your own ([Make a backup](restore-a-backup.md#make-a-backup), step 4), or make the disk larger |
| `TecBase does not answer now: see tecbase logs. ...` | See the next part |

The line `Cannot get a newer Caddy ...` is no failure: the update goes on.

### When TecBase does not answer before the update

1. Run `sudo tecbase status`. When it has a line `Update`, `Install` or `Restore`, do [After a stop or a power loss](#after-a-stop-or-a-power-loss) first.
2. Read the cause:

   ```bash
   sudo tecbase logs --lines 200
   ```

3. Send these lines to the developers. When they say that a new version repairs it, run `sudo tecbase update` at a terminal.
4. Type `y` after `TecBase does not answer now. Update anyway? [y/N]`. The update goes on as always.

When this update fails too, the same data and the same version come back. TecBase then still does not answer, and the line says so. `tecbase install` does not start on such a server.

## When an update fails

You do nothing. The command brings the old version and the old data back by itself (confirmed: .github/workflows/test.yml:494). It prints the cause, and then this line:

```text
Update stopped (the log: /var/log/tecbase.log). The data from before the update is back and TecBase answers. It is exactly the data of the moment it stopped, with TecBase 1.0.0. To try again: tecbase update 1.0.1
```

1. Check that the Business can log in.
2. Send the end of `/var/log/tecbase.log` to the developers:

   ```bash
   sudo tail -100 /var/log/tecbase.log
   ```

3. Do not try again before they answer.

## After a stop or a power loss

A lost connection or Ctrl-C does no harm: the command puts the old data back, and says so. After a power loss, a command cannot do that. Then **TecBase can stay down until you run one command**. This part is for `tecbase update`, `tecbase install` and `tecbase restore`.

1. Log in to the server.
2. Ask for the state:

   ```bash
   sudo tecbase status
   ```

3. Find the line `Update`, `Install` or `Restore`. With no such line, nothing was cut: stop here.
4. Do what the line says:

   | The line says | Run | What you get |
   |---|---|---|
   | `... run tecbase backup (it starts TecBase and saves the data)` | `sudo tecbase backup` | TecBase starts. After a cut update or install, it goes on with the data from before, or with the new data when that was in place already (confirmed: .github/workflows/test.yml:505) |
   | `... to finish it, run tecbase restore <file>` | `sudo tecbase restore <file>` | The restore starts again and finishes (confirmed: .github/workflows/test.yml:328) |
   | `... the data in use is whole` | Nothing | TecBase works |

5. Read the line that the command prints about the data. For example: `An earlier update was cut. TecBase answers, and the data in use is whole: it is the data from before the update, with TecBase 1.0.0.`
6. Run the update or the install again. After a cut update, do it also when the new data is in place already: `sudo tecbase update` then puts the `tecbase` command of the new version in place (confirmed: deploy/tecbase.sh:904-910, .github/workflows/test.yml:526-530). Do this before you restore a backup, because the command of 1.0.0 does not compare a daily backup with the modules of 1.0.1 (inferred: deploy/tecbase.sh:547 of the tag v1.0.0).

**When the new version does not start.** After a cut update or install, `sudo tecbase backup` can ask this:

```text
TecBase 1.0.1 does not answer. Go back to TecBase 1.0.0 and the data of 2026-12-18 15:24 UTC? Every change after that is lost. [y/N]
```

- Type `y` when nobody worked in TecBase after that time. TecBase then works with the old version and its data.
- Type `n` when people worked after that time. Nothing changes. Send the log to the developers. You can run the command again, and it asks again.

Other lines that you can see:

| The line | What it means | What to do |
|---|---|---|
| `A restore was cut. Finish it first: tecbase restore <file>` | The data is half in place. No other command works on it | Run the command of the line |
| `... TecBase does not answer: see tecbase logs. ... run tecbase backup ...` | The data is safe, but TecBase did not start | Run `sudo tecbase backup`. When it does not help, send the log to the developers |
| `... To finish the restore, run: tecbase restore <file>` | The way back stopped in the middle | Run the command of the line |
| `tecbase update is running: wait until it ends, then try again. Nothing changed.` | Another command works on this server | Wait |
| `Docker does not run: see sudo systemctl status docker. Nothing changed.` | Docker is down | Run `sudo systemctl start docker`, and try again |

Do not remove a file of `/opt/tecbase/` by hand: the commands read there what was cut.

## Health check

1. Run `sudo tecbase status`. It shows the version, whether Odoo answers, the certificate, the last backup, the disk and the email server (confirmed: deploy/tecbase.sh:480).
2. When Odoo does not answer, read its last lines:

   ```bash
   sudo tecbase logs --lines 200
   ```

TecBase sends no alarm when a server is down. Look at each Business after each change.

Do not update one app alone with `odoo -u <app>`, and do not use `odoo module upgrade`. The first puts the pages of that app back to Odoo's own pages. The second fails on a TecBase database (not confirmed: the traps in AGENTS.md).

## Related pages

- [Set up a Business](set-up-a-business.md)
- [Restore a backup](restore-a-backup.md)
- [Release a version](release-a-version.md)
- [Environments](environments.md)
