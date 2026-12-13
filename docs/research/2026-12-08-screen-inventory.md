# Screen inventory: TecBase UI prototype vs Odoo 20 Community

Date: 2026-12-08. Odoo 20.0-20261203 Community with demo data; the prototype is ngtechsolutions/tecbase-crm-ui, branch ui-update (its ODOO-MAPPING.md).

Corrections after the research (checked on the local Odoo):
- Odoo 20 Community has no app icon grid: its apps are a drop-down list (`web.NavBar.AppsMenu`). The Apps home is a new page (N), not "S for the grid".
- Dark mode: Community's web module passes `color_scheme` in the session info (`addons/web/models/ir_http.py:74-78`) and has the `web.assets_web_dark` bundle; only the user switch is missing. Dark mode is in v1: a switch (P) plus TecBase dark colours (S).
- `mysubscription` in the demo database comes from the Odoo image, not from TecBase.
- Rows marked S* become S: the Base installs sale_loyalty, delivery, stock_landed_costs, stock_picking_batch, purchase_requisition, product_expiry and the Variants setting.
- Rows marked E are not built in v1 (Enterprise only). The "Small extras" rows (Owed and Sales this year columns, Expenses My reports, Inventory per-day chart, field names in developer mode, chatter on many records) are later.

Summary (worker): 156 prototype menu rows of the 7 Base apps, plus login, Settings, user menu and Apps home, are classified against the live Odoo 20 (20.0-20261203) demo. Odoo 20 Community shows NO dark-mode switch. Biggest scope facts: (1) most list/form screens are S (Odoo has the menu); (2) about 40 rows are Enterprise-only (E), mostly Invoicing reports and Expenses; (3) 10 rows need a Community module that is not installed in the demo (S*); (4) pop-up forms need one global patch; (5) the Register till, login split panel, Apps home tiles and Inventory/Invoicing dashboards need P or N work.

## Method and limits
- Prototype side: ODOO-MAPPING.md (generated from the screen definitions), plus login.html, apps.html, apps-home.js, settings.html, profile.html, APPEARANCE.md.
- Odoo side: JSON-RPC on 8069 (ir.ui.menu, ir.module.module, ir.model, ir.actions.act_window) and the served web.assets_web bundle. I did NOT open screens in a browser, so "layout gaps" come from the prototype docs and what Odoo 20 does by default, not from side-by-side screenshots. Gaps marked "check" need a screenshot pass.
- Installed in the demo (relevant): crm, sale_management, sale_stock, point_of_sale, pos_restaurant, pos_self_order, purchase, purchase_stock, stock, stock_account, account, hr_expense, mail, base_import, mysubscription (custom). NOT installed: sale_loyalty, delivery, stock_landed_costs, stock_picking_batch (Wave included, check), purchase_requisition, product_expiry, pos_preparation_display.
- Codes: S = styles only (same Odoo menu and views, SCSS and the theme variables). P = OWL or QWeb patch. N = new page or component. E = Enterprise only, hide in v1. L = later. Two extras: S* = style only AFTER you install the Community module or switch on the setting. X = menu or XML data only, no front-end code (counts as S for theme scope).

## Global items (apply to every app)
| Item | Odoo 20 | How | Gap |
|---|---|---|---|
| G1 Every record form is a pop-up | Odoo opens forms full page (breadcrumb, record pager) | P (one patch: list/kanban open-record opens a FormViewDialog, or actions use target=new) | Odoo has no pop-up form by default. Prototype keeps stage bar, smart buttons, notebook and chatter inside the pop-up. Dialog needs a wide size and a scrolling chatter. Pager and breadcrumb are dropped. |
| G2 Control panel (search facets, Filters, Group by, Favorites, pager, view switcher, gear menu) | Same in web | S | Prototype gear menu has Import, Export all, Developer mode. Odoo has these in the actions menu or the debug menu. |
| G3 Bulk actions (Export, Archive, Duplicate, Delete, Multi-edit, Schedule activity, Chatter Send message / Log note) | Export, Archive, Duplicate, Delete exist. Multi-edit is inline editing. Schedule activity is in the actions menu when the model has mail.activity.mixin. | S for most. P for "Chatter on many records" (not in Odoo). | check |
| G4 Developer mode shows model.field under labels | Odoo debug mode shows field tooltips only | P (small) or L | |
| G5 Document chain (QT to SO to DO/INV to CN, PO to GRN to BILL) and the Effect column | Smart buttons and the chatter | L (as the brief says) | Odoo has the links as smart buttons. |

