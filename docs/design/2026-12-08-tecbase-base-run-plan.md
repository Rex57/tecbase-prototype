# TecBase Base v1: run plan

Status: approved. Owner: Rex57. Date: 2026-12-08.

Each brief below is one kiss-harness run, in this order. The design is in `docs/design/2026-12-08-tecbase-base-design.md` ("the design" below). The screen inventory is in `docs/research/2026-12-08-screen-inventory.md`. The prototype to compare against is the `ui-reference/tecbase-crm-ui` clone (branch `ui-update`); run it with `python3 -m http.server` in that folder.

Runs 1 to 10, with 8a and 8b, are the v1.0.0 cycle. Order: 7, 8a, 8, 8b, 9, 10. Parts the owner moved to the v1.0.1 cycle (since 2026-12-22 the v1.0.2 cycle) are in `docs/design/v1.0.2-backlog.md`, also the MyInvois proof (run 9b, owner, 2026-12-18).

Owner tasks, before the runs that need them:
- Before run 9b (v1.0.1 cycle): a MyInvois pre-production account for a real TIN, with Odoo added as intermediary.
- Before run 10: a test Ubuntu LTS VM with an electerm bookmark, and a read-only Rex57 GitHub token.

## Run 1: Product module and local Odoo

- Deliverable: `dev/start.sh` starts PostgreSQL and Odoo in Apple containers on the Mac. Installing `tecbase` brings every Base app, the five extra Community modules (batch transfers come with `stock`), the Variants setting and a daily `auto_backup` (14 days kept); Odoo's update ping is off. `dev/start.sh --demo` gives the demo database. The `Dockerfile` builds the image locally.
- Builds on: Base apps, Extra Community modules, Odoo core and deployment, Where OCA modules live, Ready to deploy (the backup), Local Odoo. Design sections: Design details ("The product module", "The image"), Modules and interfaces, Data, Privacy.
- Depends on: none.
- Request: "Build the TecBase product module `addons/tecbase` (depends list and settings in the design), copy OCA `auto_backup` for 20.0 unchanged into `oca/` with its commit in `oca/README.md`, write the `Dockerfile` on `odoo:20.0-20261203`, and `dev/start.sh` (with `--demo`) for Apple containers. Add `odoo-src/` to `.gitignore`. Find which Odoo online services the Base switches on and switch them off, except the MyInvois proxy. Make module installs Host-only (design: Security, Modules). Tests: REQ-1, REQ-7 and KEEP-6 of the design."

## Run 2: Theme foundation and dark mode

- Deliverable: every web-client screen has the TecBase colours, DM Sans and the logo, in light and dark mode. The user menu has Profile, Notification settings, availability, Appearance (Light, Dark, System) and Log out. The top bar shows the account's name and role. No Odoo name or odoo.com link in the web client, the tab title, the favicon, error dialogs or OdooBot.
- Builds on: UI method, Theme scope, Brand, Debranding rules, Wordmark font, Prior art for the Base parts. Design section: Design details ("The look module").
- Depends on: run 1.
- Request: "Build `addons/tecbase_theme`: the SCSS variables for light and dark mode from the prototype's colours, DM Sans, the logo, the top bar, the user menu with the Appearance switch, and the brand removal in the web client, as the design says. Tests: REQ-2 (switch), REQ-3 (web client part)."

## Run 3: Login, emails, portal and POS brand

- Deliverable: the login page has the prototype's split panel. Emails, the portal and POS receipts carry the Business's brand, with no "Powered by Odoo". The POS screens have the TecBase look in light and dark mode.
- Builds on: Brand, Brand on customer documents, Debranding rules. Design section: Design details ("The look module").
- Depends on: run 2.
- Request: "In `tecbase_theme`: the login split panel, the email layouts, the portal brand and the POS styles and receipt, as the design says. Tests: REQ-3 (all of it) and KEEP-4."
- Also from run 2 (owner, run 2 merge gate): the italic DM Sans file, and DM Sans on the login page and the frontend.

## Run 4: Pop-up forms

- Deliverable: every record from a list, kanban or calendar opens in a pop-up, with its status bar, smart buttons, notebook and chatter. Uninstalling the module brings back full pages.
- Builds on: Record form display. Design section: Design details ("The pop-up module").
- Depends on: run 1.
- Request: "Build `addons/tecbase_form_dialog` as the design says. Keep a web address per open record and a working back button if Odoo's dialog allows it. Tests: the five flow tours of REQ-6 pass with the module installed (KEEP-3)."
- From the run (owner, D8 of run 4): the five flow tours did not exist yet. Run 4 writes three of them (sales: lead to payment; purchase: order to bill; expense: to approval) and runs them with the module installed.

## Run 5: Apps home and app switches

