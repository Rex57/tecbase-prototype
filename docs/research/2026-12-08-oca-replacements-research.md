# OCA and open-source replacements for Odoo Enterprise apps, and the 20.0 or 19.0 choice

Status: draft. Date: 2026-12-08.

## Summary

1. Odoo 20.0 is out: the `[REL] 20.0` commit is dated 2026-09-17. It needs Python 3.12 to 3.14 and PostgreSQL 16 or later.
2. The official Docker Hub image has `odoo:20.0` (also `20`, `latest`) for amd64 and arm64. Apple's `container` CLI can run it on this arm64 Mac.
3. OCA support for 20.0 is thin. Across 216 non-localization OCA repos, 226 modules are installable on 20.0, 1449 on 19.0, 2827 on 18.0.
4. On 20.0 the OCA has only document management (`dms`), the full-screen menu (`web_responsive`), and some accounting helpers.
5. On 20.0 the OCA has no WhatsApp, booking, helpdesk, AI, bank reconciliation, statement import, financial reports, assets or budgets yet.
6. On 19.0 the OCA covers all of these, except kitchen display, POS table booking, marketing automation and app grouping.
7. Kitchen display and POS table booking have no OCA module in 18.0, 19.0 or 20.0. Cybrosys (CybroAddons, LGPL-3) has both for 18.0 to 20.0.
8. Community `point_of_sale`/`pos_restaurant` 20.0 has preparation (kitchen) printers, an order printer switch and courses. It has no kitchen screen.
9. Non-OCA vendors (Odoo Mates, Cybrosys, MuK) already ship free 20.0 modules for accounting, WhatsApp, helpdesk, documents and AI.
10. Facts point to 19.0 if you want OCA-only replacements today. 20.0 is possible only with non-OCA modules for most gaps.

## Question 1: Open-source replacements per Enterprise feature

Columns 20.0/19.0/18.0 show whether the module folder exists in that branch (from the git trees API), with the manifest version.
"Licence", "Dev status" and "Installable" come from `__manifest__.py` of the newest branch where the module is installable.
"Last commit" is the newest commit on the module folder in that branch.
OCA modules without `development_status` show "not set". Non-OCA modules do not use this key.