## Login, Apps home, user menu, Settings
| Prototype screen | Odoo 20 | How | Layout gaps |
|---|---|---|---|
| Login (login.html): brand panel on the left, email and password, Keep me signed in, Forgot password popover, "Preview account setup" | /web/login (web.login, auth_signup, auth_passkey installed) | P (QWeb inherit of web.login for the split panel) + S | Odoo has a centred card, no brand panel, no keep-signed-in tick. Forgot password is a page (/web/reset_password), not a popover. Odoo adds passkey and sign-up links. Drop Keep me signed in. |
| Signup | /web/signup (auth_signup) | S | check |
| Apps home (apps.html): Welcome, per-app tiles with live facts and AI staff badge, Settings shortcut groups (General, People, Apps, Inbox, Data) | Home menu (icon grid) | N for the tile with live facts. S for the grid. The AI badge is L. The Settings shortcut groups are L (they belong to Inbox settings). | Odoo tiles have no counts. |
| Top bar (brand, app switcher, account trigger with name and role) | Navbar | P (account trigger shows name and role) + S | check |
| User menu: availability (Online, Busy, Offline), Profile, Notification settings, Log out | Odoo 20 user menu items found in the bundle: Help (support), Shortcuts, Share, My Preferences, Install App, Log out, plus im_status (Online, Away, Offline, from mail) and mysubscription_user_menu | P (rename and reorder through the user_menuitems registry; Profile and Notification settings both open My Preferences) | No Busy status in Odoo (Online, Away, Do Not Disturb exist in mail; check). Appearance (Light, Dark, System) is in the prototype Profile page. See the dark-mode answer below. |
| Profile page (personal details, appearance, password, 2FA) | My Preferences form (res.users). Security tab has password, 2FA (auth_totp installed), passkeys. | S for the form. Appearance block is L (needs a dark theme first). | |
| Settings: General | Settings / General Settings (res.config.settings, app tabs and search) | S | Prototype is a page list on the left. Odoo is a tab list with search. |
| Settings: Members & permissions | Settings / Users & Companies / Users (also Groups, Companies) | S | |
| Settings: Teams | Sales teams (CRM / Configuration / Sales Teams) | S | |
| Settings: Tags | Contacts / Configuration / Contact Tags | S | |
| Settings: Import contacts, Export data | list Import and Export (base_import installed) | S | |
| Settings: Files | none in Community (Documents is Enterprise) | E | |
| Settings: Channels, Integrations, Website widgets, Contact fields, Lifecycle stages, Conversation settings, Saved replies, Calls | Inbox settings (out of scope) | L | |

## CRM
| Prototype screen | Odoo 20 menu | How | Gaps |
|---|---|---|---|
| Sales > My pipeline | CRM / Sales / My Pipeline | S | kanban card layout: prototype shows priority, tags, revenue. Same fields in Odoo. |
| Sales > My activities | CRM / Sales / My Activities | S | |
| Sales > My quotations | CRM / Sales / My Quotations | S | prototype has a custom page, Odoo uses the sale.order list |
| Sales > Teams | CRM / Sales / Teams | S | |
| Sales > Customers | CRM / Sales / Customers | S | Owed and Sales this year columns are prototype-only: P (computed fields) or L |
| Leads | CRM / Leads | S | Odoo shows it only when leads are on (here it exists) |
| Reporting > Forecast | CRM / Reporting / Forecast | S | |
| Reporting > Pipeline | CRM / Reporting / Pipeline | S | |
| Reporting > Leads | CRM / Reporting / Leads | S | |
| Reporting > Activities | CRM / Reporting / Activities | S | |
| Configuration > Settings | CRM / Configuration / Settings | S | |
| Configuration > Sales teams | CRM / Configuration / Sales Teams | S | |
| Configuration > Team members | CRM / Configuration / Teams Members | S | |
| Configuration > Activities > Activity types | CRM / Configuration / Activities / Activity Types | S | |
| Configuration > Activities > Activity plans | CRM / Configuration / Activities / Activity Plans | S | |
| Configuration > Recurring plans | CRM / Configuration / Recurring Plans | S | |
| Configuration > Pipeline > Stages | CRM / Configuration / Pipeline / Stages | S | |
| Configuration > Pipeline > Tags | CRM / Configuration / Pipeline / Tags | S | |
| Configuration > Pipeline > Lost reasons | CRM / Configuration / Pipeline / Lost Reasons | S | |
| Configuration > Lead generation > Lead mining requests | CRM / Configuration / Lead Generation / Lead Mining Requests (crm_iap_mine installed) | S | |

