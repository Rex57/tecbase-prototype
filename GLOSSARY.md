# TecBase language

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

The words of TecBase and of its planned AI Workflow module (a chat box where the owner of a Business says, in one sentence, how Odoo apps work together, and Odoo then does it).

## Language

### Product

**TecBase**:
The Host's ERP product for Businesses, built on Odoo Community.

**Base**:
TecBase without its AI modules: the Odoo apps, the Kitchen Display, the TecBase theme and the Apps home.
_Avoid_: core, platform

**TecBase theme**:
The TecBase look on every Odoo screen, in light and dark mode.
_Avoid_: skin, template

**Appearance**:
A user's choice of Light, Dark or System (follow the device) for the TecBase theme.
_Avoid_: theme mode, colour scheme

**TecBase Bot**:
The system user of a Business: it does the automatic work (scheduled actions, Workflows, later the AI agents) and signs the messages of that work. It has no chat with users.
_Avoid_: OdooBot

**Apps home**:
The TecBase start page that shows the apps of a Business in groups.
_Avoid_: home menu, launcher, app menu

**Pop-up**:
The wide window in which a record opens over the list, kanban or calendar it came from; closing it returns to that view.
_Avoid_: modal, drawer, form dialog

**Menu sheet**:
The menu on a phone: one sheet with the current app's menus, then all apps by group, opened by the menu button in the top bar.
_Avoid_: burger menu, side menu, drawer

**Title bar**:
The white bar under the top bar that says where the user is (the app, then the page) and names the company.
_Avoid_: header, breadcrumb bar

**List bar**:
The bar above a list or board: the button that makes a record, the page's name with its gear menu, search, the page counter and the view buttons.
_Avoid_: control panel, toolbar

**Figure card**:
A card above a list or board that shows one number of the Business, for the records that the search on the screen shows.
_Avoid_: KPI, tile, widget

**Kitchen Display**:
The app that shows a restaurant's orders on a screen in the kitchen or at the bar.
_Avoid_: KDS, preparation display

**Station**:
A place that makes dishes, for example Kitchen or Bar. The category of a dish decides its one station; a dish with no category goes to none.
_Avoid_: display, screen, printer

**Kitchen ticket**:
The dishes that one press of Order sends to one station, for one course. It is To prepare, Ready to serve or Served.
_Avoid_: order, docket, KOT

**Kitchen right**:
The access right of a chef: it opens the Kitchen Display, and no till. Each user of the Point of Sale has it too.
_Avoid_: chef role, kitchen user

**Segment**:
A search of the Contacts page that a user saved under a name; Odoo's saved search.
_Avoid_: favourite, filter, group

### People

**Host**:
The company that runs the Odoo service for many Businesses.
_Avoid_: provider, platform owner

**Business**:
One client company of the Host, with its own Odoo data.
_Avoid_: tenant, client, company (Odoo uses "company" for something else), customer

**Customer**:
A person or company that buys from a Business.
_Avoid_: client, user

**Workflow Manager**:
The owner of a Business, or an admin with permission, who may create, change, delete and accept Workflows.
_Avoid_: admin, editor

**Workflow Viewer**:
An internal user of a Business who may see Workflows and their runs, but not change them.
_Avoid_: normal user, read-only user

**Role**:
The word shown under a user's name in the menu of their picture: Owner (the first admin of a Business), Admin (a user who may change Settings) or User (any other internal user).
_Avoid_: job title, access group

### Workflows

**Workflow**:
A set of automatic steps between Odoo apps, made from a sentence and accepted by a Workflow Manager.
_Avoid_: automation, rule, flow, process

**Native flow**:
A link between Odoo apps that Odoo already makes by itself, for example a delivery from a confirmed sales order. A Workflow never changes one.
_Avoid_: built-in workflow, standard process

**Preview**:
The proposed Workflow that the chat box shows before a Workflow Manager accepts it.
_Avoid_: draft, proposal

### Other modules

**AI Sales Bot**:
The Odoo module, built by another team, that chats with Customers on WhatsApp and takes their orders.
_Avoid_: WhatsApp agent, chatbot

## Names

The docs gate (`tools/check_docs.py`) reads this table: a living page that uses an old name fails, unless the same line also holds the current name.

| Name | Means | Old names |
|---|---|---|
| TecBase Bot | the system user of a Business | OdooBot |
