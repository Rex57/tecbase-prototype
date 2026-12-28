# What the CRM UI mock-up has that the TecBase prototype lacks

> Status: draft · Owner: Rex57 · Reviewed: 2026-12-23

Question: which features of the TecBase CRM UI mock-up does this Odoo prototype not have?

The [spreadsheet](2026-12-24-missing-features.xlsx) of 2026-12-24 has the same gaps in smaller rows, with a suggested priority, and a check of every screen of the mock-up.

- **UI** = the mock-up repo `tecbase-crm-ui-ui-update`: static HTML and JavaScript with no server (`UI:PRODUCT.md:19`). It is a wish list, not a working product. Its `archive/` folder is not counted.
- **PROTO** = this repo, with the running development database `tecbase_demo` (Odoo 20.0 Community). It was only read.

## Short answer

The prototype has the business core of the mock-up: CRM, Sales, Point of Sale, Kitchen, Inventory, Purchase, Invoicing, Expenses, Contacts and team chat. It lacks most of what sits around that core. Order of importance, which is **judgement**:

1. **AI Manager, AI staff, their limits and the approval queue.** Nothing exists. Ranked first because the mock-up is built around it. The base design excludes it and expects separate AI modules.
2. **One inbox for customer messages (WhatsApp, Messenger, Instagram, live chat).** Team chat exists; customer channels do not. Ranked second because the AI staff and Broadcasts depend on it. Live chat is a free module; WhatsApp is not in Community.
3. **Accounting reports and bank matching.** No profit and loss, balance sheet, ledgers, aged reports, tax return, bank reconciliation, assets or budgets. Ranked third because the design itself says accountants will reject a version without the statements (`docs/design/2026-12-08-tecbase-base-design.md:206`).
4. **Broadcasts.** Email and SMS campaigns are free modules, not installed. WhatsApp campaigns are not.
5. **Bookings.** No appointment types, slots or booking page. Odoo's app is Enterprise only, and OCA's module has no 20.0 version.
6. **Local online payment (FPX, DuitNow QR).** Only the demo provider and manual methods are set up. Provider modules that list FPX or DuitNow are in the addons folder, not installed; each needs a provider account.
7. **Documents and the AI's knowledge base.** Both of Odoo's apps are Enterprise only.
8. **Online store.** Large, but ranked low because the mock-up itself has paused it (`UI:ROADMAP.md:17-20`).

Most of the big gaps are decisions, not oversights: the design lists Inbox, Broadcasts, Bookings, WhatsApp, Documents, VoIP, the AI pages, self sign-up and billing as non-goals (`docs/design/2026-12-08-tecbase-base-design.md:48-51`).

## How to read the table

Status:

- **Partial**: some of it works in PROTO; the row says what is missing.
- **Free module**: missing, and an uninstalled Odoo Community module covers most of it.
- **Custom**: missing, and needs our own code or a third-party module. "Enterprise" means that Odoo sells it only in the Enterprise edition.

UI version: **logic** = working code in the browser on sample data; **sample screen** = a list, report or settings screen filled with sample rows; **static** = a preview that does nothing. None of them has a backend.

Sources: `UI:` is a path in the mock-up repo; other paths are in this repo; `odoo:` is a path in the addons folder of the running Odoo. Q1 to Q6 are the queries at the end. "Base design" is `docs/design/2026-12-08-tecbase-base-design.md`, "OCA page" is `docs/research/2026-12-08-oca-replacements-research.md`, "Backlog" is `docs/design/v1.0.2-backlog.md`.

## Gaps

### AI and automation