## Sales
| Prototype screen | Odoo 20 menu | How | Gaps |
|---|---|---|---|
| Orders > Quotations | Sales / Orders / Quotations | S (+ L for the document chain) | prototype custom page with tabs |
| Orders > Orders | Sales / Orders / Orders | S | |
| Orders > Services & material | Sales / Orders / Services & Material | S | |
| Orders > Customers | Sales / Orders / Customers | S | |
| To invoice > Orders to invoice | No menu in demo (Odoo normally has it under Sales / To Invoice; not present here) | X (menu on the Orders action with the invoice_status filter) | check why it is missing: group or setting |
| To invoice > Orders to upsell | none | X | same |
| Products > Products | Sales / Products / Products | S | |
| Products > Attributes | Sales / Products / Attributes | S | |
| Products > Pricelists | Sales / Products / Pricelists | S | |
| Products > Product variants | none (needs the Variants setting) | S* | |
| Products > Discounts & loyalty | none (sale_loyalty not installed) | S* | |
| Products > Gift cards & eWallet | none (sale_loyalty) | S* | |
| Reporting > Sales | Sales / Reporting / Sales | S | |
| Reporting > Salespersons | Sales / Reporting / Salespersons | S | |
| Reporting > Products | Sales / Reporting / Products | S | |
| Reporting > Customers | Sales / Reporting / Customers | S | |
| Configuration > Settings | Sales / Configuration / Settings | S | |
| Configuration > Teams | Sales / Configuration / Teams | S | |
| Configuration > Deliveries | none (delivery not installed) | S* | |
| Configuration > Payments > Payment providers | Sales / Configuration / Payments | S | |
| Configuration > Payments > Payment methods | no separate menu in demo | X | check |
| Configuration > Sales orders > Templates | Sales / Configuration / Sales Orders / Templates | S | |
| Configuration > Sales orders > Headers/footers | Sales / Configuration / Sales Orders / Headers/Footers | S | |
| Configuration > Sales orders > Tags | none (crm.tag menu is in CRM) | X | |
| Configuration > Sales orders > Payment terms | only Invoicing / Configuration / Invoicing / Payment Terms | X | |
| Configuration > Products > Product categories | only Inventory / Configuration / Products / Categories | X | |
| Configuration > Products > Product tags | none | X | |
| Configuration > Products > Units of measure | only Inventory / Configuration / Products / Units & Packagings | X | |
| Configuration > Customers > Tags | Contacts / Configuration / Contact Tags | S | |
| Configuration > Customers > Import customers | list Import | S | |

## Point of Sale (with restaurant)
| Prototype screen | Odoo 20 menu | How | Gaps |
|---|---|---|---|
| Dashboard | Point of Sale / Dashboard | S | prototype card: Continue selling or Open register, shop or restaurant type. Same in Odoo. |
| Register (pos.html) | Opens the POS app (/pos/ui, its own OWL bundle point_of_sale.assets_prod) | S through POS SCSS variables, plus P | Different bundle from the backend theme: needs its own theme file. Prototype: several orders at once as chips, number pad layout, customer note per line. Odoo: order tabs only in restaurant mode. check |
| Open register / Close register / Cash in or out | POS opening popup, closing popup, Cash In/Out | S + P | prototype blocks close when orders are open (Odoo does not): L |
| Payment screen (split, cash rounding, tips, QR) | POS payment screen | S + P | DuitNow QR method: config only (X) |
| Receipt | POS receipt screen | S (P for the WhatsApp send: L) | |
| Orders (till list) | POS ticket screen | S | |
| Floor plan, order for a table, split, transfer, bill, takeaway | pos_restaurant floor screen (installed) | S + P | Prototype shows kitchen state per table (cooking, ready, waiting 15+ min). Odoo does not without the Kitchen Display: P or L. |
| Orders > Orders | Point of Sale / Orders / Orders | S | |
| Orders > Sessions | Point of Sale / Orders / Sessions | S | |
| Orders > Payments | Point of Sale / Orders / Payments | S | |
| Orders > Consolidated invoices | Point of Sale / Orders / Consolidated Invoice | S | |
| Orders > Customers | Point of Sale / Orders / Customers | S | |
| Products > Products | Point of Sale / Products / Products | S | |
| Products > Combo choices | Point of Sale / Products / Combo Choices | S | |
| Products > Pricelists | Point of Sale / Products / Pricelists | S | |
| Products > Product variants | none (Variants setting) | S* | |
| Products > Discounts & loyalty | none (loyalty module) | S* | |
| Products > Gift cards & eWallet | none (loyalty module) | S* | |
| Reporting > Orders | Point of Sale / Reporting / Orders | S | |
| Reporting > Sales details | Point of Sale / Reporting / Sales Details | S | Odoo opens a wizard that prints a PDF. Prototype shows a list: P or L. |
| Reporting > Session report | Point of Sale / Reporting / Session Report | S | |
| Configuration > Settings | Point of Sale / Configuration / Settings | S | |
| Configuration > Payment methods | Point of Sale / Configuration / Payment Methods | S | |
| Configuration > Presets | Point of Sale / Configuration / Presets | S | |
| Configuration > Printers | Point of Sale / Configuration / Printers | S | |
| Configuration > Coins/bills | Point of Sale / Configuration / Coins/Bills | S | |
| Configuration > Floor plans | Point of Sale / Configuration / Floor Plans | S (floor editor on the table: P) | prototype drag-and-drop editor is in the till. Odoo has its own edit mode in the POS. check |
| Configuration > Note models | Point of Sale / Configuration / Note Models | S | |
| Configuration > Points of sale | none as a separate menu in demo (the Settings page and Dashboard cover it) | X | check |
| Configuration > Products > PoS product categories | Point of Sale / Configuration / Products / PoS Product Categories | S | |
| Configuration > Products > Attributes | Point of Sale / Configuration / Products / Attributes | S | |
| Configuration > Products > Product tags | Point of Sale / Configuration / Products / Product Tags | S | |
| Configuration > Products > Courses | Point of Sale / Configuration / Products / Courses | S | |
| Configuration > Taxes | Point of Sale / Configuration / Taxes | S | |
Out of scope: Kitchen Display screen (pos_preparation_display not installed in demo).

