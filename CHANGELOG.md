# Changelog

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

The releases of TecBase, newest first. Each entry names what a user of a Business can do or see.

## v1.0.1 (2026-12-23)

The Git tag `v1.0.1` is on main `403cb3a`. GitHub built the private image 1.0.1 from that commit.

The first fixes from the QA team. An existing server gets them with `tecbase update`. The rules of each part are in the [FSD](docs/reference/tecbase-fsd.md).

- **New, the Kitchen Display app:** it shows on the Apps home when a till has "Is a Bar/Restaurant" on. This is the gap that the QA team reported. The cashier presses Order, with or without a kitchen printer, and the dishes show at once on the screen of the kitchen or the bar.
- **New, the board:** it has three columns: To prepare, Ready to serve and Served. The cook taps a dish that is done, or presses **All done** for the full ticket. **Served** takes a ticket off the pass, and **Recall** brings it back. A cancelled dish and a changed note show on the ticket. A later course waits until the waiter fires it.
- **New, late tickets and a sound:** a ticket turns red after 15 minutes, and a manager can change that time for each station. A new ticket plays a sound. The board says when it has no connection.
- **New, the floor plan at the till:** a table shows Cooking, Ready, or its minutes in red when it is late. The kitchen never blocks a payment.
- **New, the right "Kitchen":** it adds only the Kitchen Display to a user, with no till and no price. A cashier and a manager of the Point of Sale have it too.
- **New, stations and tickets:** a manager sets the stations, their categories and their tills in **Configuration**, **Stations**. **Tickets** lists each ticket with its times.
- **New, a kitchen printer that does not answer:** it does not hold the dishes back, and they reach the board at once. After **Continue**, **Reprint** prints the lost paper.
- **Fixed, `tecbase backup`:** an upload at the same moment could stop it with "The backup failed". It now tries up to three times.
- **Fixed, `tecbase update`:** after an update, the server ran the modules of the old version, because Docker kept their folder. The version text was new, so nobody could see it. The image of 1.0.1 has its modules in another folder, so the normal `tecbase update` from 1.0.0 works.
- **Fixed, `tecbase restore`:** a server on 1.0.0 now refuses a daily backup of 1.0.1. The two versions had the same module numbers.
- **Known limits, the set-up:** the station Bar has no category at first, so Kitchen gets each dish until a manager gives Bar its categories. A product with no category goes to no station. An open till shows Order for a new category only after a reload of its page.
- **Known limits, at work:** a browser can refuse the sound until the first tap: press **Turn on the sound**. A till with no connection sends nothing at Order, and the dishes stay marked as not sent (Odoo's rule). **Reprint** prints only the last paper of an order (Odoo's rule). A tap on a row of **Tickets** opens nothing, on purpose.
- **Known limits, what is not there:** the preparation time report, own stage names and a kitchen screen for shop tills are in the [v1.0.2 backlog](docs/design/v1.0.2-backlog.md). No test used a real kitchen printer or a real tablet. An upload can still stop the daily backup of that day.

## v1.0.0 (2026-12-19)

The Git tag `v1.0.0` is on main `28d29cc`. It holds runs 1 to 10 of the [run plan](docs/design/2026-12-08-tecbase-base-run-plan.md). The private image 1.0.0 is built from that commit.

- **One install for the whole Base:** the `tecbase` module brings the Base apps (CRM, Sales, Point of Sale with restaurant mode, Purchase, Inventory, Invoicing with Malaysia's chart of accounts and e-invoicing modules, Expenses, Employees), the Variants setting and a daily backup kept 14 days. Odoo's update ping to odoo.com is off. (Run 1)
- **The TecBase look:** every web-client screen has the TecBase colours, the DM Sans font and the logo, in Light and Dark. The user menu has Profile, Notification settings, availability, Appearance (Light, Dark, System) and Log out. No Odoo name or odoo.com link shows. (Run 2)
- **The Business's own brand:** the login page has a split panel; emails, the portal and till receipts carry the Business's brand; the till has the TecBase look in Light and Dark. (Run 3)
- **Pop-up forms:** a record opens from a list, kanban or calendar in a wide pop-up with its status bar, smart buttons, notebook and chatter. (Run 4)
- **The Apps home and app switches:** after login, the Apps home shows the apps in groups with one count each. An owner or admin hides an app in Settings, and no data is lost. Web addresses start with `/app`. (Run 5)
- **Screens like the prototype:** CRM, Sales and Purchase (run 6); Point of Sale and Inventory (run 7); the shared look and layout parts of every app (run 8a); Invoicing, Expenses, Settings and the Profile page (run 8); all in Light and Dark, at desktop and phone width.
- **Pages of their own:** dashboards in place of Odoo's report graphs (the graph and pivot one click away), "+ Add a line" in set-up lists, count and figure columns, the Effect column on documents, the till's session report and the stock page. (Run 8b)
- **Proof:** Odoo's click test opens every menu, view, filter and new record with the TecBase modules, as an admin and as a normal user, in Light and Dark. The sales, purchase, expense and till flows pass from start to end. A cashier now sees the session report, and its cash difference agrees with the till. (Run 9)
- **A server for each Business:** one line on a new Ubuntu 24.04 or 26.04 server installs TecBase, with HTTPS and the login of the owner. The `tecbase` command shows the status, makes and restores backups, installs a module, and updates TecBase and itself. An update or an install that fails brings the old data back by itself. The guides are in [docs/operations](docs/operations/set-up-a-business.md). (Run 10)
- **Known limits:** Odoo's own errors that TecBase does not fix are in the [FSD](docs/reference/tecbase-fsd.md#known-limits-odoos-own-errors); the MyInvois proof is run 9b, in the v1.0.2 cycle ([backlog](docs/design/v1.0.2-backlog.md)).