| Feature | Status | What is missing | UI version | Closest route | Deliberate or planned | Sources |
|---|---|---|---|---|---|---|
| AI Manager chat, daily briefing, pop-up chat | Custom | All of it. PROTO's bot answers nothing | logic, scripted answers | Own module; third-party `om_ai` or `muk_ai` exist for 20.0 (not tested). Odoo AI is Enterprise | Excluded from the base; a help button is "later" | `UI:ai-manager.js:1,91-138`, `UI:ai-dock.js:1`; Base design :49-50; `docs/reference/tecbase-fsd.md:365`; OCA page :73,78 |
| AI staff (customer service, sales, marketing, admin, finance) | Custom | All of it | logic and sample screens | Own modules | Excluded. An AI Sales Bot is being built by another team | `UI:workspace-context.js:154-165`; Base design :49; `GLOSSARY.md:116-118` |
| AI limits, who decides, track record, undo | Custom | All of it | logic | Own module | Excluded (Playbook) | `UI:ai-policy.js:127,186-206,246`, `UI:standing-rules.js:1`; Base design :49 |
| Goals and planning by the AI manager | Custom | All of it | logic | Own module | Not mentioned; falls under the AI pages | `UI:gm-agent.js:1,138-332` |
| One approval queue for all apps | Partial | Expenses have approval, and Odoo can require approval of large purchase orders. There is no shared queue and no AI proposals. Odoo Approvals is not in Community | logic | Own module over Odoo activities | Excluded | `UI:approvals.js:1`; Q4 (Expenses / To Approve); `odoo:purchase/models/res_company.py:33`; Base design :49 |
| Knowledge base for AI answers, with "test a question" | Custom | All of it | logic, keyword match | Odoo Knowledge is Enterprise; OCA `document_page` 20.0 gives plain pages only | Not listed by name | `UI:knowledge-base.js:192-272`; Q2; OCA page :59 |
| Workflow automation and activity trace | Free module | No automation rules; only scheduled and server actions. The run-by-run trace needs own code | logic and sample screens | `base_automation` | An AI Workflow module is planned | `UI:workflow-engine.html`, `UI:erp-modules.js:72-78`; Q1; `GLOSSARY.md:5,88-112` |
| AI usage, credits and own key | Custom | All of it | static, example figures | Comes with an AI module | Follows from "no AI pages" | `UI:ai-credits.js:1-3`; Base design :49 |

### Customer messages

| Feature | Status | What is missing | UI version | Closest route | Deliberate or planned | Sources |
|---|---|---|---|---|---|---|
| WhatsApp conversations | Custom | All of it. Odoo's WhatsApp app is Enterprise | logic; the channel page says "Not connected" | `om_whatsapp` for 20.0 (not OCA, not tested); OCA has only the base `mail_gateway` in 20.0 | Excluded | `UI:inbox-odoo.js:1-6`, `UI:settings-channels.html:18`; Q3; Base design :49; OCA page :29-32 |
| WhatsApp message templates | Custom | All of it | sample screen | Comes with a WhatsApp module | Excluded | `UI:app-views-sales.js:311-322`; Q3 |
| Messenger and Instagram conversations | Custom | All of it. No Community module was found | logic; not connected | Own module | Excluded (Inbox) | `UI:settings-integrations.html:17-23`; Q3; Base design :49 |
| Website live chat and customer ratings | Free module | Both | sample screen | `im_livechat`, `rating`, `crm_livechat` | Excluded (Inbox) | `UI:app-views-sales.js:311-322`; Q1 |
| Shared inbox: assign, tag, close, filter; lead or quote from a chat | Partial | Discuss has channels, pinned messages, canned responses and call history, for the team only. No customer queue, assignment or chat-to-quote | logic | `im_livechat` for web chat; own code for other channels | Excluded; the owner removed it | `UI:inbox-demo.js:507-509`, `UI:inbox-odoo.js:83-91`; Q4; `odoo:mail/models/mail_canned_response.py:14`; Base design :166 |
| Inbox reports (queues, conversations) | Custom | All of it. Live chat adds reports for web chat only | sample screen | With the inbox | Excluded | `UI:workspace-context.js:49-54`; Q3 |
| Phone calls with customers | Custom | Team calls exist in Discuss. Phone lines need VoIP, which is Enterprise | logic, simulated | Third party | Excluded | `UI:inbox-demo.js:313-478`; Q2; Base design :49 |

### Broadcasts and bookings

| Feature | Status | What is missing | UI version | Closest route | Deliberate or planned | Sources |
|---|---|---|---|---|---|---|
| Email and SMS campaigns: audience, schedule, results, opt-outs | Free module | Campaigns, lists and analysis. Sending one email or SMS to selected records already works | logic, simulated | `mass_mailing`, `mass_mailing_sms` | Excluded; the owner removed it | `UI:broadcast-demo.js:1,60,95,139`; Q1, Q5; Base design :166 |
| WhatsApp campaigns | Custom | All of it | logic, simulated | Needs a WhatsApp module first | Excluded | `UI:broadcast-demo.js:19,41-44`; Q3 |
| Bookings: appointment types, free slots, public page, deposit | Custom | All of it. PROTO has a plain calendar | logic | Odoo Appointments is Enterprise; OCA `resource_booking` stops at 19.0 | Excluded | `UI:app-overview.js:104-229`; Q2; Base design :49; OCA page :35 |