## Purchase
| Prototype screen | Odoo 20 menu | How | Gaps |
|---|---|---|---|
| Orders > Requests for quotation | Purchase / Orders / Requests for Quotation | S | |
| Orders > Purchase orders | Purchase / Orders / Purchase Orders | S (+ L chain) | |
| Orders > Vendors | Purchase / Orders / Vendors | S | |
| Orders > Purchase agreements | none (purchase_requisition not installed) | S* | |
| Products > Products | Purchase / Products / Products | S | |
| Products > Product variants | none (Variants setting) | S* | |
| Reporting > Purchase | Purchase / Reporting / Purchase | S | |
| Reporting > Vendor performance | none (Odoo 20 puts it inside the Purchase report filters) | X or L | |
| Configuration > Settings | Purchase / Configuration / Settings | S | |
| Configuration > Vendor pricelists | Purchase / Configuration / Vendor Pricelists | S | |
| Configuration > Agreement types | none (purchase_requisition) | S* | |
| Configuration > Products > Attributes | Purchase / Configuration / Products / Attributes | S | |
| Configuration > Products > Categories | Purchase / Configuration / Products / Categories | S | |
| Configuration > Products > Units & packagings | Purchase / Configuration / Products / Units & Packagings | S | |

## Inventory
| Prototype screen | Odoo 20 menu | How | Gaps |
|---|---|---|---|
| Overview | Inventory / Overview | S (P for the per-day done graph) | prototype card has a "done per day this week" bar chart and a favourite star. Odoo 20 card shows counts and a graph: check. |
| Operations > Transfers > Receipts | Inventory / Operations / Transfers / Receipts | S (+ L chain) | |
| Operations > Transfers > Deliveries | Inventory / Operations / Transfers / Deliveries | S | |
| Operations > Transfers > Internal | Inventory / Operations / Transfers / Internal | S | |
| Operations > Jobs > Batch transfers | Inventory / Operations / Jobs / Batch Transfers | S | menu exists although stock_picking_batch is not on the installed list; check |
| Operations > Jobs > Wave transfers | none | S* (stock_picking_batch, check) | |
| Operations > Adjustments > Physical inventory | Inventory / Operations / Adjustments / Physical Inventory | S | |
| Operations > Adjustments > Scrap | Inventory / Operations / Adjustments / Scrap | S | |
| Operations > Procurement > Replenishment | Inventory / Operations / Procurement / Replenishment | S | |
| Operations > Procurement > References | Inventory / Operations / Procurement / References | S | |
| Operations > Procurement > Run scheduler | Inventory / Operations / Procurement: run scheduler | S | Odoo shows a wizard |
| Operations > Procurement > Landed costs | none (stock_landed_costs) | S* | |
| Products > Products | Inventory / Products / Products | S | |
| Products > Lots / serial numbers | Inventory / Products / Lots / Serial Numbers | S | |
| Products > Packages | Inventory / Products / Packages | S | |
| Products > Product variants | none (Variants setting) | S* | |
| Reporting > Stock | Inventory / Reporting / Stock | S | |
| Reporting > Stock by location | Inventory / Reporting / Stock by Location | S | |
| Reporting > Moves history | Inventory / Reporting / Moves History | S | |
| Reporting > Moves analysis | Inventory / Reporting / Moves Analysis | S | |
| Reporting > Valuation adjustments | Inventory / Reporting / Valuation Adjustments | S | |
| Reporting > Returns | Inventory / Reporting / Returns | S | |
| Reporting > Performance | none | E | |
| Configuration > Settings | Inventory / Configuration / Settings | S | |
| Configuration > Warehouse management > Warehouses | .../Warehouses | S | |
| ... > Operation types | .../Operations Types | S | |
| ... > Locations | .../Locations | S | |
| ... > Routes | .../Routes | S | |
| ... > Rules | .../Rules | S | |
| ... > Storage categories | .../Storage Categories | S | |
| ... > Putaway rules | .../Putaway Rules | S | |
| Configuration > Products > Categories | Inventory / Configuration / Products / Categories | S | |
| Configuration > Products > Attributes | .../Attributes | S | |
| Configuration > Products > Units & packagings | .../Units & Packagings | S | |
| Configuration > Products > Barcode nomenclatures | .../Barcode Nomenclatures | S | |
| Configuration > Products > Reordering rules | no menu (Replenishment is the same model) | X | |
| Configuration > Delivery > Delivery methods | none (delivery module) | S* | |
| Configuration > Delivery > Package types | Inventory / Configuration / Delivery / Package Types | S | |
| Configuration > Delivery > Zip prefixes | none (delivery module) | S* | |
| Configuration > Reporting > Manage printers | none | E | |

