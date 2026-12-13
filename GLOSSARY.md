# AI Workflow

The language of the AI Workflow module: a chat box where the owner of a Business says, in one sentence, how Odoo apps work together, and Odoo then does it.

## Language

### Product

**TecBase**:
The Host's ERP product for Businesses, built on Odoo Community.

**Base**:
TecBase without its AI modules: the Odoo apps, the TecBase theme and the Apps home.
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
The word the top bar shows under a user's name: Owner (the first admin of a Business), Admin (a user who may change Settings) or User (any other internal user).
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