### Accounting and expenses

| Feature | Status | What is missing | UI version | Closest route | Deliberate or planned | Sources |
|---|---|---|---|---|---|---|
| Profit and loss, balance sheet, cash flow, executive summary | Custom | All four. Enterprise | sample screen | Not OCA, not tested: `base_accounting_kit` or `om_account_accountant` for 20.0. OCA's reports stop at 19.0 | Excluded from v1; "OCA reports later" | `UI:app-views-finance.js:219-222`; Q3, Q4; Base design :48,206; OCA page :46-57 |
| General ledger, trial balance, partner ledger, aged reports | Custom | All of them. Enterprise. Journal items can be listed and grouped | sample screen; partner ledger from the browser's own entries | As above | Excluded from v1 | `UI:app-views-finance.js:231-246`; `docs/research/2026-12-08-screen-inventory.md:230-233`; Base design :48 |
| SST-02 tax return | Custom | The return. Malaysian taxes are installed | sample screen | Own report; no 20.0 module was found | Excluded from v1 | `UI:app-views-finance.js:229-230`; Q1, Q4; Base design :48 |
| Bank reconciliation, bank feeds, matching rules | Custom | All of it. Enterprise. Payments can be matched on the invoice | sample screen | Third party for 20.0 | Accounting modules were rejected for v1 | `UI:app-views-finance.js:209,289-290`; Q4; Base design :181-182 |
| Assets, depreciation, deferred income and costs | Custom | All of it. Enterprise | sample screen | OCA `account_asset_management` stops at 19.0 | Rejected for v1 | `UI:app-views-finance.js:213,255-261`; Q3; Base design :181-182; OCA page :46-57 |
| Budgets | Custom | All of it. Enterprise | sample screen | OCA `account_budget_oca` stops at 19.0 | Rejected for v1 | `UI:app-views-finance.js:215`; Q3; OCA page :46-57 |
| Payment follow-up in levels | Custom | All of it. Enterprise | sample screen | `om_account_followup` for 20.0 (not OCA, not tested) | Rejected for v1 | `UI:app-views-finance.js:186,284-285`; Q3; OCA page :46-57 |
| Lock dates screen | Partial | The fields exist; no screen shows them | static | Own small screen | **Planned**, v1.0.2 | `UI:app-views-finance.js:212`; Backlog :32-36 |
| Read bills and receipts automatically | Custom | All of it. Enterprise, paid credits | static switch | Third party or an AI module | Not listed | `UI:app-views-finance.js:272,316`; Q2 |
| Expenses "My reports" | Custom | The grouping of expenses in reports | sample screen | Own code | Excluded | `UI:app-views-finance.js:304`; Q4; Base design :48 |
| FPX and DuitNow QR payment | Partial | Only the demo provider is published. Real payments need a provider module and an account with that provider | sample screen | FPX: `payment_stripe`, `payment_xendit`, `payment_razorpay` or `payment_adyen`. DuitNow: `payment_asiapay` or `payment_adyen` (not tested) | Not listed | `UI:app-views-sales.js:280-282`; Q6; `odoo:payment_xendit/data/payment_method_data.xml:157-159`, `odoo:payment_asiapay/data/payment_method_data.xml:61-63`, `odoo:payment_adyen/data/payment_method_data.xml:265-267` |

### Sales, stock, till and kitchen