| Enterprise feature | Repo / module | Licence | Dev status | Installable | 20.0 | 19.0 | 18.0 | Last commit (branch) | What it does NOT cover |
|---|---|---|---|---|---|---|---|---|---|
| Kitchen Display | [CybroOdoo/CybroAddons](https://github.com/CybroOdoo/CybroAddons) / [`pos_kitchen_screen_odoo`](https://github.com/CybroOdoo/CybroAddons/tree/20.0/pos_kitchen_screen_odoo) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.1.0.0) | yes (v19.0.1.0.0) | yes (v18.0.1.2.0) | 2026-11-06 (20.0) | Not OCA. Its description lists stages Cooking/Ready/Completed, one kitchen screen per POS filtered by category, and preparation countdowns. No customer-facing order-status screen is described. |
| Kitchen Display | [CybroOdoo/CybroAddons](https://github.com/CybroOdoo/CybroAddons) / [`pos_direct_kitchen_print`](https://github.com/CybroOdoo/CybroAddons/tree/20.0/pos_direct_kitchen_print) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.1.0.0) | yes (v19.0.1.0.0) | yes (v18.0.1.0.0) | 2026-11-16 (20.0) | Printing only, no screen. It sends kitchen tickets through PrintNode, a third-party cloud print service. |
| WhatsApp | [OCA/mail](https://github.com/OCA/mail) / [`mail_gateway_whatsapp`](https://github.com/OCA/mail/tree/19.0/mail_gateway_whatsapp) | AGPL-3 | not set | True (default) | no | yes (v19.0.1.0.1) | no | 2026-11-19 (19.0) | Not in 20.0. README badge: Beta. Needs a Meta App and a public webhook URL. Roadmap lists template variables and template buttons as missing. Broadcast is not described. |
| WhatsApp | [OCA/mail](https://github.com/OCA/mail) / [`mail_gateway`](https://github.com/OCA/mail/tree/20.0/mail_gateway) | AGPL-3 | not set | True (default) | yes (v20.0.1.0.0) | yes (v19.0.1.2.2) | no | 2026-11-20 (20.0) | Technical base only. In 20.0 there is no WhatsApp gateway module on top of it yet. |
| WhatsApp | [OCA/social](https://github.com/OCA/social) / [`mail_gateway_whatsapp`](https://github.com/OCA/social/tree/18.0/mail_gateway_whatsapp) | AGPL-3 | not set | True (default) | no | no | yes (v18.0.2.2.2) | 2026-12-03 (18.0) | 18.0 copy. For 19.0 the module moved to OCA/mail. |
| WhatsApp | [odoomates/odooapps](https://github.com/odoomates/odooapps) / [`om_whatsapp`](https://github.com/odoomates/odooapps/tree/20.0/om_whatsapp) | LGPL-3 | n/a (not OCA) | True (default) | yes (v2.0.1) | yes (v1.0) | yes (v1.0.1) | 2026-12-01 (20.0) | Not OCA. Manifest: Cloud API, templates with PDFs, automation rules, conversations in Discuss. Broadcast is not stated (UNVERIFIED). |
| WhatsApp | [odoomates/odooapps](https://github.com/odoomates/odooapps) / [`om_whatsapp_base`](https://github.com/odoomates/odooapps/tree/20.0/om_whatsapp_base) | LGPL-3 | n/a (not OCA) | True (default) | yes (v2.0.1) | yes (v1.1) | yes (v1.1) | 2026-12-01 (20.0) | Base for om_whatsapp (templates, click to chat, message log). In 20.0 it also needs om_social_base. |
| WhatsApp | [CybroOdoo/CybroAddons](https://github.com/CybroOdoo/CybroAddons) / [`whatsapp_mail_messaging`](https://github.com/CybroOdoo/CybroAddons/tree/20.0/whatsapp_mail_messaging) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.1.0.0) | yes (v19.0.1.0.0) | yes (v18.0.1.0.0) | 2026-09-22 (20.0) | Uses WhatsApp Web share links, not the Cloud API. No inbound inbox, no templates. |
| Appointments | [OCA/calendar](https://github.com/OCA/calendar) / [`resource_booking`](https://github.com/OCA/calendar/tree/19.0/resource_booking) | AGPL-3 | Production/Stable | True | no | yes (v19.0.1.0.2) | yes (v18.0.1.0.14) | 2026-11-11 (19.0) | Not in 20.0. Staff create the booking; the customer gets an email link to pick a slot (README USAGE). No public self-service booking page is described. |
| Appointments | [OCA/sale-workflow](https://github.com/OCA/sale-workflow) / [`sale_resource_booking`](https://github.com/OCA/sale-workflow/tree/19.0/sale_resource_booking) | AGPL-3 | Beta | True (default) | no | yes (v19.0.1.0.0) | yes (v18.0.1.0.0) | 2026-11-10 (19.0) | Links bookings to sale orders only. Not in 20.0. |
| Appointments | [OCA/e-commerce](https://github.com/OCA/e-commerce) / [`website_sale_resource_booking`](https://github.com/OCA/e-commerce/tree/19.0/website_sale_resource_booking) | AGPL-3 | Beta | True (default) | no | yes (v19.0.1.0.1) | no | 2026-09-15 (19.0) | Shop products that create bookings, with pre-booking timeout. 19.0 only. |
| POS table booking | [CybroOdoo/CybroAddons](https://github.com/CybroOdoo/CybroAddons) / [`table_reservation_in_pos`](https://github.com/CybroOdoo/CybroAddons/tree/20.0/table_reservation_in_pos) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.1.0.0) | yes (v19.0.1.0.0) | yes (v18.0.1.0.0) | 2026-10-23 (20.0) | Not OCA. Staff reserve and unreserve tables from the POS floor plan. Online booking needs the next module. Licence changed from AGPL-3 (18/19) to LGPL-3 (20). |
| POS table booking | [CybroOdoo/CybroAddons](https://github.com/CybroOdoo/CybroAddons) / [`table_reservation_on_website`](https://github.com/CybroOdoo/CybroAddons/tree/20.0/table_reservation_on_website) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.1.0.0) | yes (v19.0.1.0.0) | no | 2026-11-10 (20.0) | Not OCA. Website table booking; needs website_sale and sale_management. |
| Accounting | [OCA/account-reconcile](https://github.com/OCA/account-reconcile) / [`account_reconcile_oca`](https://github.com/OCA/account-reconcile/tree/19.0/account_reconcile_oca) | AGPL-3 | not set | True (default) | no | yes (v19.0.1.1.3) | yes (v18.0.1.4.2) | 2026-11-11 (19.0) | Bank reconciliation widget. Not in 20.0. |
| Accounting | [OCA/account-reconcile](https://github.com/OCA/account-reconcile) / [`account_statement_base`](https://github.com/OCA/account-reconcile/tree/20.0/account_statement_base) | LGPL-3 | Mature | True | yes (v20.0.1.0.0) | yes (v19.0.1.0.1) | yes (v18.0.1.3.1) | 2026-12-02 (20.0) | Technical: bank statement line views. No reconciliation by itself. |
| Accounting | [OCA/bank-statement-import](https://github.com/OCA/bank-statement-import) / [`account_statement_import_file`](https://github.com/OCA/bank-statement-import/tree/19.0/account_statement_import_file) | LGPL-3 | Mature | True | no | yes (v19.0.1.0.0) | yes (v18.0.1.0.3) | 2026-11-11 (19.0) | Import wizard only; each file format is a sub-module. Not in 20.0 (branch has 0 modules). |
| Accounting | [OCA/bank-statement-import](https://github.com/OCA/bank-statement-import) / [`account_statement_import_camt`](https://github.com/OCA/bank-statement-import/tree/19.0/account_statement_import_camt) | AGPL-3 | not set | True (default) | no | yes (v19.0.1.0.0) | yes (v18.0.1.0.1) | 2026-11-18 (19.0) | CAMT.053/054 files only. Not in 20.0. |
| Accounting | [OCA/bank-statement-import](https://github.com/OCA/bank-statement-import) / [`account_statement_import_ofx`](https://github.com/OCA/bank-statement-import/tree/19.0/account_statement_import_ofx) | AGPL-3 | Mature | True | no | yes (v19.0.1.0.0) | yes (v18.0.1.0.0) | 2026-12-02 (19.0) | OFX files only. Not in 20.0. |
| Accounting | [OCA/bank-statement-import](https://github.com/OCA/bank-statement-import) / [`account_statement_import_sheet_file`](https://github.com/OCA/bank-statement-import/tree/19.0/account_statement_import_sheet_file) | AGPL-3 | not set | True | no | yes (v19.0.2.0.4) | yes (v18.0.1.1.3) | 2026-12-01 (19.0) | TXT/CSV; XLS/XLSX need extra modules. Not in 20.0. |
| Accounting | [OCA/account-financial-reporting](https://github.com/OCA/account-financial-reporting) / [`account_financial_report`](https://github.com/OCA/account-financial-reporting/tree/19.0/account_financial_report) | AGPL-3 | not set | True | no | yes (v19.0.0.0.27) | yes (v18.0.1.4.32) | 2026-11-11 (19.0) | General ledger, trial balance, open items, aged balance, VAT, journal ledger. No balance sheet or P&L (use mis_builder). Not in 20.0. |
| Accounting | [OCA/account-financial-reporting](https://github.com/OCA/account-financial-reporting) / [`partner_statement`](https://github.com/OCA/account-financial-reporting/tree/19.0/partner_statement) | AGPL-3 | not set | True | no | yes (v19.0.1.1.1) | yes (v18.0.1.2.0) | 2026-11-21 (19.0) | Customer and vendor statements only. Not in 20.0. |
| Accounting | [OCA/mis-builder](https://github.com/OCA/mis-builder) / [`mis_builder`](https://github.com/OCA/mis-builder/tree/19.0/mis_builder) | AGPL-3 | Production/Stable | True | folder only (v19.0.1.2.1, installable False) | yes (v19.0.1.2.2) | yes (v18.0.1.10.0) | 2026-11-11 (19.0) | KPI report engine for balance sheet and P&L; you build or install templates. 20.0 folder is the 19.0 code with installable False. |
| Accounting | [OCA/mis-builder](https://github.com/OCA/mis-builder) / [`mis_builder_budget`](https://github.com/OCA/mis-builder/tree/19.0/mis_builder_budget) | AGPL-3 | Production/Stable | True (default) | folder only (v19.0.1.0.1, installable False) | yes (v19.0.1.0.1) | yes (v18.0.2.0.0) | 2026-07-20 (19.0) | Budgets for MIS reports. 20.0 folder has installable False. |
| Accounting | [OCA/account-financial-tools](https://github.com/OCA/account-financial-tools) / [`account_asset_management`](https://github.com/OCA/account-financial-tools/tree/19.0/account_asset_management) | AGPL-3 | Mature | True (default) | no | yes (v19.0.1.0.5) | yes (v18.0.1.2.0) | 2026-11-19 (19.0) | Asset life cycle and depreciation entries. Not in 20.0. |
| Accounting | [OCA/account-financial-tools](https://github.com/OCA/account-financial-tools) / [`account_usability`](https://github.com/OCA/account-financial-tools/tree/20.0/account_usability) | AGPL-3 | not set | True | yes (v20.0.1.0.0) | yes (v19.0.1.1.0) | yes (v18.0.1.3.1) | 2026-11-29 (20.0) | Only shows menus and views hidden in Community. No reports, no reconciliation. |
| Accounting | [OCA/account-budgeting](https://github.com/OCA/account-budgeting) / [`account_budget_oca`](https://github.com/OCA/account-budgeting/tree/19.0/account_budget_oca) | LGPL-3 | not set | True (default) | no | yes (v19.0.1.3.0) | yes (v18.0.1.4.0) | 2026-12-07 (19.0) | Analytic budgets. Not in 20.0. |
| Accounting | [OCA/credit-control](https://github.com/OCA/credit-control) / [`account_credit_control`](https://github.com/OCA/credit-control/tree/19.0/account_credit_control) | AGPL-3 | not set | True | no | yes (v19.0.1.0.2) | yes (v18.0.2.1.0) | 2026-11-25 (19.0) | Follow-up policies and levels. Not in 20.0. |
| Accounting | [OCA/credit-control](https://github.com/OCA/credit-control) / [`account_invoice_overdue_reminder`](https://github.com/OCA/credit-control/tree/19.0/account_invoice_overdue_reminder) | AGPL-3 | not set | True | no | yes (v19.0.1.0.0) | yes (v18.0.1.7.0) | 2026-11-26 (19.0) | Simpler overdue reminders (mail, letter, phone). Not in 20.0. |
| Accounting | [odoomates/odooapps](https://github.com/odoomates/odooapps) / [`om_account_accountant`](https://github.com/odoomates/odooapps/tree/20.0/om_account_accountant) | LGPL-3 | n/a (not OCA) | True (default) | yes (v1.7.13) | yes (v1.4.9) | yes (v1.4.9) | 2026-12-07 (20.0) | Not OCA. A bundle of about 19 om_* modules (reports, assets, budget, follow-up, reconcile, statement import, bill OCR). Licence of each dependency not checked (UNVERIFIED). |
| Accounting | [odoomates/odooapps](https://github.com/odoomates/odooapps) / [`om_account_followup`](https://github.com/odoomates/odooapps/tree/20.0/om_account_followup) | LGPL-3 | n/a (not OCA) | True (default) | yes (v1.3.8) | yes (v1.1.8) | yes (v1.1.8) | 2026-12-01 (20.0) | Not OCA. Follow-ups by email and letter, statements, follow-up plans. |
| Accounting | [CybroOdoo/CybroAddons](https://github.com/CybroOdoo/CybroAddons) / [`base_accounting_kit`](https://github.com/CybroOdoo/CybroAddons/tree/20.0/base_accounting_kit) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.3.0.0) | yes (v19.0.3.3.1) | yes (v18.0.5.0.9) | 2026-12-02 (20.0) | Not OCA. Manifest lists P&L, balance sheet, general ledger, trial balance, partner ledger. Bank-feed import is not stated. |
| Documents | [OCA/dms](https://github.com/OCA/dms) / [`dms`](https://github.com/OCA/dms/tree/20.0/dms) | LGPL-3 | not set | True (default) | yes (v20.0.1.0.4) | yes (v19.0.1.2.0) | yes (v18.0.1.2.8) | 2026-12-04 (20.0) | Directories, files, portal access. Extras such as auto-classification are separate modules. |
| Documents | [OCA/knowledge](https://github.com/OCA/knowledge) / [`document_page`](https://github.com/OCA/knowledge/tree/20.0/document_page) | AGPL-3 | not set | True (default) | yes (v20.0.1.0.1) | yes (v19.0.1.0.3) | yes (v18.0.2.1.3) | 2026-12-02 (20.0) | Internal wiki pages, not file management. |
| Documents | [odoomates/odooapps](https://github.com/odoomates/odooapps) / [`om_document`](https://github.com/odoomates/odooapps/tree/20.0/om_document) | LGPL-3 | n/a (not OCA) | True | yes (v1.0.3) | no | no | 2026-11-28 (20.0) | Not OCA. 20.0 only. Folders, access rights, versions, upload by email, share links, requests, expiry reminders. |
| Documents | [CybroOdoo/CybroAddons](https://github.com/CybroOdoo/CybroAddons) / [`enhanced_document_management`](https://github.com/CybroOdoo/CybroAddons/tree/19.0/enhanced_document_management) | LGPL-3 | n/a (not OCA) | True | no | yes (v19.0.1.0.0) | yes (v18.0.1.0.0) | 2026-06-08 (19.0) | Not OCA. Not in 20.0. Needs the BeautifulSoup and linkpreview Python libraries. |
| Helpdesk | [OCA/helpdesk](https://github.com/OCA/helpdesk) / [`helpdesk_mgmt`](https://github.com/OCA/helpdesk/tree/19.0/helpdesk_mgmt) | AGPL-3 | Production/Stable | True | no | yes (v19.0.1.5.0) | yes (v18.0.1.19.5) | 2026-12-04 (19.0) | Tickets, teams, portal. SLA, timesheet and sale links are extra modules. Not in 20.0 (branch has 0 modules). |
| Helpdesk | [odoomates/odooapps](https://github.com/odoomates/odooapps) / [`om_helpdesk`](https://github.com/odoomates/odooapps/tree/20.0/om_helpdesk) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.1.0.3) | no | no | 2026-12-05 (20.0) | Not OCA. 20.0 only. Teams, email alias, assignment, SLA, portal, ratings. |
| Helpdesk | [CybroOdoo/CybroAddons](https://github.com/CybroOdoo/CybroAddons) / [`odoo_website_helpdesk`](https://github.com/CybroOdoo/CybroAddons/tree/20.0/odoo_website_helpdesk) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.1.0.0) | yes (v19.0.1.0.1) | yes (v18.0.1.0.0) | 2026-11-19 (20.0) | Not OCA. Website ticket form; depends on sale_project and hr_timesheet. |
| Marketing Automation | [OCA/automation](https://github.com/OCA/automation) / [`automation_oca`](https://github.com/OCA/automation/tree/18.0/automation_oca) | AGPL-3 | not set | True (default) | no | no | yes (v18.0.1.0.5) | 2026-11-02 (18.0) | Rule-based mail and action steps on records. 18.0 only; 19.0 migration PRs #54 and #58 are open, not merged. |
| Marketing Automation | [CybroOdoo/CybroAddons](https://github.com/CybroOdoo/CybroAddons) / [`odoo_drip_email_marketing`](https://github.com/CybroOdoo/CybroAddons/tree/20.0/odoo_drip_email_marketing) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.1.0.0) | yes (v19.0.1.0.0) | yes (v18.0.1.0.0) | 2026-11-03 (20.0) | Not OCA. Welcome mail and timed drip mails for mailing lists. No branching on customer actions. |
| Odoo AI | [OCA/ai](https://github.com/OCA/ai) / [`ai_oca_bridge`](https://github.com/OCA/ai/tree/19.0/ai_oca_bridge) | AGPL-3 | Beta | True (default) | no | yes (v19.0.1.0.0) | yes (v18.0.2.0.2) | 2026-12-07 (19.0) | Bridge to external AI systems such as n8n. No built-in chat agent. Not in 20.0. |
| Odoo AI | [OCA/ai](https://github.com/OCA/ai) / [`ai_connection`](https://github.com/OCA/ai/tree/19.0/ai_connection) | AGPL-3 | not set | True (default) | no | yes (v19.0.1.0.0) | yes (v18.0.1.0.0) | 2026-12-07 (19.0) | Technical base for AI connections. Not in 20.0. |
| Odoo AI | [OCA/ai](https://github.com/OCA/ai) / [`ai_connection_openai`](https://github.com/OCA/ai/tree/19.0/ai_connection_openai) | AGPL-3 | not set | True (default) | no | yes (v19.0.1.0.0) | yes (v18.0.1.0.0) | 2026-12-07 (19.0) | OpenAI or LiteLLM-compatible API connection. Not in 20.0. |
| Odoo AI | [OCA/ai](https://github.com/OCA/ai) / [`ai_tool`](https://github.com/OCA/ai/tree/19.0/ai_tool) | AGPL-3 | not set | True (default) | no | yes (v19.0.2.0.0) | yes (v18.0.1.0.1) | 2026-12-07 (19.0) | Registers Odoo functions as AI tools (MCP, automation). Not in 20.0. |
| Odoo AI | [apexive/odoo-llm](https://github.com/apexive/odoo-llm) / [`llm`](https://github.com/apexive/odoo-llm/tree/19.0/llm) | LGPL-3 | n/a (not OCA) | True | no | yes (v19.0.1.0.0) | yes (v18.0.1.7.2) | 2026-05-10 (19.0) | Not OCA. 18.0 has the full suite; 19.0 has only llm, llm_mcp_server, llm_tool. No 20.0 branch. |
| Odoo AI | [apexive/odoo-llm](https://github.com/apexive/odoo-llm) / [`llm_assistant`](https://github.com/apexive/odoo-llm/tree/18.0/llm_assistant) | LGPL-3 | n/a (not OCA) | True | no | no | yes (v18.0.1.5.4) | 2026-11-07 (18.0) | Not OCA. 18.0 only. |
| Odoo AI | [odoomates/odooapps](https://github.com/odoomates/odooapps) / [`om_ai`](https://github.com/odoomates/odooapps/tree/20.0/om_ai) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.1.0.2) | no | no | 2026-11-28 (20.0) | Not OCA. 20.0 only. Own provider key or local model, tool calling, usage log, AI chat in Discuss. |
| App menu | [OCA/web](https://github.com/OCA/web) / [`web_responsive`](https://github.com/OCA/web/tree/20.0/web_responsive) | LGPL-3 | Production/Stable | True | yes (v20.0.1.0.1) | yes (v19.0.1.1.2) | yes (v18.0.1.0.11) | 2026-11-30 (20.0) | Gives a full-screen app menu with search. No app grouping is described in its README. |
| App menu | [muk-it/odoo-modules](https://github.com/muk-it/odoo-modules) / [`muk_web_theme`](https://github.com/muk-it/odoo-modules/tree/20.0/muk_web_theme) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.1.5.7) | yes (v19.0.1.4.9) | yes (v18.0.1.2.5) | 2026-10-07 (20.0) | Not OCA. Community backend theme with app sidebar and app-menu background. No app grouping is described. |
| App menu | [muk-it/odoo-modules](https://github.com/muk-it/odoo-modules) / [`muk_web_appsbar`](https://github.com/muk-it/odoo-modules/tree/20.0/muk_web_appsbar) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.1.2.10) | yes (v19.0.1.1.14) | yes (v18.0.1.1.7) | 2026-11-29 (20.0) | Not OCA. Sidebar that lists all installed apps. No grouping. |
| App menu | [muk-it/odoo-modules](https://github.com/muk-it/odoo-modules) / [`muk_web_enterprise_theme`](https://github.com/muk-it/odoo-modules/tree/20.0/muk_web_enterprise_theme) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.1.5.6) | yes (v19.0.1.4.11) | yes (v18.0.1.2.4) | 2026-10-07 (20.0) | NOT usable on Community: it depends on web_enterprise. |
| Odoo AI | [muk-it/odoo-modules](https://github.com/muk-it/odoo-modules) / [`muk_ai`](https://github.com/muk-it/odoo-modules/tree/20.0/muk_ai) | LGPL-3 | n/a (not OCA) | True | yes (v20.0.1.29.20) | yes (v19.0.1.29.26) | yes (v18.0.1.29.17) | 2026-12-03 (20.0) | Not OCA. Agentic chat with OpenAI, Anthropic, Gemini providers; depends on muk_mcp. |

Notes:
- No OCA module for a kitchen display or for POS table booking exists in any of 18.0, 19.0, 20.0. I searched module names in 216 OCA repos for "kitchen", "preparation", "booking", "reserv", "table" and "appointment".
- `vertelab/odoo-appointment` (AGPL-3, branch 19.0) has only a README, so it does not count.
- `altinkaya-opensource/odoo-whatsapp-cloud-api` has branches 16.0 and 17.0 only.
- Licences of non-OCA modules come from each manifest. No module in the table has a `price` key.

## Question 2: Kitchen features in Community point_of_sale / pos_restaurant 20.0

| Feature | In Community 20.0? | Evidence in odoo/odoo 20.0 |
|---|---|---|
| Preparation printers (kitchen or bar printers) | Yes | `pos.printer` has `use_type` = `preparation` or `receipt` (`addons/point_of_sale/models/pos_printer.py`). `pos.config.preparation_printer_ids` is labelled "Preparation Printers" (`pos_config.py` line 74). |
| Printer types | Epson ePOS only | `printer_type` selection has one value: `('epson_epos', 'ePoS')` (`pos_printer.py`). |
| Switch to send orders to the kitchen | Yes | `use_order_printer = fields.Boolean('Order Printer')` (`pos_config.py` line 76). `preparation_devices` help text: "Connect preparation printers to print to the bar, kitchen,..." (line 191). |
| Kitchen order printing in restaurant mode | Yes | `pos_restaurant/__manifest__.py` description: "Kitchen Order Printing: allows you to print orders updates to kitchen or bar printers". Licence LGPL-3. |
| Courses (send starters, mains in steps) | Yes | `pos_restaurant/models/pos_course.py`, `restaurant_order_course.py`, `views/pos_course_views.xml`. |
| Self-ordering (kiosk / QR) | Yes | `addons/pos_self_order` exists in 20.0. Its tests include `preparation_receipt.test.js`. |
| Kitchen screen (preparation display) | No | The 20.0 `addons` folder (656 modules) has no `pos_preparation_display`. It also has no `whatsapp`, `appointment`, `helpdesk`, `documents`, `ai`, `accountant` or `web_enterprise`. |

## Question 3: OCA readiness, installable modules per branch

A module counts as installable when its manifest version starts with the branch and `installable` is not `False`.
"+N not installable" means folders copied from an older branch with `installable: False`.
The issue columns count ticked and open checkboxes in the OCA "Migration to version N" issue body.
The checkboxes do not always match the branch. The branch tree is the ground truth.

| Repo | 20.0 | 19.0 | 18.0 | "Migration to version 20.0" issue | "Migration to version 19.0" issue |
|---|---|---|---|---|---|
| [OCA/web](https://github.com/OCA/web) | 18 | 42 | 67 | [#3688](https://github.com/OCA/web/issues/3688) open, 13 ticked / 25 open | [#3295](https://github.com/OCA/web/issues/3295) open, 30 ticked / 16 open |
| [OCA/server-tools](https://github.com/OCA/server-tools) | 6 | 31 | 60 | [#3772](https://github.com/OCA/server-tools/issues/3772) open, 5 ticked / 25 open | [#3400](https://github.com/OCA/server-tools/issues/3400) open, 26 ticked / 18 open |
| [OCA/server-ux](https://github.com/OCA/server-ux) | 7 | 20 | 35 | [#1348](https://github.com/OCA/server-ux/issues/1348) open, 4 ticked / 14 open | [#1160](https://github.com/OCA/server-ux/issues/1160) open, 14 ticked / 16 open |
| [OCA/account-financial-tools](https://github.com/OCA/account-financial-tools) | 6 | 24 | 41 | [#2399](https://github.com/OCA/account-financial-tools/issues/2399) open, 2 ticked / 20 open | [#2155](https://github.com/OCA/account-financial-tools/issues/2155) open, 19 ticked / 18 open |
| [OCA/account-financial-reporting](https://github.com/OCA/account-financial-reporting) | 1 | 5 | 8 | [#1583](https://github.com/OCA/account-financial-reporting/issues/1583) open, 1 ticked / 3 open | [#1393](https://github.com/OCA/account-financial-reporting/issues/1393) open, 3 ticked / 3 open |
| [OCA/account-reconcile](https://github.com/OCA/account-reconcile) | 1 | 4 | 20 | [#1052](https://github.com/OCA/account-reconcile/issues/1052) open, 1 ticked / 2 open | [#919](https://github.com/OCA/account-reconcile/issues/919) open, 5 ticked / 4 open |
| [OCA/bank-statement-import](https://github.com/OCA/bank-statement-import) | 0 | 17 | 20 | [#1018](https://github.com/OCA/bank-statement-import/issues/1018) open, 0 ticked / 15 open | [#837](https://github.com/OCA/bank-statement-import/issues/837) open, 13 ticked / 3 open |
| [OCA/dms](https://github.com/OCA/dms) | 7 | 1 | 7 | [#518](https://github.com/OCA/dms/issues/518) open, 7 ticked / 0 open | [#447](https://github.com/OCA/dms/issues/447) open, 1 ticked / 6 open |
| [OCA/pos](https://github.com/OCA/pos) | 1 | 6 | 30 | [#1621](https://github.com/OCA/pos/issues/1621) open, 0 ticked / 4 open | [#1439](https://github.com/OCA/pos/issues/1439) open, 3 ticked / 7 open |
| [OCA/social](https://github.com/OCA/social) | 0 | 3 | 27 | [#1928](https://github.com/OCA/social/issues/1928) open, 0 ticked / 1 open | [#1735](https://github.com/OCA/social/issues/1735) open, 1 ticked / 5 open |
| [OCA/mail](https://github.com/OCA/mail) | 4 | 32 | 47 | [#281](https://github.com/OCA/mail/issues/281) open, 3 ticked / 25 open | [#85](https://github.com/OCA/mail/issues/85) open, 28 ticked / 15 open |
| [OCA/helpdesk](https://github.com/OCA/helpdesk) | 0 | 19 | 34 | [#1114](https://github.com/OCA/helpdesk/issues/1114) open, 0 ticked / 15 open | [#849](https://github.com/OCA/helpdesk/issues/849) open, 7 ticked / 14 open |
| [OCA/ai](https://github.com/OCA/ai) | 0 | 5 | 8 | [#121](https://github.com/OCA/ai/issues/121) open, 0 ticked / 1 open | [#42](https://github.com/OCA/ai/issues/42) open, 4 ticked / 5 open |
| [OCA/calendar](https://github.com/OCA/calendar) | 0 | 2 | 6 | [#237](https://github.com/OCA/calendar/issues/237) open, 0 ticked / 2 open | [#175](https://github.com/OCA/calendar/issues/175) open, 1 ticked / 3 open |
| [OCA/queue](https://github.com/OCA/queue) | 2 (+6 not installable) | 3 (+5 not installable) | 9 | [#1002](https://github.com/OCA/queue/issues/1002) open, 2 ticked / 6 open | [#831](https://github.com/OCA/queue/issues/831) open, 2 ticked / 6 open |
| [OCA/mis-builder](https://github.com/OCA/mis-builder) | 0 (+3 not installable) | 3 | 3 | [#843](https://github.com/OCA/mis-builder/issues/843) open, 0 ticked / 3 open | [#733](https://github.com/OCA/mis-builder/issues/733) open, 1 ticked / 2 open |
| [OCA/knowledge](https://github.com/OCA/knowledge) | 6 | 12 | 15 | [#650](https://github.com/OCA/knowledge/issues/650) open, 5 ticked / 5 open | [#559](https://github.com/OCA/knowledge/issues/559) open, 10 ticked / 1 open |
| [OCA/account-budgeting](https://github.com/OCA/account-budgeting) | 0 | 1 | 1 | [#94](https://github.com/OCA/account-budgeting/issues/94) open, 0 ticked / 1 open | [#87](https://github.com/OCA/account-budgeting/issues/87) open, 1 ticked / 0 open |
| [OCA/credit-control](https://github.com/OCA/credit-control) | 4 | 7 | 15 | [#584](https://github.com/OCA/credit-control/issues/584) open, 1 ticked / 5 open | [#510](https://github.com/OCA/credit-control/issues/510) open, 5 ticked / 8 open |
| [OCA/automation](https://github.com/OCA/automation) | 0 | 0 | 1 | [#56](https://github.com/OCA/automation/issues/56) open, 0 ticked / 0 open | [#38](https://github.com/OCA/automation/issues/38) closed, 0 ticked / 1 open |
| [OCA/mass-mailing](https://github.com/OCA/mass-mailing) | 0 | 4 | 6 | [#36](https://github.com/OCA/mass-mailing/issues/36) open, 0 ticked / 4 open | [#7](https://github.com/OCA/mass-mailing/issues/7) open, 1 ticked / 4 open |
| [OCA/sale-workflow](https://github.com/OCA/sale-workflow) | 10 | 111 | 182 | [#4637](https://github.com/OCA/sale-workflow/issues/4637) open, 11 ticked / 83 open | [#3914](https://github.com/OCA/sale-workflow/issues/3914) open, 84 ticked / 48 open |
| [OCA/e-commerce](https://github.com/OCA/e-commerce) | 2 | 52 | 45 | [#1343](https://github.com/OCA/e-commerce/issues/1343) open, 2 ticked / 49 open | [#1115](https://github.com/OCA/e-commerce/issues/1115) open, 35 ticked / 5 open |
| **Total of these 23 repos** | **75** | **404** | **687** | | |
| All 216 non-l10n OCA repos | 226 (in 55 repos) | 1449 (in 111 repos) | 2827 (in 135 repos) | | |

Replacement coverage by version (OCA only):

| Enterprise feature | OCA on 20.0 | OCA on 19.0 |
|---|---|---|
| Kitchen Display | none | none |
| WhatsApp | base `mail_gateway` only | `mail_gateway_whatsapp` |
| Appointments | none | `resource_booking`, `sale_resource_booking`, `website_sale_resource_booking` |
| POS table booking | none | none |
| Bank reconciliation | none (`account_statement_base` only) | `account_reconcile_oca` |
| Bank statement import | none | `account_statement_import_*` (17 modules in OCA/bank-statement-import) |
| Financial reports (BS, P&L, GL) | none (`mis_builder` not installable) | `account_financial_report`, `mis_builder` |
| Follow-ups | none (`account_financial_risk` only) | `account_credit_control`, `account_invoice_overdue_reminder` |
| Assets | none | `account_asset_management` |
| Budgets | none | `account_budget_oca`, `mis_builder_budget` |
| Documents | `dms` + 6 add-ons | `dms` |
| Helpdesk | none | `helpdesk_mgmt` + 18 add-ons |
| Marketing Automation | none | none (`automation_oca` is 18.0 only) |
| AI layer | none | `ai_oca_bridge`, `ai_connection`, `ai_connection_openai`, `ai_tool` |
| Full-screen app menu | `web_responsive` | `web_responsive` |
| Job queue (for background work) | `queue_job` | `queue_job` |

## Question 4: Odoo 20.0 Community local install

| Item | Value | Source |
|---|---|---|
| Release | `version_info = (20, 0, 0, FINAL, 0, '')`; commit `[REL] 20.0` on 2026-09-17 | odoo/release.py 20.0 and its commit history |
| Python | `MIN_PY_VERSION = (3, 12)`, `MAX_PY_VERSION = (3, 14)`; `setup.py` sets `python_requires` from the minimum | odoo/release.py, setup.py |
| Python (docs) | "Odoo requires **Python 3.12** or later". One older line in the same page still says "3.10 or above". | source.rst lines 121 and 150 |
| PostgreSQL | `MIN_PG_VERSION = 16`; docs: "supported versions: 16.0 or above" | odoo/release.py, source.rst |
| pgvector | Needed only for "Odoo's AI features" (Enterprise); PostgreSQL 15 and up | source.rst line 274 |
| Python packages | `requirements.txt` pins versions per Python: Ubuntu Noble (3.12), Debian Trixie (3.13), Ubuntu Resolute (3.14) | requirements.txt |
| System packages (Debian/Ubuntu) | `setup/debinstall.sh` installs the `debian/control` list: `postgresql-client`, fonts (`fonts-dejavu-core`, `fonts-inconsolata`, `fonts-font-awesome`, `fonts-roboto-unhinted`, `gsfonts`) and `python3-*` packages | debian/control, source.rst |
| Build libraries for pip | `python3-pip libldap2-dev libpq-dev libsasl2-dev` | source.rst |
| macOS | `pip3 install -r requirements.txt`; non-Python dependencies "with a package manager (Homebrew, MacPorts)"; `xcode-select --install` | source.rst |
| PDF reports | `wkhtmltopdf` 0.12.6 (release 0.12.6.1-3), installed by hand, not by pip | source.rst, packages.rst |
| Right-to-left languages | `rtlcss` through nodejs/npm | source.rst |
| Deb package | Supports Ubuntu Noble (24.04 LTS); rpm supports Fedora 42 | packages.rst |
| Docker Hub `odoo` tags | `20.0`, `20`, `20.0-20261203`, `latest` (same digest as `20.0`), built 2026-12-04; architectures amd64, arm64, ppc64le. `19.0` also exists. | Docker Hub API |
| Image contents | `FROM ubuntu:noble`; wkhtmltopdf 0.12.6.1-3 (jammy build, per arch); `postgresql-client` from apt.postgresql.org; Odoo deb from nightly.odoo.com; ports 8069, 8071, 8072 | odoo/docker 20.0/Dockerfile |
| Database image | Docker Hub `postgres` tags 16, 17, 18 exist with arm64 | Docker Hub API |
| This Mac | `uname -m` = arm64; `container` CLI 1.7.1 is present (local check, not a web source) | local command |

The image holds Odoo only. A local run needs two OCI containers: `odoo:20.0` (or `odoo:19.0`) and `postgres:16` or later.
For 19.0 the floor is lower: `MIN_PY_VERSION = (3, 10)` and `MIN_PG_VERSION = 13` (odoo/release.py 19.0).

## Gaps with no open-source replacement

On every version (18.0, 19.0, 20.0):
- Kitchen display: no OCA module. Only Cybrosys `pos_kitchen_screen_odoo` (non-OCA). Community has kitchen printers only.
- POS table booking: no OCA module. Only Cybrosys `table_reservation_in_pos` and `table_reservation_on_website`.
- Grouped app grid: no module found that groups apps into sections. `web_responsive` and MuK give a full-screen menu or a sidebar, without groups.
- WhatsApp broadcast with template variables and buttons: the OCA README lists variables and buttons as roadmap items. No module states broadcast.
- Marketing automation on 19.0 and 20.0: no OCA module. `automation_oca` is 18.0 only. Cybrosys drip mails have no branching.
- Odoo AI agents inside Odoo: OCA `ai` is a bridge and tool base (Beta). Full chat agents come only from non-OCA MuK, Odoo Mates or apexive.

Only on 20.0 (OCA has nothing yet; non-OCA modules exist):
- WhatsApp (Odoo Mates `om_whatsapp`), appointments (none at all found), bank reconciliation, statement import, financial reports, assets, budgets, follow-ups (Odoo Mates `om_account_accountant`, Cybrosys `base_accounting_kit`), helpdesk (Odoo Mates `om_helpdesk`, Cybrosys), AI (Odoo Mates `om_ai`, MuK `muk_ai`).
- Appointments on 20.0 have no open-source module from the OCA or the three vendors checked.

## 20.0 or 19.0: the facts

- Odoo 20.0 released on 2026-09-17. The OCA opened its "Migration to version 20.0" issues on 2026-10-05.
- The OCA "Migration to version 19.0" issues opened on 2025-09-29 and are still open. 19.0 migration still goes on.
- In the 23 repos checked, 75 modules install on 20.0, 404 on 19.0, 687 on 18.0.
- OCA-wide (216 non-l10n repos): 226 on 20.0, 1449 on 19.0, 2827 on 18.0.
- On 20.0, `OCA/bank-statement-import`, `helpdesk`, `ai`, `calendar`, `social`, `account-budgeting`, `automation` and `mass-mailing` have 0 modules.
- On 20.0, `OCA/mis-builder` has only folders with `installable: False` and version 19.0.
- `OCA/dms` is the one repo with more modules on 20.0 (7) than on 19.0 (1).
- On 19.0, every Enterprise feature in the list has an OCA replacement, except kitchen display, POS table booking, marketing automation and app grouping.
- On 20.0, Odoo Mates, Cybrosys and MuK have free LGPL-3 modules for accounting, WhatsApp, helpdesk, documents, AI and themes.
- The Docker image exists for both `odoo:19.0` and `odoo:20.0`, for amd64 and arm64.

## Recommendations (agent's opinion)

These are opinions, not facts from the sources.

1. Choose 19.0 if "OCA first" is the rule. Only 19.0 has OCA accounting, WhatsApp, booking, helpdesk and AI today.
2. Choose 20.0 only if you accept non-OCA modules from one or two vendors for accounting, WhatsApp, helpdesk and AI. These modules have no OCA review.
3. For kitchen display, test Community preparation printers first. Add Cybrosys `pos_kitchen_screen_odoo` if a screen is a must.
4. For WhatsApp on 19.0, start from OCA `mail_gateway_whatsapp`. Add template variables, buttons and broadcast in your own module.
5. For the dynamic workflow engine, build on Community `base_automation` plus OCA `queue_job`. Both exist on 19.0 and 20.0.
6. For the grouped app grid, plan a small custom web module on top of `web_responsive`. No module does this today.
7. Run locally with Apple `container`: one `postgres:16` container and one `odoo:19.0` container, with your addons folder mounted.
8. Plan a later 19.0 to 20.0 upgrade with OpenUpgrade, when the OCA 20.0 issues show the needed modules done.

## Sources

Odoo source and docs:
- https://github.com/odoo/odoo/blob/20.0/odoo/release.py
- https://github.com/odoo/odoo/commits/20.0/odoo/release.py (`[REL] 20.0`, 2026-09-17)
- https://github.com/odoo/odoo/blob/19.0/odoo/release.py
- https://github.com/odoo/odoo/blob/20.0/requirements.txt
- https://github.com/odoo/odoo/blob/20.0/setup.py
- https://github.com/odoo/odoo/blob/20.0/debian/control
- https://github.com/odoo/odoo/tree/20.0/addons
- https://github.com/odoo/odoo/blob/20.0/addons/point_of_sale/models/pos_printer.py
- https://github.com/odoo/odoo/blob/20.0/addons/point_of_sale/models/pos_config.py
- https://github.com/odoo/odoo/blob/20.0/addons/pos_restaurant/__manifest__.py
- https://github.com/odoo/odoo/tree/20.0/addons/pos_restaurant/models
- https://github.com/odoo/odoo/tree/20.0/addons/pos_self_order
- https://github.com/odoo/documentation/blob/20.0/content/administration/on_premise/source.rst
- https://github.com/odoo/documentation/blob/20.0/content/administration/on_premise/packages.rst
- https://www.odoo.com/documentation/20.0/administration/on_premise/source.html (rendered page of source.rst; not fetched, the facts come from the .rst file)

Docker:
- https://hub.docker.com/v2/repositories/library/odoo/tags?page_size=100
- https://hub.docker.com/v2/repositories/library/odoo/tags/20.0 and /latest (same digest `sha256:d6055b1c…`)
- https://hub.docker.com/v2/repositories/library/postgres/tags/16 (also /17, /18)
- https://github.com/odoo/docker/blob/master/20.0/Dockerfile
- https://github.com/odoo/docker/blob/master/19.0/Dockerfile

OCA:
- Branch trees: `GET https://api.github.com/repos/OCA/{repo}/git/trees/{18.0|19.0|20.0}` for 216 non-l10n repos (list from `GET /orgs/OCA/repos`).
- Manifests: `{branch}:{module}/__manifest__.py` read through the GitHub GraphQL API, for every module counted.
- Migration issues: see the links in the Question 3 table.
- https://github.com/OCA/mail/blob/19.0/mail_gateway_whatsapp/README.rst
- https://github.com/OCA/calendar/blob/19.0/resource_booking/readme/USAGE.md
- https://github.com/OCA/automation/pulls (PRs #54 and #58, 19.0 migration, open)
- https://github.com/OCA/pos/pulls?q=base%3A20.0 (7 open 20.0 migration PRs)
- Module links in the Question 1 table.

Non-OCA:
- https://github.com/CybroOdoo/CybroAddons (branches 18.0, 19.0, 20.0)
- https://github.com/odoomates/odooapps (branches 18.0, 19.0, 20.0)
- https://github.com/muk-it/odoo-modules (branches 18.0, 19.0, 20.0)
- https://github.com/apexive/odoo-llm (branches 16.0, 18.0, 19.0)
- https://github.com/altinkaya-opensource/odoo-whatsapp-cloud-api (branches 16.0, 17.0)
- https://github.com/vertelab/odoo-appointment (branch 19.0, README only)
