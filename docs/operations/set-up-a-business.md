# Set up a Business

> Status: draft · Owner: Rex57 · Reviewed: 2026-12-18

Commit: 1854b79f951abe98551cead01cce2fbe85906302

This runbook is for the Host's operator. It sets up TecBase for one real Business on its own VM. It ends with the checks before the Business goes live. A Business is one client company of the Host, with its own Odoo data (confirmed: GLOSSARY.md:62-63).

**Draft.** The deploy commands do not exist yet: the repo has no `deploy/` folder at this commit (inferred: `git ls-tree HEAD deploy` lists no file). Run 10 builds them and tests this page on a test VM (not confirmed: plan only, docs/design/2026-12-08-tecbase-base-run-plan.md:106-111). Each step marked **(planned: run 10)** waits for run 10. Run 10 also sets the final names of the command options, folders and services.

## Rules for a Business VM

- Put no demo data on a Business VM: never add the `--demo` option to the setup (planned: run 10) (not confirmed: design only, docs/design/2026-12-08-tecbase-base-design.md:118, 122).
- Use no development account and no demo login on a Business VM. The login in the README is for a developer's own Mac only (not confirmed: README.md:20).
- Each password comes from the setup output. This page and the repo hold no password (not confirmed: the setup makes random passwords, docs/design/2026-12-08-tecbase-base-design.md:121-123).
- No real Business goes live on plain HTTP: without HTTPS, passwords travel in clear text (not confirmed: owner decision of 2026-12-18; the risk is in docs/design/2026-12-08-tecbase-base-design.md:204).

## What the Host needs

- **A fresh Ubuntu LTS VM** for this Business only, with a public IP address and root access. Each Business has its own VM and its own database (not confirmed: design only, docs/design/2026-12-08-tecbase-base-design.md:8, 118). Run 10 measures the size that the VM needs (planned: run 10).
- **A domain name** for the Business, and access to its DNS records. Run 10 adds the domain name and an automatic certificate for HTTPS (planned: run 10) (not confirmed: owner decision of 2026-12-18; the design still lists HTTPS as a non-goal at docs/design/2026-12-08-tecbase-base-design.md:51).
- **The Host's read-only GitHub token.** It downloads the setup script and pulls the TecBase image (planned: run 10) (not confirmed: design only, docs/design/2026-12-08-tecbase-base-design.md:118-119). Run 10 finds the token type that can do both (not confirmed: open question at docs/design/2026-12-08-tecbase-base-design.md:260).
- **The Business's details:** its name, the email address of its first admin, and its logo file, which is optional (planned: run 10) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:118, 122 and docs/design/2026-12-08-tecbase-base-run-plan.md:112).
- **The Business's own outgoing email service:** its server name, port, user name and password. The go-live checklist needs it (not confirmed: owner decision of 2026-12-18).

## What the setup does

`tecbase setup` does these steps (planned: run 10) (not confirmed: design only, docs/design/2026-12-08-tecbase-base-design.md:118-123):

1. It installs Docker when the VM has none.
2. It logs in to the Host's GitHub container registry with the read-only token.
3. It writes the files of `/opt/tecbase/`, for root only: the compose file, the Odoo config file and random database passwords. The compose file runs PostgreSQL 17 and the TecBase image, with restart always and log rotation.
4. It makes the database for Malaysia, with the first admin, and installs the `tecbase` module.
5. It sets the company name, starts Odoo, checks `/web/health`, and prints the address, the admin login and the admin password once.
6. It gets the HTTPS certificate for the domain (planned: run 10).

The Odoo config file closes the database to the outside (not confirmed: design only, docs/design/2026-12-08-tecbase-base-design.md:121, 218):

- `list_db = False` and `dbfilter`: the database manager pages are off, and Odoo serves only this database.
- The master password is random for each VM.
- PostgreSQL is not open to the network.

The `tecbase` module does these steps when the setup installs it. This part is in the code at this commit:

- It installs the Base apps through its depends list (confirmed: addons/tecbase/__manifest__.py:8-35) (confirmed: test TestTecbase.test_base_modules_installed).
- It removes Odoo's online services and the module upload: `partner_autocomplete`, `crm_iap_enrich`, `crm_iap_mine`, `iap_crm`, `web_unsplash`, `mysubscription` and `base_import_module` (confirmed: addons/tecbase/__init__.py:4-13, 20-23) (confirmed: test TestTecbase.test_online_services_removed).
- It keeps `account_edi_proxy_client`, the client of Odoo's e-invoice proxy (confirmed: addons/tecbase/tests/test_tecbase.py:16) (confirmed: test TestTecbase.test_online_services_removed).
- It switches off the update ping to odoo.com, which sends the database ID and the user counts (confirmed: addons/tecbase/data/tecbase_data.xml:3-6) (confirmed: test TestTecbase.test_update_ping_off).
- It hides the Apps menu, because only the Host installs modules (confirmed: addons/tecbase/data/tecbase_data.xml:7-10). See [Install a module](install-a-module.md).
- It makes the daily backup, kept 14 days (confirmed: addons/tecbase/data/tecbase_data.xml:47-52) (confirmed: test TestDailyBackup.test_backup_record_and_job). See [Restore a backup](restore-a-backup.md).
- It installs the pop-up forms module, `tecbase_form_dialog` (confirmed: addons/tecbase/__init__.py:24-25) (confirmed: test TestTecbase.test_popup_module_installed_by_hook).
- It sets customer accounts on the portal to "On invitation" (confirmed: addons/tecbase/data/tecbase_data.xml:41-42).

## Set up the Business

1. Add a DNS `A` record that points the domain to the public IP address of the VM (planned: run 10).
2. Open ports 443 and 80 in the firewall of the VM, and no other port (planned: run 10). HTTPS uses port 443, and an automatic certificate usually checks the domain on port 80 (inferred: how automatic certificates work; run 10 sets the ports). PostgreSQL stays closed (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:218).
3. Log in to the VM as root, with the Host's own SSH access.
4. Read the Host's read-only GitHub token into the shell. Paste the token and press Enter: the screen does not show it.

   ```bash
   read -rs GITHUB_TOKEN
   ```

   The token does not go into the shell history (inferred: `read -s` takes the input without an echo, and the token is not on the command line).
5. Download the `tecbase` command (planned: run 10). Run 10 gives the script address.

   ```bash
   curl -fsSL -H "Authorization: Bearer $GITHUB_TOKEN" -o /usr/local/bin/tecbase "<script address>" && chmod 700 /usr/local/bin/tecbase
   ```

6. Set up the Business (planned: run 10). Leave out `--logo` when the Business has no logo file. Never add `--demo`.

   ```bash
   GITHUB_TOKEN="$GITHUB_TOKEN" tecbase setup "<Business name>" --domain <domain> --admin-email <admin email> --logo <logo file>
   ```

7. Copy the admin login and the admin password from the output into the Host's password store. The setup shows the password once only (planned: run 10) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:123).
8. Remove the token from the shell:

   ```bash
   unset GITHUB_TOKEN
   ```

9. Check that Odoo answers over HTTPS (planned: run 10):

   ```bash
   curl -fsS https://<domain>/web/health
   ```

   Exit code 0 means that Odoo answers (inferred: `curl -f` exits with an error on an HTTP error status). `/web/health` is Odoo's own route, and the development start script uses it too (confirmed: dev/start.sh:93-95).

## First login

The Host gives the admin login and the admin password to the Business owner. Use a safe channel, for example a shared entry in a password manager, not a plain email (inferred: this password opens all data of the Business). The Host has no web login on a Business VM (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:192). The Business owner does these steps:

1. Open `https://<domain>/web/login` (planned: run 10). The login page shows the Business's name and the TecBase version (confirmed: test TestLoginPage.test_brand_panel_and_form) (confirmed: test TestLoginPage.test_version_in_footer).
2. Log in with the admin login and the admin password from the setup output.
3. Open **Profile** in the user menu (confirmed: addons/tecbase/static/tests/tours/profile_tour.js:106).
4. Change the password with the **Change password** button (confirmed: addons/tecbase/static/tests/tours/profile_tour.js:129-133) (confirmed: test TestProfile.test_security).
5. Switch on two-factor authentication on the same page (confirmed: addons/tecbase/static/tests/tours/profile_tour.js:108-116) (confirmed: test TestProfile.test_security).
6. Check the company name and the logo in **Settings**. The setup sets them (planned: run 10) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:123 and docs/design/2026-12-08-tecbase-base-run-plan.md:112).
7. Switch off each app that the Business does not use, in **Settings** under **TecBase apps**. Off hides the app's menus and its Apps home tile for every user, and deletes no data (confirmed: addons/tecbase/views/res_config_settings_views.xml:9-19) (confirmed: test TestAppSwitches.test_pos_off_and_on) (confirmed: test TestAppSwitchKeepsData.test_order_still_opens).
8. Switch on restaurant mode in the settings of the till, when the Business runs a restaurant. The `pos_restaurant` module is installed (confirmed: addons/tecbase/__manifest__.py:12). Restaurant mode is Odoo's own setting (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:101).
9. Invite the users of the Business in **Settings**. The Business admin manages the users after this (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:215).

## Go-live checklist

Do each check before a real Business uses TecBase. The owner set this list on 2026-12-18 (not confirmed: an owner decision, not yet in the code or the design).

- [ ] **HTTPS works.** `https://<domain>` opens with a valid certificate, and `http://<domain>` sends the browser to `https://` (planned: run 10). Until run 10 adds HTTPS, no real Business goes live (not confirmed: owner decision of 2026-12-18).
- [ ] **The daily backup is on.** In **Settings**, under **Backup**, **Daily backup** is on (confirmed: addons/tecbase/views/res_config_settings_views.xml:22-26) (confirmed: test TestDailyBackup.test_settings_switch). After the first night, the backup folder on the VM holds a `.dump.zip` file (planned: run 10). See [Restore a backup](restore-a-backup.md).
- [ ] **The Business knows that the backups stay only on the VM.** A lost VM loses its backups too. A copy outside the VM is later work, and the owner accepts this risk (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:203).
- [ ] **The Business knows when MyInvois production comes.** This version does not send e-invoices to the MyInvois production system. MyInvois production comes in run 9b of the v1.0.1 cycle (not confirmed: plan only, docs/design/v1.0.1-backlog.md:20-28).
- [ ] **The Business's own outgoing email service is set up.** Enter its server in Odoo's email server settings, and send a test email. The Settings page says: "Using your own email server is required to send/receive emails." (confirmed: addons/tecbase/views/odoo_texts.xml:108-109). The design named the Host's email service, but the owner chose the Business's own service on 2026-12-18 (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:227 is older than that decision).
- [ ] **The contract says who sees the data.** The Host's contract with the Business says that the Host's staff can see its data as operator. Malaysia's Personal Data Protection Act 2010 asks for this (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:226).

## Data that leaves the VM

- E-invoices go to LHDN MyInvois through Odoo S.A.'s proxy (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:227). MyInvois production comes in v1.0.1 (not confirmed: docs/design/v1.0.1-backlog.md:20-22).
- Emails go through the Business's own outgoing email service (not confirmed: owner decision of 2026-12-18).
- No update ping and no Odoo online service send data to odoo.com (confirmed: addons/tecbase/data/tecbase_data.xml:3-6) (confirmed: addons/tecbase/__init__.py:4-13).
- The backups stay on the VM (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:203).

## Related pages

- [Update a Business](update-a-business.md)
- [Restore a backup](restore-a-backup.md)
- [Install a module](install-a-module.md)
- [Environments](environments.md)
