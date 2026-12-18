# Changelog

> Status: current · Owner: Rex57 · Reviewed: 2026-12-18

The releases of TecBase, newest first. Each entry names what a user of a Business can do or see.

## v1.0.0 (2026-12-18)

The Git tag `v1.0.0` is on main `1854b79`. It holds runs 1 to 9 of the [run plan](docs/design/2026-12-08-tecbase-base-run-plan.md). Run 10 (a server for each Business) comes after that commit: the tag moves to its merge, and the release then builds image 1.0.0 (the owner, 2026-12-18).

- **One install for the whole Base:** the `tecbase` module brings the Base apps (CRM, Sales, Point of Sale with restaurant mode, Purchase, Inventory, Invoicing with Malaysia's chart of accounts and e-invoicing modules, Expenses, Employees), the Variants setting and a daily backup kept 14 days. Odoo's update ping to odoo.com is off. (Run 1)
- **The TecBase look:** every web-client screen has the TecBase colours, the DM Sans font and the logo, in Light and Dark. The user menu has Profile, Notification settings, availability, Appearance (Light, Dark, System) and Log out. No Odoo name or odoo.com link shows. (Run 2)
- **The Business's own brand:** the login page has a split panel; emails, the portal and till receipts carry the Business's brand; the till has the TecBase look in Light and Dark. (Run 3)
- **Pop-up forms:** a record opens from a list, kanban or calendar in a wide pop-up with its status bar, smart buttons, notebook and chatter. (Run 4)
- **The Apps home and app switches:** after login, the Apps home shows the apps in groups with one count each. An owner or admin hides an app in Settings, and no data is lost. Web addresses start with `/app`. (Run 5)
- **Screens like the prototype:** CRM, Sales and Purchase (run 6); Point of Sale and Inventory (run 7); the shared look and layout parts of every app (run 8a); Invoicing, Expenses, Settings and the Profile page (run 8); all in Light and Dark, at desktop and phone width.
- **Pages of their own:** dashboards in place of Odoo's report graphs (the graph and pivot one click away), "+ Add a line" in set-up lists, count and figure columns, the Effect column on documents, the till's session report and the stock page. (Run 8b)
- **Proof:** Odoo's click test opens every menu, view, filter and new record with the TecBase modules, as an admin and as a normal user, in Light and Dark. The sales, purchase, expense and till flows pass from start to end. A cashier now sees the session report, and its cash difference agrees with the till. (Run 9)
- **A server for each Business:** one line on a new Ubuntu 24.04 or 26.04 server installs TecBase, with HTTPS and the login of the owner. The `tecbase` command shows the status, makes and restores backups, installs a module, and updates TecBase and itself. An update or an install that fails brings the old data back by itself. The guides are in [docs/operations](docs/operations/set-up-a-business.md). (Run 10)
- **Known limits:** Odoo's own errors that TecBase does not fix are in the [FSD](docs/reference/tecbase-fsd.md#known-limits-odoos-own-errors); the MyInvois proof is run 9b, in the v1.0.1 cycle ([backlog](docs/design/v1.0.1-backlog.md)).