- Deliverable: after login, the Apps home shows the groups Sales (CRM, Sales, POS), Customers (Contacts), Supply chain (Purchase, Inventory), Finance (Invoicing, Expenses) and Other (Employees), with icons, names and one count per app. The app switcher in the top bar opens it. In Settings, the owner or an admin hides an app with a "TecBase apps" switch, and shows it again; no data is lost. Every web-client address starts with `/app/` in place of `/odoo/`, and old `/odoo/...` links still work.
- Builds on: Apps home content, Odoo's other apps, Hiding apps, Web address path (run 4, D16). Design section: Design details ("Apps home"), Modules and interfaces.
- Depends on: run 2.
- Request: "In `tecbase_theme`: the Apps home client action, the `ir.ui.menu.tecbase_group` field and `get_tecbase_home()` with `_tecbase_home_counts()`, as the design says; it is the start page after login. In `addons/tecbase`, add the "TecBase apps" switches (design: "The product module"). Also in `tecbase_theme`: the `/app` web address (design: "The look module"): a route for the web client, a router patch and a redirect from `/odoo/...`; a live spike of the router patch first. Tests: REQ-8, REQ-9, the Apps home part of REQ-2, and for the address: the address bar, links inside the app and the redirect of old links."

## Run 6: Screen pass: CRM, Sales, Purchase

- Deliverable: each CRM, Sales and Purchase screen in the screen inventory looks like its prototype page, in light and dark mode, at desktop and phone width.
- Builds on: Theme scope, Screen inventory, Small extras (left out). Design section: Goals (REQ-2, REQ-4).
- Depends on: runs 2 and 4.
- Request: "For every CRM, Sales and Purchase row of the screen inventory, compare the Odoo screen with the prototype page and fix the differences with SCSS or small patches in `tecbase_theme`. Leave out rows marked E and the small extras. Also fix two run 4 findings (run 4, D19): in Dark, the quotation's "Tax Excl." label is dark on dark (on the full page too); in the pop-up's 380 px side chatter, the Followers icon sits alone on a second row. Tests: screenshots at 1440 and 390 pixels wide, light and dark."
- Also from run 5 (owner, D15): at 390 px the app switcher opens Odoo's side menu. Compare it with the prototype's phone app switcher, and fix the difference.

## Run 7: Screen pass: Point of Sale and Inventory

- Deliverable: as run 6, for Point of Sale (with restaurant mode) and Inventory.
- Builds on: as run 6.
- Depends on: runs 3 and 4.
- Request: "As run 6, for the Point of Sale and Inventory rows of the screen inventory."
- Also from run 3 (owner, D14): the dark POS. Odoo Community has no dark POS styles, so run 3 keeps the POS light in dark mode (the Appearance item already writes the pos_color_scheme cookie). Run 7 builds the POS dark styles with the pos.html layout and checks each POS screen (products, cart, payment, receipt, popups, lock screen, customer display) in dark at 1440x900 and 390x844.

## Run 8a: Shared look and shared parts

- Deliverable: every Base app has the prototype's look in its shared parts, and the shared layout parts that the prototype shows on most screens, in light and dark mode, at desktop and phone width.
- Builds on: runs 6 and 7. For this run and run 8b, run 7's D18 replaces run 6's D1 and run 7's D7 ("Odoo's view stays, only the look is matched"). The owner's rule (run 7, D23): v1.0.0 has everything that Odoo has, and figures that come easily from Odoo's database. A prototype part that Odoo does not have as a screen or a module, or that has no data in Odoo, stays out. No figure is invented.
- Depends on: run 7. It comes before run 8, so that run 8 builds its screens once (run 7, D22).
- Input: two lists in `.kiss/runs/2026-12-14-run7-screen-pass-pos-inventory/mini/` (git-ignored, on the owner's Mac): `d18-look.md` (look, part by part, with the app icons) and `d16-gaps.md` (layout, 136 screens, shared parts SP1 to SP15). The rows marked "measure" or "not checked" are measured on the running product before the tickets.
- Request: "Make the shared parts the same as the prototype. Look: colours, buttons with their hover and pressed states, lists, forms, the pop-up frame, tags, avatars, and the app icons on the Apps home and in the top bar. Layout: the title bar (SP1), the top bar extras that have a function (SP2), the bar above the list (SP3: the button with the record's name, gear, page counter, view buttons), totals and the activity badge (SP4), the figures strip on the pipeline, Customers, the till dashboard and the Inventory overview (SP6), and the till and Inventory cards (SP12), with the per-day chart."
- Decide at its start: the icons for Contacts, Employees and Settings (the prototype has none).
- Left out: AI Manager, the AI button and Demo (later modules).

## Run 8: Screen pass: Invoicing, Expenses and Settings

- Deliverable: as run 6, for Invoicing, Expenses, Settings and the Profile page. The Enterprise-only Invoicing rows are not built.
- Builds on: as run 6, plus Enterprise-only Invoicing parts.
- Depends on: runs 2, 4 and 8a (the shared parts are ready; this run uses them).
- Request: "As run 6, for the Invoicing, Expenses, Settings and Profile rows of the screen inventory."
- Also from run 2 (owner, run 2 merge gate): the "OdooBot Status" field label and the bot's address odoobot@example.com on the Settings and Profile screens; a TecBase version line in Settings (run 2 removed Odoo's edition block), from the image version that the login footer shows (run 3, D13).
- Also from run 5 (owner, D9): the prototype's settings button for each app (a gear in the top bar) opens that app's own Settings page. Run 5 added only a "Settings" item in the user menu, for users with Settings rights.
- Also from run 6 (owner, D16): Contacts joins this screen pass, side by side against the prototype's contacts.html (the Inbox's "Customers" list; decide first whether "Blocked" maps to archive or to the mail blacklist). Employees has no prototype page: a screen tour with the contrast check in Light and Dark at 1440 and 390, for the look only. The screen inventory has both parts (run 6).
- Also from run 7 (owner, D10): the tours' hover check (`hoverFailures` in addons/tecbase/static/tests/contrast.js) reads text only, not icons, and takes items with the same classes as one kind, so a row with another inline text colour is measured once. The reviewer checks icons and such rows under the mouse by hand, in Light and Dark.
- Also from run 7 (owner, D22): the prototype's Settings page layout for every app (SP8 in `d16-gaps.md`, see run 8a: a section index at the side and cards of settings), without the "More in TecBase" group.