| Feature | Status | What is missing | UI version | Closest route | Deliberate or planned | Sources |
|---|---|---|---|---|---|---|
| One page for the document chain (quotation, order, delivery, invoice, credit note) | Partial | Odoo links the documents with buttons; there is no single page | logic | Own page | Excluded from v1 | `UI:document-form.js`; Base design :48; Backlog :64 |
| Sales team target and progress | Custom | The target field and bar | sample screen | Own field | Left out, not decided | `UI:app-views-sales.js:41-42`; Backlog :64 |
| Lead mining | Free module | All of it | sample screen | `crm_iap_mine` (sends data to Odoo S.A., paid credits) | **Removed on purpose** | `UI:app-views-sales.js:268`; `addons/tecbase/__init__.py:5-13`; `docs/decisions.md:334-339` |
| Vendor quality score | Partial | Vendor Performance exists; no quality figure | sample screen | Own code | Left out, not decided | `UI:app-views-supply.js:127`; Q4; Backlog :64 |
| Agreement types and calls for tender | Partial | Blanket orders and templates exist. No own types, no comparison of vendors' offers | sample screen | `purchase_alternative` for the comparison | Left out, not decided | `UI:app-views-supply.js:129,133`; Q1; `odoo:purchase_requisition/models/purchase_requisition.py:21-22`; Backlog :64 |
| Inventory performance report | Custom | All of it | sample screen | Own report | Not listed | `UI:app-views-supply.js:71`; Q4; `docs/research/2026-12-08-screen-inventory.md:186` |
| Run scheduler page | Partial | Odoo runs the scheduler on a timer; the menu to run it by hand shows only in developer mode | sample screen | Show the menu to managers | Left out, not decided | `UI:app-views-supply.js:190`; Backlog :64 |
| Location managed by an outside warehouse system | Custom | All of it | rule in the docs, label on screen | Own connector | Not listed | `UI:PRODUCT.md:74`, `UI:erp-modules.js:47` |
| Till extras: receipt beside "Paid", stock labels, till switcher, guests and amount on tables, bill preview, split pop-up | Partial | These six details; the till itself works | logic | Own code | **Planned**, v1.0.2 | `UI:pos.js:250-274,367-368`; Backlog :10-20 |
| Send the till receipt by WhatsApp | Partial | Email works; no WhatsApp | logic, simulated | `pos_sms` for SMS; a WhatsApp module | WhatsApp excluded | `UI:pos.js:36-39,253`; `odoo:point_of_sale/models/pos_order.py:1134`; Q1 |
| Kitchen: prep-time report, own stages, pick-up counter screen | Partial | These three; the Kitchen Display works | logic and sample screens | Own code | **Planned**, v1.0.2 | `UI:app-views-sales.js:296-302`; Backlog :52-60 |
| Online store: shop, product pages, bag, checkout, orders, branding | Free module | All of it. Sign-in by phone code needs own code | logic (**paused in the UI**) | `website_sale` with `website_sale_stock`, `website_sale_loyalty`, `website_sale_collect` | Not listed | `UI:storefront-model.js:11-46`, `UI:commerce-storefront-settings.js:1`, `UI:ROADMAP.md:17-20`; Q1 |
| Courier booking (EasyParcel rates, schedule, tracking) | Partial | Delivery methods and tracking numbers exist; no EasyParcel link | logic, simulated (**paused in the UI**) | Own connector on `delivery` | Not listed | `UI:commerce-shipping-model.js:1,177-243`; Q1 |

### Files, settings and account

| Feature | Status | What is missing | UI version | Closest route | Deliberate or planned | Sources |
|---|---|---|---|---|---|---|
| Documents app: folders, sharing, requests, file actions | Partial | Files attach to records only. Odoo Documents is Enterprise | sample screen | OCA `dms` 20.0 or `om_document` 20.0 (not tested) | Excluded | `UI:app-views-finance.js:328-340`; Q3; Base design :49; OCA page :58-60 |
| Audit log across all apps, with AI, system and person filter | Partial | Records keep their history, and Invoicing has an Audit Trail; no single log | logic | Own page | Not listed | `UI:audit-log.html:16`, `UI:PRODUCT.md:112`; Q4 |
| Search across pages, documents, contacts and messages | Partial | PROTO's search finds menus, not documents or message text | logic | Own command-palette provider | By design (REQ-11) | `UI:navigation-tools.js:67-95`; `docs/reference/tecbase-fsd.md:257` |
| Self sign-up | Custom | The Host sets up each Business and invites users | static | Own service outside Odoo | Excluded | `UI:signup.html:5`; Base design :51; `docs/decisions.md:299` |
| Guided set-up by business type | Partial | Settings has nine app switches; no wizard and no business templates. New modules are installed by the Host | logic | Own wizard over the switches | Host-only installs are decided | `UI:setup-modules.js:1-90`; `addons/tecbase/models/res_config_settings.py:7-17`; `docs/decisions.md:355` |
| TecBase plan and billing page | Custom | All of it | static, "Pricing to be decided" | Own service; Odoo Subscriptions is Enterprise | Excluded | `UI:billing.html:17-26`; Q2; Base design :51 |

