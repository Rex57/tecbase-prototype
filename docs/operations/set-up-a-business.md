# Set up a Business

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

Commit: e01972646adeacf01809946bb6b03097b97fda56

This guide is for the Host's operator. It sets up TecBase for one Business on its own server. At the end, the owner of the Business logs in over HTTPS. A Business is one client company of the Host, with its own Odoo data (confirmed: GLOSSARY.md:80-81).

**Where this guide was tested.** GitHub runs these commands on real Ubuntu servers, in each test run (confirmed: .github/workflows/test.yml:50). No server with a real domain has run them yet. That is the first point of the [go-live check list](#go-live-check-list).

## What you need

1. **A new server for this Business only.** It has Ubuntu 24.04 or 26.04, at least 15 GB of free disk and a public IP address (confirmed: deploy/tecbase.sh:161, 7). We advise a disk of 40 GB, because the data and its 14 daily backups grow. Its processor is amd64, because the image is for amd64 (confirmed: deploy/release.sh:42). With less than about 4 GB of memory, the setup adds a swap file of 2 GB (confirmed: deploy/tecbase.sh:10).
2. **A way to log in to the server**, as root or as a user with `sudo`.
3. **A domain name** for this Business, such as `erp.example.com`, and access to its DNS records.
4. **The registry token.** See [Make the registry token](#make-the-registry-token).
5. **The details of the Business:** its name, the owner's full name, the owner's email address, and a logo file (PNG or JPG) when there is one.

A second Business needs a second server.

## Make the registry token

The TecBase image is private. A server needs a token to get it. The owner of TecBase makes the token on GitHub, with the account `Rex57`, because the setup logs in with that name (confirmed: deploy/tecbase.sh:376).

1. Open GitHub and log in as `Rex57`.
2. Open **Settings**, then **Developer settings**, then **Personal access tokens**, then **Tokens (classic)**. The registry does not take the other kind of token.
3. Click **Generate new token (classic)**.
4. Write the name of the Business in **Note**.
5. Choose the end date in **Expiration**. Write that date in your calendar.
6. Tick only **read:packages**. With this token a server can read the image, and can change nothing.
7. Click **Generate token**.
8. Copy the token into the Host's password store. GitHub shows it once.

Make one token for each server. Then you can delete one token and the other servers go on. These steps are GitHub's own pages (not confirmed: no test of TecBase opens them).

When the token ends, TecBase goes on, but `tecbase update` cannot get a new image. Make a new token and [run the setup again](#run-the-setup-again).

## Choose how the internet reaches the server

| Your case | Choose | What you do |
|---|---|---|
| The domain points at the server itself | `public` | The server gets its own HTTPS certificate from Let's Encrypt, and renews it |
| A DNS proxy (the orange cloud of Cloudflare), another proxy or a tunnel is in front of the server | `proxy` | The proxy or the tunnel gives the HTTPS. The server has no certificate |

### Public mode

1. Open the DNS page of the domain.
2. Add an `A` record: the name is the domain of the Business, the value is the public IP address of the server.
3. With Cloudflare, set the record to **DNS only** (a grey cloud). With the orange cloud, the domain points at Cloudflare and the check of the setup stops.
4. Open ports 80 and 443 in the firewall of the server's provider. Open no other port to everyone.

The setup asks `api.ipify.org` for the server's own public address, and compares it with the DNS record (confirmed: deploy/tecbase.sh:200).

### Proxy mode

1. Point the proxy or the tunnel at port 80 of the server, with plain HTTP.
2. Let the proxy send the header `X-Forwarded-Proto: https`. Without it, Odoo makes links that start with `http` (confirmed: .github/workflows/test.yml:147).
3. In the firewall of the server's provider, let **only the proxy** reach port 80. TecBase trusts each address that the proxy names, so another computer that reaches port 80 can pretend to be any visitor (confirmed: deploy/tecbase.sh:246).
4. Close port 443 in that firewall.

Use the firewall of the provider, not Ubuntu's own firewall (`ufw`). Docker opens its ports past `ufw` (inferred: Docker's documentation on published ports).

## Set up the Business

1. Log in to the server.
2. Paste this line and press Enter:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/Rex57/tecbase-prototype/main/deploy/install.sh | sudo bash
   ```

   It puts the `tecbase` command on the server and starts the setup (confirmed: deploy/install.sh:12-14, deploy/install.sh:16).
3. Answer the questions, one at a time (confirmed: deploy/tecbase.sh:317):

   | Question | Your answer |
   |---|---|
   | `Business name (it shows on the login page and on invoices):` | The name of the Business |
   | `Owner's full name:` | The name of the owner |
   | `Owner's email (the owner logs in with it):` | The email address of the owner |
   | `Domain of this Business, such as erp.example.com:` | The domain, without `https://`. For a domain in the letters of another language, its form that starts with `xn--` |
   | `Choose 1 or 2:` | `1` for public mode, `2` for proxy mode |
   | `Logo file, PNG or JPG (press Enter for none):` | The path of the logo file on the server, or Enter |
   | `Add demo data? Only for a trial, never for a real Business [y/N]:` | Enter, for a real Business |
   | `Registry token (it does not show as you type):` | The token |

4. Read the summary. Type `y` after `Set up now? [y/N]` and press Enter. Any other answer changes nothing.
5. Wait for the last lines (confirmed: deploy/tecbase.sh:435):

   ```text
   TecBase 1.0.0 is ready: https://erp.example.com (public mode)
   Owner login: owner@example.com
   First password (shown once; change it after the first login): ...
   ```

6. Copy the login and the first password into the Host's password store. The password does not show again.
7. Check the server:

   ```bash
   sudo tecbase status
   ```

   Each line starts with `ok` or `warning`. On a new server, two warnings are normal: `no backup yet` and `no outgoing email server` (confirmed: .github/workflows/test.yml:169, .github/workflows/test.yml:171).

### When the setup stops

The setup checks the server before its first question, and the domain before it asks for the token. Each stop says in one line what to repair:

| The line | What to do |
|---|---|
| `TecBase needs Ubuntu 24.04 or 26.04; ...` | Use a server with one of these systems |
| `TecBase needs 15 GB of free disk on /; ...` | Use a larger disk |
| `Port 80 is in use by ...` | Stop the program that the line names. When `ss` names no program, the line says so |
| `<domain> does not point at this server. Add this DNS record, ...` | Add the `A` record that the line shows. Wait a few minutes |
| `Cannot find this server's public address ...` | Check the internet access of the server |
| `... is not a domain such as erp.example.com: ...` | Write only the name, such as `erp.example.com` |
| `The registry refused the token.` | Type the token again. The setup asks three times more. When it ended, [make a new one](#make-the-registry-token) |
| `Cannot log in to the registry: ...` or `Cannot get the image ...` | The end of the line is the cause, such as no internet access, or a token without **read:packages** (`denied`) |
| `Setup stopped (the log: /var/log/tecbase.log). ...` | Read the end of that file |

Then start the setup again:

```bash
sudo tecbase setup
```

### Run the setup again

You can run `sudo tecbase setup` again at any time. TecBase stops for a few minutes.

- It keeps the data, the passwords and the version (confirmed: .github/workflows/test.yml:105).
- It asks all questions again. When an answer differs from the last setup, it asks before it overwrites a file: `... changed since the last setup. Overwrite it (the old one goes to ....bak)? [y/N]` (confirmed: deploy/tecbase.sh:125).
- It sets the Business name, the owner's name and the logo again.
- It does **not** change the login of the owner, and adds no demo data: these two go only into a new database (confirmed: deploy/tecbase.sh:412). The owner changes the login in TecBase.
- It does not change the version. For that, see [Update a Business](update-a-business.md) (confirmed: deploy/tecbase.sh:355).

### Give the answers as options

A script with no terminal gives each answer as an option (confirmed: deploy/tecbase.sh:12):

```bash
sudo tecbase setup --name "<Business name>" --owner-name "<name>" --owner-email <email> --domain <domain> --mode public --token-file <file>
```

Add `--logo <file>` for a logo. Add `--demo` only for a trial. Add `--version <x.y.z>` only on a new server, for another version than the newest.

## What is on the server

- `/opt/tecbase/`: the settings, the passwords and the Docker files, for root only (confirmed: deploy/tecbase.sh:217).
- `/var/backups/tecbase/`: the backups. See [Restore a backup](restore-a-backup.md).
- `/var/log/tecbase.log`: what each command did, with no password in it.
- The token: in Docker's own file in root's home folder.
- Three containers: PostgreSQL 17, TecBase and Caddy. Only Caddy has open ports, 80 and 443 (confirmed: deploy/tecbase.sh:279). Odoo's database pages are off (confirmed: deploy/tecbase.sh:229).

The `tecbase` module then does this in the new database:

- It installs the Base apps (confirmed: addons/tecbase/__manifest__.py:8-36) (confirmed: test TestTecbase.test_base_modules_installed).
- It installs the Kitchen Display. The app shows only while a till is a bar or restaurant (confirmed: addons/tecbase/__manifest__.py:34) (confirmed: test TestKitchenApp.test_till_set_to_restaurant_and_back).
- It removes Odoo's online services and the module upload (confirmed: addons/tecbase/__init__.py:4-13, 20-23) (confirmed: test TestTecbase.test_online_services_removed).
- It switches off the update ping to odoo.com (confirmed: addons/tecbase/data/tecbase_data.xml:3-6) (confirmed: test TestTecbase.test_update_ping_off).
- It hides the Apps menu: only the Host installs modules (confirmed: addons/tecbase/data/tecbase_data.xml:7-10). See [Install a module](install-a-module.md).
- It makes the daily backup, kept 14 days (confirmed: addons/tecbase/data/tecbase_data.xml:47-52) (confirmed: test TestDailyBackup.test_backup_record_and_job).
- It installs the pop-up forms module (confirmed: addons/tecbase/__init__.py:24-25) (confirmed: test TestTecbase.test_popup_module_installed_by_hook).
- It sets customer accounts on the portal to "On invitation" (confirmed: addons/tecbase/data/tecbase_data.xml:41-42).

## First login

Give the login and the first password to the owner of the Business on a safe way, such as a shared entry of a password manager. Do not send them by email. The owner does these steps:

1. Open `https://<domain>`.
2. Log in with the email address and the first password.
3. Open **Profile** in the user menu (confirmed: addons/tecbase/static/tests/tours/profile_tour.js:106).
4. Change the password with the **Change password** button (confirmed: addons/tecbase/static/tests/tours/profile_tour.js:129-133) (confirmed: test TestProfile.test_security).
5. Switch on two-factor authentication on the same page (confirmed: addons/tecbase/static/tests/tours/profile_tour.js:108-116) (confirmed: test TestProfile.test_security).
6. Check the company name and the logo in **Settings**.
7. Switch off each app that the Business does not use, in **Settings** under **TecBase apps**. This hides the app and deletes no data (confirmed: addons/tecbase/views/res_config_settings_views.xml:9-19) (confirmed: test TestAppSwitches.test_pos_off_and_on) (confirmed: test TestAppSwitchKeepsData.test_order_still_opens).
8. For a bar or restaurant, do the steps of [Set up and use the Kitchen Display](set-up-the-kitchen-display.md).
9. Invite the users in **Settings**. The invitation is an email, so [set up the email](set-up-email.md) first.

## Go-live check list

GitHub's servers prove the commands. They have no real domain and no real customer. Do these checks on the real server, before the Business uses TecBase.

| Proved on GitHub, in each run | Proved only on a real server |
|---|---|
| The one line, the setup, a stop and a second setup | The question for the domain, against real DNS records |
| HTTPS with a test certificate; proxy mode with the header of a proxy | A real certificate from Let's Encrypt; a real proxy |
| An image that GitHub built on the same machine | The image from the private registry, with the Host's own token |
| A command that is killed, and a restart of Docker | A reboot and a power cut |
| Backup, restore, update, install, and failures of each | A backup larger than 2 GB |
| The line of `tecbase status` for email | A real email |

- [ ] **The domain and HTTPS.** `https://<domain>` opens with no warning of the browser. `http://<domain>` goes to `https://`.
- [ ] **The status.** `sudo tecbase status` shows `ok` for Version, Odoo, Address, Certificate and Disk.
- [ ] **A reboot.** Run `sudo reboot`. Wait five minutes. The login page opens again, with no command.
- [ ] **A power cut**, on the first real server only: switch the server off in the provider's panel while no user works. Switch it on. The login page opens again.
- [ ] **The email.** Do each step of [Set up the email](set-up-email.md), and receive a test email.
- [ ] **A backup and a restore.** Run `sudo tecbase backup`, then [restore it](restore-a-backup.md), before the Business puts its data in.
- [ ] **The daily backup is on.** In **Settings**, under **Backup**, **Daily backup** is on (confirmed: addons/tecbase/views/res_config_settings_views.xml:22-26) (confirmed: test TestDailyBackup.test_settings_switch). After the first night, `sudo tecbase status` shows `ok` for Backup.
- [ ] **A copy of the backups on another machine.** See [Keep a copy on another machine](restore-a-backup.md#keep-a-copy-on-another-machine).
- [ ] **No demo data.** The list of contacts shows no person that the Business does not know.
- [ ] **The kitchen, for a bar or restaurant.** Press **Order** at the real till. The ticket shows on the real screen in the kitchen, with its sound, and a kitchen printer prints it when there is one (not confirmed: the tests use a browser, and no real screen, sound or printer).
- [ ] **The Business knows when MyInvois comes.** This version does not send e-invoices to the MyInvois production system (not confirmed: plan only, docs/design/v1.0.2-backlog.md:22-30).
- [ ] **The contract says who sees the data.** The Host's staff can see the data of the Business. Malaysia's Personal Data Protection Act 2010 asks for this line (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:226).

## Data that leaves the server

- The server asks `api.ipify.org` for its own address, in public mode, at each setup. The other side sees only the address.
- Let's Encrypt gets the domain and the owner's email address, in public mode (confirmed: deploy/tecbase.sh:235).
- E-invoices go to LHDN MyInvois through Odoo S.A.'s proxy (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:227).
- Emails go through the email service of the Business.
- No update ping and no online service of Odoo sends data to odoo.com (confirmed: addons/tecbase/data/tecbase_data.xml:3-6) (confirmed: addons/tecbase/__init__.py:4-13).
- The backups stay on the server until you copy them.

## Related pages

- [Set up the email](set-up-email.md)
- [Update a Business](update-a-business.md)
- [Restore a backup](restore-a-backup.md)
- [Install a module](install-a-module.md)
- [Environments](environments.md)
