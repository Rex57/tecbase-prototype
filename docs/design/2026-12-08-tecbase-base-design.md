# TecBase Base v1: design

Status: approved. Owner: Rex57. Date: 2026-12-08. Commit: 46d7175.
IDs: serves REQ-1 to REQ-9 and KEEP-1 to KEEP-6, defined on this page (Goals, Keep rules); there is no separate requirements page. Shared with: none.

## Summary

- The Base is one container image: the official Odoo 20.0 Community image of a fixed date, plus three TecBase modules and one OCA module. Every Business gets its own VM with this image and its own PostgreSQL database.
- `tecbase` installs the whole product through its depends list and its install step. `tecbase_theme` gives every screen the prototype look in light and dark mode, removes the Odoo brand and adds the Apps home. `tecbase_form_dialog` opens every record form in a pop-up; `tecbase` installs it from its install step, so its uninstall leaves `tecbase` in place (run 4, D10).
- The Host sets up a new Business with one curl line on a fresh Ubuntu LTS VM, and updates it with one command.
- Main risks: an Odoo image update can break our web-client patches, and the pop-up patch can break a business flow.
- Tests: Odoo's own "click everywhere" test in light and dark mode, one Odoo tour per business flow, and a screenshot review against the prototype at desktop and phone width.

## Context and current state

- The repo has a glossary (`GLOSSARY.md`), research notes (`docs/research/`), an empty `addons/` folder and a `.gitignore`. It has no code yet.
- The UI prototype is a static HTML/JS app (ngtechsolutions/tecbase-crm-ui, branch `ui-update`). Its `ODOO-MAPPING.md` names the Odoo model, field and method behind each screen. A temporary, git-ignored clone is in `ui-reference/`.
- Odoo 20.0 Community (image `odoo:20.0-20261203`, amd64 and arm64) has every Base app. The screen inventory (`docs/research/2026-12-08-screen-inventory.md`) compares each prototype screen with Odoo. Most screens need styles only. These gaps need code:
  - Odoo has no Apps home: its apps are a drop-down list (`web.NavBar.AppsMenu`).
  - Odoo opens record forms on a full page, not in a pop-up.
  - The Odoo brand shows in the browser tab, the login page ("Powered by Odoo", `addons/web/views/webclient_templates.xml:129`), the portal (`web.brand_promotion`, line 101), emails, the user menu and the POS.
  - Odoo Community has no dark-mode switch. It already reads the `color_scheme` cookie (`addons/web/models/ir_http.py:74-78`) and has the `web.assets_web_dark` bundle.
  - The Enterprise Invoicing reports (profit and loss, balance sheet, aged receivables, bank reconciliation screen) are not in Community.
- Development runs on the Mac in Apple containers (`postgres:17` and `odoo:20.0`).

```mermaid
flowchart LR
  U[Browser or POS] --> O[TecBase image: Odoo 20 + TecBase modules]
  O --> P[(PostgreSQL)]
  O --> F[(Files and backups on the VM)]
  O --> M[Odoo S.A. MyInvois proxy] --> L[LHDN MyInvois]
  O --> E[Host email service]
```

Figure: one Business VM. Users reach Odoo with the TecBase modules; Odoo keeps data in PostgreSQL and files and backups on the VM; it sends e-invoices through Odoo S.A.'s proxy to MyInvois, and emails through the Host's email service.

## Goals and non-goals