## Run 8b: Pages of their own

- Deliverable: the prototype's own page layouts for CRM, Sales, Purchase, Point of Sale and Inventory, where Odoo has the screen or the data, in light and dark mode, at desktop and phone width.
- Builds on: run 8a (its figures strip and title bar) and the same two lists. The owner's rule of run 8a applies.
- Depends on: runs 8a and 8. It comes before run 9, so that run 9 tests the new parts.
- Request: "Build the dashboards in place of Odoo's graphs, with the graph and the pivot still one click away (SP7); 'Add a line' in the setup lists (SP5); the count columns (SP10); the customer and team figures (SP11: orders, open quotes, last order, Sales this year, Owed; members, open opportunities, pipeline, invoiced this month); the 'Effect' column on quotations, orders, transfers and bills (a text from the document's type and state); the till's daily report (SP13) and the stock page (SP14)."
- "Owed" keeps Odoo's rights: `res.partner.credit` shows only to users with Invoicing rights.
- Left out: the document chains page (Odoo has the links as smart buttons), the team's sales target, Kitchen tickets, Vendor quality, First reply, Lead mining, Agreement types, the Run scheduler page, the Inbox's contacts page, and the "More in TecBase" settings.

## Run 9: Proof: every menu and every flow

- Deliverable: Odoo's `click_all` test passes with the TecBase modules in light and in dark mode. One Odoo tour per flow passes (sales, purchase, expense, POS). The MyInvois tour and the invoice to MyInvois pre-production are run 9b, in the v1.0.1 cycle (owner, 2026-12-18).
- Builds on: Base apps. Design section: Test plan (REQ-6 without its MyInvois part, KEEP-3).
- Depends on: runs 3 to 8b.
- Request: "Make REQ-6 of the design pass, without its MyInvois part: run `addons/web/tests/test_click_everywhere.py` with the TecBase modules in light and dark mode, and write the four flow tours (sales, purchase, expense, POS). Fix what breaks in the TecBase modules only."
- Also from run 4 (owner, D8): run 4 wrote the sales, purchase and expense flow tours. Run 9 keeps them and writes the POS tour; the MyInvois tour is run 9b's (v1.0.1 cycle).
- Also from run 7 (owner, D10): not checked in run 7, in Light and Dark: a tracked change in the history of a till order, and the coloured rows of Inventory's forecast report.

## Run 10: Deploy to a Business VM

- Deliverable: on a fresh Ubuntu LTS VM, one curl line sets up a working TecBase. `tecbase update <version>` updates it, and `tecbase install <module>` adds a module. A backup restores. `deploy/release.sh` builds the amd64 image and pushes it to the GitHub container registry. `README.md` tells the Host how.
- Builds on: Hosting model, Odoo core and deployment, Ready to deploy, Where OCA modules live, Who installs modules, Product version numbers. Design sections: Design details ("Business setup", "Business update", "Release"), Security, Rollout and rollback.
- Depends on: run 1 (it can start any time after it); its last check runs after run 9.
- Request: "Write `deploy/tecbase.sh` (setup, update and install), `deploy/release.sh` and `README.md` as the design says. Find the GitHub token type that reads both the script and the image. Use `odoo -i <module> --stop-after-init` and `odoo -u base --stop-after-init` with Odoo stopped, not `odoo module install` or `odoo module upgrade` (design: Business setup, Business update). Test on the owner's test VM through electerm. Tests: REQ-5."
- Also from run 3 (owner, D3 and D13): `tecbase setup` takes an optional logo file and sets it as the Business logo; `deploy/release.sh` builds the image with its version (TECBASE_VERSION, the image tag), which the login footer shows.