## Already covered

These need no work, or only small differences in layout:

- CRM pipeline, quotations, orders, loyalty and gift cards; purchase; inventory with landed costs and expiry dates; customer invoices and vendor bills; expenses with approval (Q1, Q4).
- Point of Sale with tables, split payment and refunds; Kitchen Display with stations (`docs/reference/tecbase-fsd.md:336-350`).
- Team chat, channels and calls (Q4). Discuss is left off the Apps home on purpose (`addons/tecbase_theme/models/ir_ui_menu.py:4-9`).
- Dashboards, figure cards and the to-do strip (`docs/reference/tecbase-fsd.md:305-310`).
- Users, sales teams, import and export: real in PROTO, static previews in the UI (`UI:settings-users.html:16-17`, `UI:settings-teams.html:16`, `UI:settings-import.html:16-17`, `UI:settings-export.html:16`).
- Profile, notification settings and light or dark theme (`docs/reference/tecbase-fsd.md:257-261`).
- MyInvois modules are installed (Q1), but a real submission is not proved yet (`SPEC.md:109-110`).

## What the prototype has and the mock-up lacks

- A real server: many users, stored data and enforced access rights (`SPEC.md:74-88`).
- Server set-up in one line, updates, daily backup and restore (`docs/reference/tecbase-fsd.md:377`, `docs/decisions.md:159-171`).
- An Employees app with skills, a customer portal, self-ordering, two-factor login and passkeys (Q1: `hr`, `hr_skills`, `portal`, `pos_self_order`, `auth_totp`, `auth_passkey`).
- Dashboards built from spreadsheets (Q1: `spreadsheet_dashboard`).

## Not verified

- No missing module was installed or tried. "Free module" means that it is in the module list, not that it fits TecBase's theme.
- The third-party modules come from the OCA page of 2026-12-08. Their quality and their current versions were not checked again.
- Enterprise apps were judged by their placeholder in the module list (Q2), or by their absence from it (Q3), and by the two research pages of 2026-12-08.
- Whether an FPX or DuitNow provider accepts a given Malaysian Business, and whether its DuitNow is the QR kind, was not checked.
- Screens were compared from code, menus and docs. Neither product was clicked through for this page.
- `docs/research/2026-12-08-screen-inventory.md` is older than the Kitchen Display; where they differ, the database was used.

## Queries

All ran read-only on `tecbase_demo` on 2026-12-23.

- **Q1**: `select name, state from ir_module_module`: 134 modules are `installed`. `uninstalled` includes `im_livechat`, `rating`, `crm_livechat`, `mass_mailing`, `mass_mailing_sms`, `base_automation`, `website_sale`, `purchase_alternative`, `crm_iap_mine`, `pos_sms`, `payment_stripe`, `payment_xendit`, `payment_razorpay`, `payment_asiapay`, `payment_adyen`.
- **Q2**: the same table with `license`: `accountant`, `appointment`, `helpdesk`, `knowledge`, `marketing_automation`, `sale_subscription`, `sign`, `social`, `stock_barcode` and `voip` are `uninstallable` with licence OEEL-1, so Enterprise only.
- **Q3**: the same table has no row for `whatsapp`, `documents`, `ai`, `approvals`, `account_reports`, `account_asset`, `account_budget` or `account_followup`. `ir_model` has no WhatsApp, live chat, mailing, appointment, approval, knowledge, asset, budget or follow-up model.
- **Q4**: `ir_ui_menu`, full paths: Discuss (Call History, Canned Responses), Purchase / Vendor Performance, Expenses / To Approve and Invoicing / Audit Trail exist. Bank reconciliation, assets, budgets, statement reports and Inventory / Performance do not.
- **Q5**: `ir_act_window` with a binding model: "Send email" and "Send SMS" are bound to lists of records.
- **Q6**: `select code, active, is_live, is_published from payment_provider`: only `demo` is published; the live ones are `custom` (manual methods). `payment_method` has no DuitNow or FPX row.