## Invoicing (prototype app name: Accounting)
| Prototype screen | Odoo 20 menu | How | Gaps |
|---|---|---|---|
| Dashboard | Invoicing / Dashboard | S (P if the prototype's To-do strip is wanted) | Odoo 20 CE has journal cards. Prototype adds bank "Reconcile N items" and Tax return strip: E. |
| Customers > Invoices | Invoicing / Customers / Invoices | S (+ L chain) | |
| Customers > Credit notes | Invoicing / Customers / Credit Notes | S | |
| Customers > Payments | Invoicing / Customers / Payments | S | |
| Customers > Follow-up reports | none | E | |
| Customers > Products | Invoicing / Customers / Products | S | |
| Customers > Customers | Invoicing / Customers / Customers | S | |
| Vendors > Bills | Invoicing / Vendors / Bills | S | |
| Vendors > Refunds | Invoicing / Vendors / Refunds | S | |
| Vendors > Payments | Invoicing / Vendors / Payments | S | |
| Vendors > Employee expenses | none (hr.expense.sheet does not exist in Odoo 20) | X (link to Expenses) or L | |
| Vendors > Products | Invoicing / Vendors / Products | S | |
| Vendors > Vendors | Invoicing / Vendors / Vendors | S | |
| Accounting > Transactions > Journal entries | Invoicing / Accounting / Transactions / Journal Entries | S | |
| Accounting > Transactions > Analytic items | .../Analytic Items | S | |
| Accounting > Closing > Secure entries | Invoicing / Accounting / Closing / Secure Entries | S | |
| Accounting > Closing > Lock dates | no menu, no account.change.lock.date model in Odoo 20 (lock dates are company fields in Settings) | X (open Settings) | |
| Accounting > Actions > Bank reconciliation | none (account.bank.statement.line exists, no bank rec UI) | E | |
| Accounting > Management > Assets | none | E | |
| Accounting > Management > Budgets | none | E | |
| Review > Control > Journal items | Invoicing / Review / Control / Journal Items | S | |
| Review > Control > Audit trail | Invoicing / Review / Control / Audit Trail | S | |
| Reporting > Statement reports > Balance sheet, Profit and loss, Cash flow, Executive summary (4 rows) | parent "Statement Reports" has no leaf menus | E | |
| Reporting > Taxes & fiscal > Tax return | parent only | E | |
| Reporting > Audit reports > General ledger, Trial balance, Journal audit (3 rows) | none | E | |
| Reporting > Partner reports > Partner ledger, Aged receivable, Aged payable (3 rows) | parent "Partner Reports" has no leaves | E | |
| Reporting > Management > Invoice analysis | Invoicing / Reporting / Management / Invoice Analysis | S | |
| Reporting > Management > Cashflow analysis | Invoicing / Reporting / Management / Cashflow Analysis | S | |
| Reporting > Management > Analytic report | Invoicing / Reporting / Management / Analytic Report | S | |
| Reporting > Management > Depreciation schedule, Deferred revenue, Deferred expenses (3 rows) | none | E | |
| Reporting > Management > Business reports | none | L (custom page) | |
| Configuration > Settings | Invoicing / Configuration / Settings | S | |
| Configuration > Online payments | Invoicing / Configuration / Online Payments | S | |
| Configuration > Accounting > Chart of accounts | .../Accounting / Chart of Accounts | S | |
| ... > Taxes | .../Taxes | S | |
| ... > Journals | .../Journals | S | |
| ... > Reporting | stub menu, no action | E | |
| ... > Currencies | .../Currencies | S | |
| ... > Fiscal positions | .../Fiscal Positions | S | |
| ... > Multi-ledger | .../Multi-Ledger | S | |
| ... > Tax groups | .../Tax Groups | S | |
| ... > Rounding methods | .../Rounding Methods | S | |
| Configuration > Invoicing > Payment terms | .../Invoicing / Payment Terms | S | |
| ... > EDI proxy users | .../EDI Proxy Users | S | |
| ... > Incoterms | .../Incoterms | S | |
| ... > Product categories | .../Product Categories | S | |
| ... > Follow-up levels | none | E | |
| Configuration > Analytic accounting > Analytic distribution models | .../Analytic Distribution Models | S | |
| ... > Analytic accounts | .../Analytic Accounts | S | |
| ... > Analytic plans | .../Analytic Plans | S | |
| Configuration > Banks > Bank accounts | only Contacts / Configuration / Bank Accounts | X | |
| Configuration > Banks > Reconciliation models | none | E | |
| Configuration > Management > Asset models | none | E | |

## Expenses
| Prototype screen | Odoo 20 menu | How | Gaps |
|---|---|---|---|
| My expenses > My expenses | Expenses / My Expenses / My Expenses | S | |
| My expenses > My reports | none: Odoo 20 has no hr.expense.sheet (expense reports are gone) | P or L | The prototype's report flow (Submit, Approve, Post, Pay) does not map. Odoo 20 works on hr.expense records. check |
| Expense reports > To approve | none as menu; action "Expenses to Approve" exists | X | |
| Expense reports > To post | Expenses / My Expenses / Expenses to Process (stage filter) | X | |
| Expense reports > To pay | same menu, filter | X | |
| Expense reports > All reports | Expenses / My Expenses / Expenses to Process | X | |
| Reporting | Expenses / Reporting / Expenses Analysis | S | |
| Configuration > Settings | Expenses / Configuration / Settings | S | |
| Configuration > Expense categories | Expenses / Configuration / Expense Products | S | |
(The two Odoo menus Activity Types and Expenses to Process have no prototype twin except as above.)

## Contacts
(Added in run 6, D16. Odoo paths are under odoo/addons/; prototype paths are in the prototype repo. The prototype has no Contacts or Employees app: its contacts.html is the Inbox's "Customers" list. Employees has no prototype page, so its rows get the look only.)
| Prototype screen | Odoo 20 | How | Layout gaps |
|---|---|---|---|
| Directory list: All contacts view, search, table, 25 per page (contacts.html:15-24, "Customers" title, filter in contacts-demo.js:63-70) | Contacts / Contacts. Menu `contacts.res_partner_menu_contacts` (contacts/views/contact_views.xml:94), action `contacts.action_contacts` (:52, res.partner, list, kanban, form, hierarchy, activity) | S | The prototype is a respond.io-style list (Channel(s), Conversation Status, Last Message, Assignee). Odoo opens on the kanban cards, with a list switch. Odoo has a company or person type and a hierarchy view, and the prototype has neither. Odoo has no Channel(s) or Conversation Status columns: P or L. |
| Blocked view (contacts.html:18, `ct-blocked`) | none. Odoo has no blocked contact. Closest: Archived filter, or Marketing blacklist (mail.blacklist) | P or L | Block is a prototype flag (contacts-demo.js:64). Map it to archive (active) or to the blacklist, and decide first. |
| Columns picker and Export (contacts.html:19, :27, :29) | Same menu `res_partner_menu_contacts` / action `action_contacts`: optional-columns toggle in the list, Export in the actions menu | S | Prototype export is a disabled preview dialog. |
| Segment select and New segment (contacts.html:20, :28) | Same menu: Filters and Favorites ("Save current search") | S | The five prototype segments become saved filters (X data). They are not Odoo segments. |
| Advanced filters, activity filter (contacts.html:21) | Same menu: custom filter domain editor | S | Prototype has time fields only (Created At, Last Interaction Time). Odoo's editor is general. |
| Bulk bar: Assign to, Add tag (contacts.html:22, contacts-demo.js:157) | Same menu: list multi-edit (Salesperson, Tags) and the actions menu | S | Prototype bar is above the table. Odoo shows a selection bar on the list. |
| Add contact: New contact drawer (contacts.html:15, :26) | Same action, New button, `base.view_partner_form` (contact_views.xml:80) | P (G1 pop-up) + S | Prototype has first and last name and a MY +60 phone select. Odoo has one Name field, a Company or Individual switch and Address. Prototype Create is disabled (preview). Odoo form is full page. |
| Contact profile drawer, Details tab (contacts.html:30, opened by ?contact=, contacts-demo.js:133) | Same action, form view | P (G1 pop-up) + S | Odoo form has smart buttons and tabs (Contacts & Addresses, Sales & Purchase). Notes, custom fields and the Activity tab are in the chatter and Settings. Check. |
| Contact profile, Conversation history tab and Open conversation (contacts.html:30, contacts-demo.js:121-124, :165) | none. Odoo has chatter on the partner, not a conversation view | L | The thread links to the Inbox (inbox-demo.js:228). Stay prototype-only until Inbox is wired. |
| Import link, Contact fields link, Manage tags link (contacts.html:15, :18) | Import: list Import (base_import). Contact fields: no menu (Studio only): see Settings table, L | S for Import, L for Contact fields | |
| Settings: Tags (settings-tags.html) | Contacts / Configuration / Contact Tags. Menu `contacts.menu_partner_category_form` (contact_views.xml:106), action `base.action_partner_category_form` (base/views/res_partner_views.xml:556) | S | Already in the Settings table above. List here once. |
| none | Contacts (app root). Menu `contacts.menu_contacts` (contact_views.xml:88, no action) | S (Apps entry) | Prototype has no Contacts app tile in this checkout (see Open points). |
| none | Contacts / Configuration / Industries. Menu `res_partner_industry_menu` (contact_views.xml:111), action `base.res_partner_industry_action` (base/views/res_partner_views.xml:611) | S | |
| none | Contacts / Configuration / Bank Accounts (debug mode only, group_no_one). Menu `menu_action_res_partner_bank_form` (contact_views.xml:115), action `base.action_res_partner_bank_account_form` (base/views/res_partner_bank_views.xml:94) | S | The Invoicing row "Banks > Bank accounts" points here. |
| none | Contacts / Configuration / Localization / Countries. Menu `menu_country_partner` (contact_views.xml:127), action `base.action_country` (base/views/res_country_views.xml:87) | S | Parent `menu_localisation` is at :121, no action. |
| none | Contacts / Configuration / Localization / Fed. States. Menu `menu_country_state_partner` (contact_views.xml:132), action `base.action_country_state` (base/views/res_country_state_views.xml:46) | S | |
| none | Contacts / Configuration / Localization / Cities. Menu `menu_res_city` (contact_views.xml:137), action `base_address_extended.action_res_city_tree` (base_address_extended/views/res_city_view.xml:52) | S | |
| none | Contacts / Configuration / Localization / Country Group. Menu `menu_country_group` (contact_views.xml:142), action `base.action_country_group` (base/views/res_country_group_views.xml:34) | S | Parent Configuration `res_partner_menu_config` is at :100 (group_system), no action. |

## Employees
Prototype has no Employees page. In the prototype an employee appears only as the Employee column of Expenses and the Cashier column of POS orders (ODOO-MAPPING.md:589, :410). Every row below is S (the shared look only).

| Prototype screen | Odoo 20 | How | Layout gaps |
|---|---|---|---|
| none | Employees (app root). Menu `hr.menu_hr_root` (hr/views/hr_views.xml:4, no action) | S | No Employees tile in the prototype (see Open points). |
| none | Employees / Human Resources. Menu `menu_hr_main` (hr/views/hr_views.xml:11), no action | S | Parent only. |
| none | Employees / Management (group_hr_user). Menu `menu_hr_employee_payroll` (hr/views/hr_views.xml:17), action `hr.open_view_employee_list_my` (hr/views/hr_employee_views.xml:763) | S | No prototype twin. Odoo opens kanban cards, then a full-page form: G1 applies. |
| none | Employees / Directory. Menu `menu_hr_employee` (hr/views/hr_views.xml:25), action `hr.hr_employee_public_action` (hr/views/hr_employee_public_views.xml:249) | S | |
| none | Employees / Departments. Menu `menu_hr_department_kanban` (hr/views/hr_views.xml:39), action `hr.hr_department_kanban_action` (hr/views/hr_department_views.xml:206) | S | |
| none | Employees / Reporting / Skills Inventory. Parent `hr_menu_hr_reports` (hr/views/hr_views.xml:32). Menu `hr_skills.hr_employee_skill_inventory_report_menu` (hr_skills/report/hr_employee_skill_report_views.xml:88), action `hr_employee_skill_report_action` (:62) | S | |
| none | Employees / Learning / Certifications. Menu `hr_skills.hr_certification_menu` (hr_skills/views/hr_views.xml:616), server action `action_server_hr_employee_skill_certification` (:580). Parent `hr_skill_learning_menu` (:609) | S | Server action, so check the first view. |
| none | Employees / Learning / Training Attendances. Menu `hr_skills.menu_learnings_training_attendances` (hr_skills/views/hr_views.xml:623), action `hr_resume_lines_training_action` (:314) | S | |
| none | Employees / Configuration / Settings (group_system). Menu `hr.hr_menu_configuration` (hr/views/res_config_settings_views.xml:91), action `hr_config_settings_action` (:84) | S | Parent Configuration `menu_human_resources_configuration` at hr/views/hr_views.xml:45 (group_hr_manager). |
| none | Employees / Configuration / Employee / Onboarding / Offboarding. Menu `menu_config_plan_plan` (hr/views/hr_views.xml:58), action `hr.mail_activity_plan_action` (hr/views/mail_activity_plan_views.xml:67) | S | Parent `menu_config_employee` at :52. |
| none | Employees / Configuration / Employee / Employee Types. Menu `menu_view_hr_contract_type` (hr/views/hr_views.xml:65), action `hr.hr_contract_type_action` (hr/views/hr_employee_type_views.xml:41) | S | |
| none | Employees / Configuration / Employee / Work Locations. Menu `menu_hr_work_location_tree` (hr/views/hr_views.xml:72), action `hr_work_location_action` (hr/views/hr_work_location_views.xml:44) | S | |
| none | Employees / Configuration / Employee / Departure Reasons. Menu `menu_hr_departure_reason_tree` (hr/views/hr_views.xml:78), action `hr_departure_reason_action` (hr/views/hr_departure_reason_views.xml:30) | S | |
| none | Employees / Configuration / Employee / Tags (debug mode only, group_no_one). Menu `menu_view_employee_category_form` (hr/views/hr_views.xml:84), action `open_view_categ_form` (hr/views/hr_employee_category_views.xml:28) | S | |
| none | Employees / Configuration / Employee / Skill Types. Menu `hr_skills.hr_skill_type_menu` (hr_skills/views/hr_views.xml:601), action `hr_skill_type_action` (:344) | S | |
| none | Employees / Configuration / Time Management / Working Schedules. Menu `menu_resource_calendar_view` (hr/views/hr_views.xml:98; parent `menu_config_working_times` :92), action `resource.action_resource_calendar_form` (resource/views/resource_calendar_views.xml:103) | S | |
| none | Employees / Configuration / Recruitment / Job Positions. Menu `menu_view_hr_job` (hr/views/hr_views.xml:111; parent `menu_config_recruitment` :105), action `hr.action_hr_job` (hr/views/hr_job_views.xml:108) | S | |
| none | Employees / Configuration / Recruitment / Contract Templates (group_hr_manager). Menu `menu_hr_employee_contract_templates` (hr/views/hr_views.xml:117), action `action_hr_contract_templates` (hr/views/hr_contract_template_views.xml:80) | S | |
| none | Employees / Configuration / Resume / Sections. Menu `hr_skills.hr_resume_line_type_menu` (hr_skills/views/hr_views.xml:334; parent `menu_human_resources_configuration_resume` :327), action `hr_resume_type_action` (:238) | S | |

## Dark mode in Odoo 20 Community
No. Community shows no dark-mode switch.
- addons/web/static/src/webclient/user_menu/user_menu_items.js registers only support (Help), shortcuts, separator, preferences (My Preferences), install_pwa, log_out and share_url. Mail adds im_status and the demo adds mysubscription_user_menu. No colour-scheme item. I read this from the running bundle (http://127.0.0.1:8069/web/assets/90f2f00/web.assets_web.min.js), not from GitHub 20.0.
- The code only reads a cookie: cookie.get("color_scheme") in the graph and journal dashboard graph fields (@web/views/fields/journal_dashboard_graph), the html_editor prism bundle (assets_prism_dark) and the diff view. 19 reads, 0 writes (no cookie.set("color_scheme")). The Community CSS has only a few .dark rules (e.g. the OverlayScrollbars theme).
- res.users has no colour-scheme field (only color, an integer).
- From my memory, not verified here: the switch and the dark SCSS ship in web_enterprise. A dark TecBase theme therefore needs the user-menu item (P), the cookie, and a dark SCSS variable set (N). It is L for v1.

## Open checks (not verified)
1. Pixel layout of Odoo screens vs the prototype (no screenshots compared).
2. Why Sales / To Invoice menus are missing in the demo.
3. Whether Wave transfers come with stock_picking_batch (the Batch menu exists though the module is not in the installed list).
4. Expenses 20 flow versus the prototype report flow.
5. The POS Register layout gaps need a screenshot pass.