- Goal: a local Odoo 20 Community in containers runs the Base apps, started by one script (REQ-1).
- Goal: every Base screen looks like the prototype (colours, font, logo, top bar, Apps home, pop-up forms), in light and dark mode (REQ-2).
- Goal: no visible Odoo brand in the web client, login page, portal, emails, POS, browser tab and web address (`/app/...`, run 4 D16); customer documents carry the Business's own brand (REQ-3).
- Goal: the screens work at desktop and phone width (REQ-4).
- Goal: the same image runs on the Mac and on every Business VM; one command sets up a new Business, one command updates it, and a daily backup runs on the VM (REQ-5).
- Goal: every function of the Base apps works. Every menu opens with no broken screen (light and dark, desktop and phone). These flows work end to end: lead → quotation → sales order → delivery → invoice → payment; purchase order → receipt → bill; POS open → sale → payment → close; expense → approval; an invoice sent to the MyInvois test system (REQ-6).
- Goal: a demo database with Odoo's demo data, for sales talks (REQ-7).
- Goal: ready for the AI modules: each one is its own module that depends on `tecbase` and can add its app to an Apps home group (REQ-8).
- Goal: a Business owner or admin hides a Base app the Business does not need, and shows it again, with no data lost (REQ-9).
- Non-goal: the Enterprise Invoicing reports, the document chains page, the small extras (Expenses "My reports", field names in developer mode, one message to many records). In since run 7, D23: the "Effect" column, the Owed and Sales this year columns and the Inventory per-day chart, because their data is in Odoo's database.
- Non-goal: Inbox and Broadcasts; Kitchen Display screen, Bookings, WhatsApp, Documents, VoIP; the AI pages (AI Manager, Playbook, Briefing, Approvals).
- Later (owner, run 2): a round help button at the bottom right of each page (the prototype's AI Manager chat button) that answers quick user-guide questions. It is its own module, not Odoo's bot chat, which the Base hides (decision D10 of run 2).
- Non-goal: Malay and Chinese UI texts; a web address with HTTPS per Business; a backup copy outside the VM; self sign-up, subscriptions and billing; TecBase sample data.

## Change ledger

By part:

| Kind | Part | What changes | Why | REQ / KEEP |
|---|---|---|---|---|
| add | `tecbase` module | the product's app list (depends), settings defaults, backup schedule, Odoo's update ping switched off, module installs for the Host only, the "TecBase apps" switches | one install gives the whole Base | REQ-1, REQ-5, REQ-7 |
| add | `tecbase_theme` module | colours, font, logo, top bar, user menu with the dark-mode switch, login page, emails, portal, POS look, no Odoo brand (also in the web address: `/app`), the Apps home | the prototype look | REQ-2, REQ-3, REQ-4, REQ-8 |
| add | `tecbase_form_dialog` module | record forms open in a pop-up | the prototype opens every record in a pop-up | REQ-2 |
| add | OCA `auto_backup` (unchanged copy) | daily backup on the VM, switched on and off by the Business admin | backups | REQ-5, KEEP-5 |
| add | TecBase image | `odoo:20.0-<date>` plus our modules and the OCA module | one image everywhere | REQ-5, KEEP-1 |
| add | Scripts | local start, release, Business setup and update | one-command setup and update | REQ-1, REQ-5, REQ-7 |
| keep | Odoo 20.0 Community | stays as it is | Odoo updates and docs stay valid | KEEP-1, KEEP-3 |

By file:

| Kind | File | Change | Reason | REQ / KEEP |
|---|---|---|---|---|
| add | `addons/tecbase/` | manifest with the depends list; settings data; post-install hook; the "TecBase apps" switches; the module-install block | the product | REQ-1, REQ-5, REQ-9, KEEP-6 |
| add | `addons/tecbase_theme/` | SCSS variables (light and `*.dark.scss`), DM Sans font, logo, QWeb inherits, OWL patches, Apps home client action, `ir.ui.menu.tecbase_group` field | the look | REQ-2, REQ-3, REQ-4, REQ-8 |
| add | `addons/tecbase_form_dialog/` | a few OWL patches around one opener (run 4, D6) | pop-up forms | REQ-2 |
| add | `oca/auto_backup/`, `oca/README.md` | unchanged OCA copy; the OCA commit it came from | backups | REQ-5, KEEP-5 |
| add | `Dockerfile` | `FROM odoo:20.0-<date>`, Python packages for auto_backup (paramiko, pysftp), copies `addons/` and `oca/` | the image | REQ-5 |
| add | `dev/start.sh` | starts PostgreSQL and Odoo in Apple containers; `--demo` makes the demo database | local Odoo | REQ-1, REQ-7 |
| add | `deploy/release.sh` | runs the tests, builds the amd64 image, pushes it to the GitHub container registry | release | REQ-5 |
| add | `deploy/tecbase.sh` | `setup "<Business name>" [--demo]`, `update <version>` and `install <module>` on a Business VM | one-command setup and update | REQ-5, REQ-7 |
| add | `README.md` | how to start, release, set up and update | the Host's guide | REQ-5 |
| modify | `.gitignore` | add `odoo-src/` (a read-only copy of Odoo's source) | reading Odoo code without editing it | KEEP-1 |
| keep | `ui-reference/` | none; deleted on the owner's call | the prototype to compare against | none |

## Keep rules

- KEEP-1: Never edit Odoo's own code. Change Odoo only through modules: QWeb inherit, SCSS asset bundles, OWL `patch()`, Python inheritance. Files not to touch: the Odoo code inside the image, `odoo-src/`.
- KEEP-2: Keep LICENSE, COPYRIGHT and the licence header of every Odoo and OCA file. Code copied from an LGPL-3 module (for example MuK) keeps its LGPL-3 header and gets a credit line.
- KEEP-3: Odoo's business rules stay Odoo's. The TecBase modules change the look, the menus shown and where forms open; they do not change how orders, stock, taxes, invoices or payments work.
- KEEP-4: Customer documents (quotations, orders, invoices, receipts, emails to Customers) carry the Business's own name, logo and colours, not TecBase and not Odoo.
- KEEP-5: OCA modules stay unchanged. A changed AGPL-3 module would oblige the Host to offer its source to every user (AGPL-3 section 13).
- KEEP-6: Only the Host installs, upgrades or uninstalls modules on a Business VM (decision: Who installs modules).
- KEEP-7: The system user stays as it is: user 1 (`base.user_root`, login `__system__`, shown as "TecBase Bot") and its partner `base.partner_root`. No module deletes it, renames its login, changes its rights, or moves Odoo's scheduled actions to another user. Odoo's scheduled actions and automation rules, and later the AI Workflow module and the AI agents, run their automatic work as this user and sign their messages with its name (in a run 2 dev database: all 40 scheduled actions, and 1,118 messages). Hiding the bot's chat (run 2, D10) leaves the user as it is.

## Design details

**Licence.** The three TecBase modules name `"license": "Other proprietary"` in their manifests: the code stays the Host's and closed (decision: Licence of the TecBase modules).

**The product module `tecbase`.**
- Depends: `crm`, `sale_management`, `point_of_sale`, `pos_restaurant`, `purchase`, `stock`, `account`, `hr_expense`, `l10n_my`, `l10n_my_edi`, `l10n_my_edi_pos`, `l10n_my_ubl_pint`, `sale_loyalty`, `delivery`, `stock_landed_costs`, `purchase_requisition`, `product_expiry`, `auto_backup`, `tecbase_theme`. Batch and wave transfers are part of `stock` in Odoo 20: Odoo 20 has no `stock_picking_batch` module (found in run 1).
- Install step: installs `tecbase_form_dialog` (run 4, D10). It is not in the depends list: Odoo uninstalls every module that depends on the one you remove, so the uninstall of the pop-up module (the rollback switch) would also remove `tecbase` and delete its data. The step runs on the first install only: a database that had `tecbase` before run 4 gets the module with `-i tecbase_form_dialog`.
- Data: the Variants setting on; an `auto_backup` record (daily, 14 days kept, folder `/var/lib/odoo/backups`, which is the host folder `/var/backups/tecbase`); the Odoo update ping (`mail.ir_cron_module_update_notification`, which sends the database ID and user counts to odoo.com) switched off.
- The Host switches on POS restaurant mode per Business in the POS settings (Odoo's own setting).
- App switches (decision: Hiding apps): a "TecBase apps" block in Settings has one switch per app on the Apps home (CRM, Sales, POS, Contacts, Purchase, Inventory, Invoicing, Expenses, Employees). Only users with Odoo's Settings rights see it. Off archives the app's root menu, so its menus and its Apps home tile disappear for every user; no data is deleted, and links between records (for example the Invoices button on a sales order) still work. On restores the menu. A module upgrade must keep a hidden app hidden: the build checks it.

**The look module `tecbase_theme`.**
- Web address (run 4, D16; built in run 5): every web-client address starts with `/app/` in place of `/odoo/`. A second route serves the same web client, a patch of Odoo's router writes `/app`, and `/odoo/...` redirects to `/app/...`, so links in Odoo's own code and in emails already sent keep working. Not chosen: `/tecbase/` (each Business has its own brand; its domain carries the name); editing Odoo's `/odoo` paths in place (about 84 files).
- Colours and font: one SCSS variables file in `web._assets_primary_variables` for light mode, and `*.dark.scss` files in `web.assets_web_dark` for dark mode. DM Sans for text and the wordmark. The logo is Logo-B7.png, a hand-drawn mark: the owner checked it on 2026-12-09, and it uses no Gendy letters. The same variables go into the POS bundle and the login, portal and email layouts.
- Dark mode: the user menu gets "Appearance: Light, Dark, System". The item writes the `color_scheme` cookie and reloads; Odoo already loads the dark bundle from that cookie. "System" follows the browser's `prefers-color-scheme`.
- Top bar: an OWL patch of the navbar shows the TecBase logo, the app switcher (it opens the Apps home) and the account trigger with the user's name and role.
- User menu: through the `user_menuitems` registry: Profile and Notification settings (full pages with My Preferences in them, run 8 D11), availability (Odoo's own Online, Away, Do Not Disturb), Appearance, Log out. Odoo's Help, Shortcuts, Share and odoo.com items are removed.
- Login page: a QWeb inherit of `web.login_layout` and `web.login` gives the split panel (brand panel left, form right). "Powered by Odoo" is removed. Reset password stays Odoo's own page.
- Brand removal: browser tab title and favicon; `web.brand_promotion`; "Powered by Odoo" in email layouts and on POS receipts; error dialog titles; OdooBot's name and picture; the odoo.com links in Settings. Licence notices in the source stay (KEEP-2).
- Apps home: an OWL client action `tecbase.apps_home`. It is the start page after login, and the app switcher in the top bar opens it. A new field `tecbase_group` (selection: Sales, Customers, Marketing, Supply chain, Finance, Other) on `ir.ui.menu` puts each app in a group. `tecbase` sets it for the Base apps, because the theme does not depend on them and installs before them (run 5); an app with no group goes to Other; an empty group does not show. Discuss, Calendar and Dashboards are not shown. Each tile shows the app icon, its name and one count where Odoo has it (for example quotations to send, transfers ready, invoices not paid). The counts come from one server method, `ir.ui.menu.get_tecbase_home()`; it counts only records the user may read. The theme gives no counts itself: `tecbase` adds the Base apps' counts by Python inheritance of `_tecbase_home_counts()` (run 5), and a later module adds its own the same way.

**The pop-up module `tecbase_form_dialog`.** A few small OWL patches in one module (run 4, D6: Odoo hides the chatter and the smart buttons in every dialog, so one patch where a view opens a record is not enough): when a user opens a record from a list, kanban or calendar view, or presses New there, the form opens in a wide dialog with its status bar, smart buttons, notebook and chatter. One internal opener holds the behaviour; thin patches connect it to the list, kanban and calendar open points and to the two dialog conditions that hide the chatter and the smart buttons (they show again only in this pop-up). Odoo's pager and breadcrumb are not in the dialog. While it is open, the web address is the record's, and the back button closes it (run 4 spike); a record's address opened directly opens Odoo's full page (run 4, D7). Closing saves the changes, as Odoo's full page does (run 4, D3). Uninstalling the module brings back Odoo's full-page forms and leaves `tecbase` installed (run 4, D10). It depends on `web`, `mail` and the apps its tests open: `sale_management`, `sale_stock`, `crm`, `stock`, `contacts` (run 4, D9). A link to another record in a field (such as the customer) opens that record in a second dialog on top, as in every Odoo dialog; smart buttons and buttons that open another screen close the pop-up (run 4, D11).

**The image.** `ghcr.io/rex57/tecbase:<version>`. The first image is `0.0.1`; each release raises the number; the complete Base v1 is `1.0.0` (decision: Product version numbers). An image label records the Odoo image inside, for example `odoo:20.0-20261203`. Module manifests keep Odoo's version form (`20.0.x.y.z`), because Odoo uses it for upgrades. `addons/` goes to `/mnt/extra-addons`, and `oca/` goes to `/mnt/oca`. The Odoo config file names both folders in `addons_path`. `dev/start.sh` mounts the same two folders on the Mac, so the Mac and the VMs load the modules from the same places.

**Business setup** (`deploy/tecbase.sh setup "ABC Sdn Bhd" [--demo]`). The Host runs one line on a fresh Ubuntu LTS VM: it downloads `deploy/tecbase.sh` with a read-only Rex57 GitHub token to `/usr/local/bin/tecbase`, then runs it. The script:
1. Installs Docker when the VM has none.
2. Logs in to the GitHub container registry with the same token.
3. Writes `/opt/tecbase/`: the compose file (PostgreSQL 17 and the TecBase image, restart always, log rotation), the Odoo config file (random master password, `list_db = False`, `dbfilter` for the one database), and random database passwords.
4. Runs `odoo db init <db> --country MY --language en_US --username <admin email> --password <random>` (plus `--with-demo` for a demo VM), then `odoo -d <db> -i tecbase --stop-after-init`. Not `odoo module install`: after `base_import_module` is removed, it reads a column that no longer exists and exits with an error (found in run 1).
5. Sets the company name, starts Odoo, checks `/web/health`, and prints the address, the admin login and the admin password once.

**Business update** (`tecbase update <version>`). The script makes a backup now with `odoo db dump` into the backups folder, pulls the version, stops Odoo, runs `odoo -d <db> -u base --stop-after-init` (every installed module, so Odoo's own view changes also reach the database), starts Odoo and checks `/web/health`. A failed check prints the restore steps.

**Release** (`deploy/release.sh`, on the Mac). It runs the tests on the local containers, builds the image with `container build --arch amd64`, pushes it, and updates the test VM. The Business VMs follow after the test VM passes.

## Modules and interfaces

| Module | Interface | Seam | Depth |
|---|---|---|---|
| `tecbase` | Install one name: the whole Base, with its settings and backup schedule. A new app or module is one line in the depends list. | the depends list in `__manifest__.py`; AI modules depend on `tecbase` | deep: one name installs about 25 modules and their settings |
| `tecbase_theme` | Install it: every screen, the login page, the portal, emails and the POS get the TecBase look and lose the Odoo brand; the Apps home appears. Other modules use one field (`ir.ui.menu.tecbase_group`) and one method (`_tecbase_home_counts()`). | the SCSS variables files (one place for colours and font); Odoo's asset bundles, QWeb inherit and the OWL `patch()` of the navbar and user menu | deep: a few variables and patches reach every screen |
| `tecbase_form_dialog` | Install it: records open in a pop-up. Uninstall it: Odoo's full-page forms return. | Odoo's record-open points (list, kanban, calendar, New) and the two dialog conditions for the chatter and smart buttons, patched in one module (run 4, D6) | deep: one opener behind a few thin patches reaches every app; it is also the rollback switch |
| `auto_backup` (OCA) | A daily zip of the database and files, a number of days kept; the admin switches it in Settings. | its settings record, which `tecbase` creates | deep; not ours, kept unchanged |
| TecBase image | One tag runs the same Base on the Mac and on every VM. | the `FROM` line (the Odoo image date) | deep |
| `deploy/tecbase.sh` | `setup "<name>" [--demo]`; `update <version>`; `install <module>` | the compose file and Odoo config file it writes | deep: three commands hide Docker, PostgreSQL, Odoo's CLI and the config |
| `dev/start.sh` | Start the local Odoo; `--demo` for the demo database | Apple `container` CLI (no compose on the Mac) | shallow, but the Mac needs it |

Cut in the ponytail pass (each one is in Rejected options): a separate debranding module, a separate Apps home module, a POS glue module, a build pipeline on GitHub, a reverse proxy, our own backup code.

## Data

- What is stored: each Business's Odoo database (PostgreSQL 17, Docker volume `tecbase-db`), its uploaded files (volume `tecbase-data`, Odoo's filestore), and its backups (host folder `/var/backups/tecbase`).
- Owner: the Business owns its data; the Host runs the VM.
- Kept: records until the Business deletes them; backups for 14 days (the admin can change it).
- New fields: `ir.ui.menu.tecbase_group` (selection). No other model change in v1.
- Migrations: none in v1. Odoo 21 is a planned migration, later.
- Secrets on the VM: the Odoo master password and the database password (in `/opt/tecbase/`, root only), the read-only GitHub token (Docker's credential file), the email account password (Odoo's outgoing mail server record).

## Alternatives

| Option | Pros | Cons | Chosen |
|---|---|---|---|
| Do nothing (plain Odoo Community) | no work | Odoo look and brand, no Apps home; the Host has no product of its own | no |
| A separate web app over Odoo's API | full control of the screens | rebuilds login, live updates, form calculations, access rights, reports, POS offline sync | no |
| Install MuK and OCA web_responsive as they are | less work at first | their own look; conflicts with the prototype | no |
| Our own TecBase modules on Odoo's web client | the prototype look; Odoo's functions unchanged | we keep our patches working across Odoo updates | yes |

## Rejected options

- A separate web app over the Odoo API: it must rebuild login, live updates, form calculations, access rights, PDF reports and POS offline sync. Decision: UI method.
- Odoo 19.0: the owner chose the latest version, and the prototype follows Odoo 20 menus. Decision: Odoo version and edition.
- Odoo Enterprise: the owner wants the free, open-source edition. Decision: Odoo version and edition.
- Inbox and Broadcasts in the Base: the owner removed them. Decision: Base apps.
- Brand look only (colours, font, logo, top bar): the owner wants every page like the prototype. Decision: Theme scope.
- AI figures on the Apps home: there are no AI modules yet. Decision: Apps home content.
- One server with one database per Business: the owner chose one VM per Business for now. Decision: Hosting model.
- One database with many Odoo companies: data leaks between Businesses are easier. Decision: Hosting model.
- Install web_responsive and the MuK modules as they are: they change many screens in their own way. Decision: Prior art for the Base parts.
- Full-page forms (Odoo's default): the owner wants the prototype's pop-ups. Decision: Record form display.
- `tecbase_form_dialog` in the depends list of `tecbase`: its uninstall, the rollback switch, would also uninstall `tecbase` and delete its data. Decision: Record form display (run 4, D10).
- The document chains page in v1: it is a new screen; Odoo has the links as smart buttons. Decision: Document pages (the "Effect" column is in since run 7, D23).
- Malay and Chinese in v1: later. Decision: UI languages.
- TecBase brand on customer documents: the Business's own brand goes there. Decision: Brand on customer documents.
- Gendy for the wordmark without permission: its licence forbids commercial use and logos. Decision: Wordmark font.
- Edit Odoo's own source files: every Odoo update would collide with the edits, and security fixes would arrive late. Decision: Odoo core and deployment.
- Clone the repo and build on each VM: slower, and each VM could build a different image. Decision: Odoo core and deployment.
- A direct MyInvois connector of our own: not needed while Odoo's proxy accepts Community. Decision: MyInvois.
- Free non-OCA accounting modules (Odoo Mates, Cybrosys): no OCA review. Decision: Enterprise-only Invoicing parts.
- Our own accounting reports: large work, beyond v1. Decision: Enterprise-only Invoicing parts.
- Show every installed Odoo app on the Apps home: Discuss belongs to the Inbox. Decision: Odoo's other apps.
- The small extras in v1: they make v1 larger and are not Odoo functions. Decision: Small extras.
- A daily cron job with `odoo db dump`: the owner wants the admin to switch the backup on and off in Odoo. Decision: Ready to deploy.
- A public copy of the setup script, or a clone of the repo on each VM: a second repo, or more steps. Decision: Ready to deploy.
- OCA modules through pip: the wheels expect Odoo as a pip package, which the official image does not give. Decision: Where OCA modules live.
- Git submodules for OCA modules: a clone needs an extra step. Decision: Where OCA modules live.
- LGPL-3 for the TecBase modules: the owner wants the code closed. Decision: Licence of the TecBase modules.
- The Business uninstalls a Base app it does not need: it deletes the app's data, removes every module that depends on it, and gives Businesses app sets that updates are not tested on. Decision: Hiding apps.
- Business admins install modules from the Apps menu: untested, unthemed apps, and paid modules without payment. Decision: Who installs modules.
- A Host login in the web pages of each VM: one more password per VM; the command is enough. Decision: Who installs modules.
- The Odoo date plus a build number as the image tag: the owner wants a product version. Decision: Product version numbers.
- Ponytail pass: a separate debranding module (the brand and the look change together); a separate Apps home module (only the theme uses it; the menu field is enough for later modules); a POS glue module (every Business has the same apps); a GitHub build pipeline (the release script on the Mac is one place, with no CI secrets); a reverse proxy (it comes with the web address decision); our own backup code (the OCA module does it).

## Risks

| Risk | Likelihood | Impact | What we do |
|---|---|---|---|
| A new Odoo image date changes web-client code that our patches use | medium | high | fixed image date; few patches; the click test and the flow tours run before each release |
| The pop-up patch breaks a flow (a wizard, a form that expects a full page) | medium | high | the flow tours run with the patch; uninstalling `tecbase_form_dialog` restores full pages |
| Odoo's MyInvois production proxy refuses Community databases | low | high | the test proxy accepted one; test with the owner's pre-production account; a direct connector is a later design |
| The VM is lost, and the backups with it | medium | high | the owner accepted it for v1; an outside copy is later work |
| Plain HTTP before the web address decision: passwords travel in clear text | high, with real clients | high | the setup script prints a warning; no real client before the web address decision |
| Some Odoo screens (POS, reports, the HTML editor) stay light in dark mode | medium | medium | the click test runs in dark mode; fix with `*.dark.scss` |
| Without profit and loss, balance sheet and aged receivables, accountants reject v1 | medium | medium | accepted by the owner; OCA reports later |

## Rollout and rollback

- Rollout: `deploy/release.sh` builds and pushes a new tag and updates the test VM. When the click test and the flows pass there, the Host runs `tecbase update <version>` on each Business VM, one at a time.
- Rollback: `tecbase update <previous tag>` brings back the old code. If the upgrade changed data, restore the backup that `tecbase update` made just before it (`odoo db load`). Data entered after that backup is lost, so roll back soon or not at all.

## Security

- Who can do what: the Business admin manages users, settings and the backup switch; staff get Odoo's own access groups per app; the Host has root on the VM and the Odoo master password.
- Modules: only the Host installs, upgrades or uninstalls them, with `tecbase install <module>` on the VM (it stops Odoo and runs `odoo -d <db> -i <module> --stop-after-init`; Odoo's command line runs as superuser). `tecbase` hides the Apps menu (`base.menu_management`) from Business users, and its override of the `ir.module.module` install, upgrade and uninstall buttons refuses anyone but the superuser. A Settings switch that needs a new module shows "Ask TecBase to switch this on". This also keeps paid TecBase modules (the AI modules, later) off a VM until the Host installs them, within the known limit below.
- Known limit (decision: Who installs modules, run 1): a Business admin with Settings rights can turn on developer mode and type Python code in a server action or a scheduled action. That code can run as the superuser (`with_user(1)`, or the Scheduler User OdooBot) and so install or uninstall a module; an uninstall deletes that app's data in the Business's own database. Accepted for now: Business admins do not use the Technical menu, and Python code stays available for their automations. Before paid modules ship, add a check that refuses module changes inside the running Odoo (only the command line passes) and a licence check for paid modules; direct database writes from Python stay a known limit.
- The database manager pages are off (`list_db = False`, `dbfilter`); the master password is random per VM. PostgreSQL is not open to the network; only Odoo's port is.
- Inputs from outside: the login page, the portal, the POS and the MyInvois replies; Odoo's own checks handle them. Odoo's two-factor login (`auth_totp`) is available to every user.
- Secrets are never in the repo; the GitHub token on a VM can only read.
- Security fixes arrive with Odoo's dated images: each release takes the newest date.

## Privacy

- Personal data: contacts of Customers and suppliers, employees (Expenses, Employees), users, POS customers, and the identity numbers and tax numbers on MyInvois invoices.
- Each Business's data stays on its own VM. The Host's staff can see it as operator; the Host's contract with each Business must say so (Malaysia's Personal Data Protection Act 2010).
- Data that leaves the VM: e-invoices go through Odoo S.A.'s proxy to LHDN; emails go through the Host's email service. The `tecbase` module switches off Odoo's update ping to odoo.com. Other Odoo online services that the Base apps bring (for example `partner_autocomplete`, which installs itself) are checked and switched off in the first run, except the MyInvois proxy.
- Backups are kept 14 days on the VM.

## Observability

- Odoo's log through `docker logs`, with log rotation in the compose file.
- `auto_backup` posts a message to the admin when a backup fails.
- `tecbase setup` and `tecbase update` check `/web/health` (Odoo's own route) and print the result.
- No uptime alerts in v1; they come with the web address decision.

## Test plan

| ID | Test | Kind (unit, integration, end-to-end, manual) |
|---|---|---|
| REQ-1 | `dev/start.sh` on the Mac gives an Odoo with `tecbase` installed; an Odoo test in `tecbase` checks every module of the depends list is installed and the Variants setting is on | integration |
| REQ-2 | each prototype page next to its Odoo screen, light and dark (Playwright screenshots, reviewed); Odoo JS tests for the Appearance switch and the Apps home groups | manual, unit |
| REQ-3 | a test loads the web client, login page, portal, a sent email and a POS receipt, and fails on any visible "Odoo" text or odoo.com link | end-to-end |
| REQ-4 | screenshots of each app's main screens at 1440 and 390 pixels wide, reviewed | manual |
| REQ-5 | on a fresh Ubuntu LTS test VM: the setup line gives a working login; `tecbase update` to a newer tag; a backup restore | manual |
| REQ-6 | Odoo's `click_all` test (`addons/web/tests/test_click_everywhere.py`) with the TecBase modules, in light and in dark mode; one Odoo tour per flow; the MyInvois invoice in pre-production (run 9b, v1.0.1 cycle: owner, 2026-12-18) | end-to-end, manual |
| REQ-7 | `dev/start.sh --demo` and `tecbase setup --demo` give a database with demo sales orders | integration |
| REQ-8 | a menu with `tecbase_group` set shows in that group; a menu with no group shows in Other | unit |
| REQ-9 | switch POS off: its menus and Apps home tile are gone for every user, its orders are still in the database; a module upgrade keeps it off; switch it on: it is back | integration |
| KEEP-1 | the `Dockerfile` only adds files under `/mnt/` and Python packages; review | manual |
| KEEP-2 | licence files and headers are in the image | manual |
| KEEP-3 | the five flow tours pass with the TecBase modules installed | end-to-end |
| KEEP-4 | a quotation PDF and its email show the Business's name and logo, not TecBase or Odoo | end-to-end |
| KEEP-5 | `oca/auto_backup` matches the OCA commit in `oca/README.md` | manual |
| KEEP-6 | a Business admin who presses Install, Upgrade or Uninstall, or ticks a Settings switch that needs a new module, gets "Ask TecBase to switch this on"; `tecbase install` on the VM works | unit, manual |
| KEEP-7 | after `tecbase` is installed, user 1 keeps its login `__system__` and its partner `base.partner_root`, and every scheduled action that Odoo made still runs as user 1 | unit |

## Open questions

- Which GitHub token type can both read the private script and pull the private image? Check in the deploy run. Fallback: ship the script inside the image, so the VM only needs an image-pull token. Owner: Rex57.
- Which Odoo online services do the Base apps switch on, and how does `tecbase` switch them off? Check in the first run.
- Does Odoo's MyInvois production proxy accept Community databases? Check with the first real Business, after the pre-production test.
