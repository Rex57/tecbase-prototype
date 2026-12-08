# Odoo AI workflow builder: research for a sentence-to-automation module

Status: draft. Date: 2026-12-08.

Scope: the latest Odoo version, the automation engine, Odoo AI, chat UI options, WhatsApp, licences and prior art. It ends with a feasibility check of the "AI as a compiler" design.

Method: I read single files of the odoo/odoo source on GitHub (branch `20.0`, head `9a5d489a07` on 2026-12-08). I also read the official docs source (odoo/documentation, branch `20.0`), odoo.com release notes and legal pages, Meta's WhatsApp docs and the GitHub repos. Enterprise source is private. For Enterprise apps I used only the official docs and release notes, and I say so.

## Summary (10 lines)

1. Odoo 20.0 is the latest stable major version. Odoo tagged it on 2026-09-17. SaaS 20.1 (2026-12-02) runs only on Odoo Online.
2. In 20.0 the Community automation engine is almost the same as in 19.0: the same 18 triggers and the same action types. The large AI changes are Enterprise-only.
3. Community covers CRM, Sales, POS, Discuss, Live Chat, Email/SMS Marketing, Purchase, Inventory, Invoicing and Expenses. Kitchen Display, WhatsApp, Helpdesk, Appointments, Marketing Automation, full Accounting, Documents, AI and Studio are Enterprise.
4. A rule runs its actions in sequence order. Rules chain across records. A per-transaction guard stops one rule from running twice on the same record.
5. The native "Create Record" action only calls `name_create`. To create a real SO or PO, you need "Execute Code" actions or pre-coded Python methods.
6. Odoo AI (Enterprise, Custom plan, IAP credits) has agents, AI fields, AI server actions and an MCP server. No documented feature turns a sentence into an automation rule.
7. The smallest chat box is a Discuss bot that overrides `discuss.channel._message_post_after_hook`, as OdooBot does. Odoo 20.0 ships OWL 3 pre-release builds; 19.0 ships OWL 2.8.4.
8. Odoo WhatsApp is Enterprise-only. Meta allows business-initiated messages only as approved templates outside the 24-hour window. OCA `mail_gateway_whatsapp` is in OCA/social up to 18.0 and in OCA/mail for 19.0; it is not yet in 20.0.
9. OEEL-1 lets you sell your own modules that depend on Enterprise. It forbids selling Enterprise copies, and each client needs its own subscription. It says nothing about UI rebranding.
10. No open project compiles a sentence into native `base.automation` records. Paid Apps Store modules and LLM/MCP frameworks cover parts. The Gemini design is feasible, with the gaps in section 9.

## 1. Latest version

### Facts

- The odoo/odoo branches include `19.0`, `saas-19.1` to `saas-19.4`, `20.0` and `saas-20.1`. The default branch is `20.0`. Master is at version 20.2 alpha. [S1]
- [odoo/release.py L15](https://github.com/odoo/odoo/blob/20.0/odoo/release.py#L15) on `20.0` says `version_info = (20, 0, 0, FINAL, 0, '')`.
- The commit "[REL] 20.0" is dated 2026-09-17 [S3]. The commit "[REL] saas-20.1" is dated 2026-12-02 [S4].
- The release notes page title is "Odoo 20 Release Notes", with the heading "Release Notes September 2026". [S5]
- The supported-versions page lists Odoo 20.0 on Odoo Online, Odoo.sh and on-premise. It gives "September 2026" as the release date and "September 2029 (planned)" as the end of standard support. [S7]
- The same page says: "SaaS versions ... are only available on Odoo Online and are not eligible for extended support." [S7]
- Conclusion: on 2026-12-08, the latest stable version that you can self-host is **Odoo 20.0**.

### What 20.0 changes compared with 19.0

Automation rules (`base_automation`, Community). I compared the two files line by line.

- The trigger list is the same in 19.0 and 20.0: [base_automation.py L161-186](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L161-L186).
- 20.0 logs each action with its status and duration: [base_automation.py L34-38](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L34-L38) and [base_automation.py L798-823](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L798-L823).
- 20.0 removed the automatic sync of "trigger fields" from the domain. 19.0 had `_get_domain_fields` and `_onchange_domain`; 20.0 does not.
- 20.0 adds `BinaryBytes` to the evaluation context: [base_automation.py L685-702](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L685-L702).
- 20.0 docs add an "Explanation" tab per action. The source adds an `explanation` field on all actions ([ir_actions.py L74](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L74)).
- Studio release notes for 20.0: "Automation rules: activity plans. Trigger activity plans through automations." [S5]

Server actions (`ir.actions.server`, Community).

- The Community action types are the same: [ir_actions.py L591-608](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L591-L608).
- 20.0 adds updates of "properties" fields (`update_property`) and an `x2many` value mode: [ir_actions.py L643-685](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L643-L685).
- 20.0 replaces the old single-file `safe_eval` with a package (`odoo/tools/safe_eval/`: `evaluation.py`, `expression.py`, `runtime.py`). It adds a runtime check of unsafe objects. A new server option `--unsafe-policy` takes `disable / log / raise / terminate`. The default is `log` ([config.py L282-289](https://github.com/odoo/odoo/blob/20.0/odoo/tools/config.py#L282-L289), [runtime.py L56-75](https://github.com/odoo/odoo/blob/20.0/odoo/tools/safe_eval/runtime.py#L56-L75)).

Core ORM.

- 20.0 adds a model attribute `_explanation` ("the model's verbose explanation"): [odoo/orm/models.py L430](https://github.com/odoo/odoo/blob/20.0/odoo/orm/models.py#L430). `sale.order` uses it ([sale_order.py L36-37](https://github.com/odoo/odoo/blob/20.0/addons/sale/models/sale_order.py#L36-L37)). 19.0 does not have it. Its consumer is not in Community; I assume AI, but that is UNVERIFIED.

AI (Enterprise; source private; from release notes and docs).

- 19.0 introduced AI agents, AI fields, "Ask AI" search and a Live Chat agent. [S6]
- 19.0 also added "Use AI to update fields in server actions", "ChatGPT 5.0" and "Use your own Gemini account as your Odoo AI provider". [S6]
- 20.0 adds these items [S5]:
  - "All AI features now need credits, which can be bought via IAP."
  - "Agents can be summoned by automated and scheduled actions."
  - Agents can create and update records.
  - "Connect to your database via MCP."
  - "Topics" are now "skills". Agents ask for confirmation at the tool-call limit. Chats are kept 30 days. Users can dictate requests.
- The 20.0 automation docs list two AI items: "Update with AI" (in Update Record) and a separate "AI" action type. A rule can also use an AI Agent plus "Instructions" instead of manual actions. [S8]

Frontend.

- 20.0 bundles OWL 3. At the "[REL] 20.0" commit, `owl.js` says `3.0.0-alpha.49`. The `20.0` head says `3.0.0-beta.2` ([owl.js L3409](https://github.com/odoo/odoo/blob/20.0/addons/web/static/lib/owl/owl.js#L3409), built 2026-12-01). 19.0 bundles OWL 2.8.4. [S1]
- The OWL library on `20.0` changed three times after the release (2026-10-23, 2026-11-25, 2026-12-04). [S1]

## 2. Module map

Legend: C = Community (in odoo/odoo, LGPL-3). E = Enterprise (not in odoo/odoo). "Enterprise stub" means the module appears as a "to buy" record in [ir_module_module.xml L1-230](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/data/ir_module_module.xml#L1-L230). Enterprise model names are UNVERIFIED unless a doc names them.

| Owner label | Odoo app | Technical module(s) | Ed. | Main models | Key dependencies | Workflow events (field -> value) |
|---|---|---|---|---|---|---|
| SALES: CRM | CRM | `crm` | C | `crm.lead`, `crm.stage` | base_setup, sales_team, mail, calendar, utm, contacts, digest, phone_validation ([manifest L11-23](https://github.com/odoo/odoo/blob/20.0/addons/crm/__manifest__.py#L11-L23)) | `crm.lead` create; `stage_id` set (`on_stage_set`); `won_status` -> `won` / `lost` ([crm_lead.py L225-230](https://github.com/odoo/odoo/blob/20.0/addons/crm/models/crm_lead.py#L225-L230)); `user_id` set |
| SALES: Sales | Sales | `sale_management` (app), `sale` | C | `sale.order`, `sale.order.line` | sales_team, account_payment (-> account, payment), portal, utm ([manifest L11-15](https://github.com/odoo/odoo/blob/20.0/addons/sale/__manifest__.py#L11-L15)) | `sale.order.state`: draft, sent, **sale**, cancel ([sale_order.py L26-31](https://github.com/odoo/odoo/blob/20.0/addons/sale/models/sale_order.py#L26-L31)) |
| SALES: Point of Sale | Point of Sale (+ Restaurant) | `point_of_sale`, `pos_restaurant`, `pos_self_order` | C | `pos.order`, `pos.session`, `pos.config`, `pos.payment` | resource, product, account, html_editor, digest, ... ([manifest L9-20](https://github.com/odoo/odoo/blob/20.0/addons/point_of_sale/__manifest__.py#L9-L20)) | `pos.order.state`: draft, cancel, **paid**, done ([pos_order.py L358](https://github.com/odoo/odoo/blob/20.0/addons/point_of_sale/models/pos_order.py#L358)) |
| SALES: Kitchen Display | POS "Preparation display" / "Kitchen Display" app | Name UNVERIFIED (no such module in odoo/odoo 20.0). The docs name a "POS Enterprise SMS Whatsapp" module. [S20] | E | UNVERIFIED | point_of_sale, pos_restaurant | Preparation stage changes (UNVERIFIED). Docs: the app installs itself when a restaurant POS is created. [S20] |
| CUSTOMERS: Inbox | Discuss | `mail` | C | `discuss.channel`, `mail.message` | base, base_setup, bus, web_tour, html_editor | `on_message_received` / `on_message_sent` on any `mail.thread` model |
| CUSTOMERS: Inbox | Live Chat | `im_livechat` (+ `crm_livechat`, `website_livechat` auto) | C | `discuss.channel` (livechat type) | mail, digest, utm, phone_validation | new channel; messages |
| CUSTOMERS: Inbox | WhatsApp | per docs "WhatsApp" app; technical name UNVERIFIED | E [S19] | UNVERIFIED | Meta Cloud API account | Messages appear in Discuss channels [S19] |
| CUSTOMERS: Inbox | Helpdesk | `helpdesk` (Enterprise stub, line 62) | E | UNVERIFIED (Enterprise) | UNVERIFIED | UNVERIFIED |
| CUSTOMERS: Bookings | Appointments | `appointment` (Enterprise stub, line 216) | E | `calendar.event` (Community `calendar`) + Enterprise models | calendar | `calendar.event` create |
| CUSTOMERS: Bookings | POS table booking | `pos_appointment` (setting `module_pos_appointment`, [res_config_settings.py L56](https://github.com/odoo/odoo/blob/20.0/addons/point_of_sale/models/res_config_settings.py#L56)) | E | UNVERIFIED | Appointments (docs: "Enabling the Booking setting automatically installs the Appointments app") [S21] | booking create (UNVERIFIED) |
| MARKETING: Broadcasts | Email Marketing | `mass_mailing` | C | `mailing.mailing` | contacts, mail, html_builder, utm, link_tracker | `mailing.mailing.state`: draft, in_queue, sending, done ([mailing.py L123](https://github.com/odoo/odoo/blob/20.0/addons/mass_mailing/models/mailing.py#L123)) |
| MARKETING: Broadcasts | SMS Marketing | `mass_mailing_sms` | C | `mailing.mailing` (SMS type) | portal, mass_mailing, sms | as above |
| MARKETING: Broadcasts | WhatsApp templates | WhatsApp app (name UNVERIFIED) | E | UNVERIFIED | WhatsApp | template sent (UNVERIFIED) |
| MARKETING: Broadcasts | Marketing Automation | `marketing_automation` (Enterprise stub, line 90) | E | UNVERIFIED | Email Marketing (docs) [S23] | campaign activities |
| SUPPLY CHAIN: Purchase | Purchase | `purchase` (+ `purchase_stock` auto with stock) | C | `purchase.order`, `purchase.order.line` | account | `purchase.order.state`: draft, sent, to approve, **purchase**, cancel ([purchase_order.py L108-114](https://github.com/odoo/odoo/blob/20.0/addons/purchase/models/purchase_order.py#L108-L114)) |
| SUPPLY CHAIN: Inventory | Inventory | `stock` | C | `stock.picking`, `stock.move`, `stock.quant` | product, barcodes_gs1_nomenclature, digest | `stock.picking.state`: draft, waiting, confirmed, assigned, **done**, cancel ([stock_picking.py L54-61](https://github.com/odoo/odoo/blob/20.0/addons/stock/models/stock_picking.py#L54-L61)) |
| FINANCE: Accounting | Invoicing (C) / Accounting (E) | `account` (C); `accountant` (Enterprise stub, line 34; setting `module_account_accountant` [res_config_settings.py L86](https://github.com/odoo/odoo/blob/20.0/addons/account/models/res_config_settings.py#L86)) | C / E | `account.move`, `account.payment` | base_setup, onboarding, product, analytic, portal, digest | `account.move.state` -> posted ([account_move.py L139-145](https://github.com/odoo/odoo/blob/20.0/addons/account/models/account_move.py#L139-L145)); `payment_state` -> **paid** / in_payment ([account_move.py L51-59](https://github.com/odoo/odoo/blob/20.0/addons/account/models/account_move.py#L51-L59), [account_move.py L619-626](https://github.com/odoo/odoo/blob/20.0/addons/account/models/account_move.py#L619-L626)); `account.payment.state` -> paid ([account_payment.py L37-45](https://github.com/odoo/odoo/blob/20.0/addons/account/models/account_payment.py#L37-L45)) |
| FINANCE: Expenses | Expenses | `hr_expense` | C | `hr.expense` | account, web_tour, hr | `hr.expense.state`: draft, submitted, approved, posted, in_payment, paid, refused ([hr_expense.py L130-150](https://github.com/odoo/odoo/blob/20.0/addons/hr_expense/models/hr_expense.py#L130-L150)) |
| FINANCE: Documents | Documents | Documents app; name UNVERIFIED (not in odoo/odoo) | E | `documents.document` (UNVERIFIED) | UNVERIFIED | AI sort action on "Document" model (docs) [S12] |

Notes.

- The 20.0 release notes say approved expenses now create draft bills, and the "Employee Expenses" menu left Accounting. [S5]
- The 20.0 release notes rename the payment status "In Process" to "Paid". [S5]
- Studio (`web_studio`, Enterprise stub line 6) is optional, but it is the official UI for automation rules. Without Studio, rules are in Settings > Technical (developer mode). [S8]

### Extra modules for the two example workflows

| Need | Module(s) | Ed. | Source |
|---|---|---|---|
| Automation engine | `base_automation` (depends on base, digest, resource, mail, **sms**) | C | [manifest L16](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/__manifest__.py#L16) |
| SO and PO | `sale_management`, `purchase`, `sale_purchase` (auto) | C | manifests |
| Native SO -> PO (make-to-order + Buy route) | `sale_stock`, `purchase_stock`, `sale_purchase_stock` ("MTO Sale <-> Purchase", auto) | C | [manifest L10](https://github.com/odoo/odoo/blob/20.0/addons/sale_purchase_stock/__manifest__.py#L10) |
| Payment confirmation | `account_payment` (auto with account), `payment` + a provider module | C | [manifest L8](https://github.com/odoo/odoo/blob/20.0/addons/account_payment/__manifest__.py#L8) |
| Inter-company SO <-> PO | `account_inter_company_rules` (setting in base_setup) | E | [base_setup settings L21](https://github.com/odoo/odoo/blob/20.0/addons/base_setup/models/res_config_settings.py#L21) |
| WhatsApp send/receive | Odoo WhatsApp app | E | [S19] |
| WhatsApp (Community) | OCA `mail_gateway_whatsapp` (OCA/social 16.0-18.0; OCA/mail 19.0; not in 20.0) or a custom Cloud API module | C (AGPL-3) | [S34] |
| Odoo AI agent as the "WhatsApp agent" | AI app | E | [S10] |
| Chat box bot | `mail` (+ optional `mail_bot` pattern) | C | section 5 |

## 3. Native automation engine (20.0 source)

### base.automation fields

Main fields ([base_automation.py L134-257](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L134-L257)):

- `name`, `description`, `active`, `model_id` (required, non-abstract `ir.model`), `model_name`.
- `trigger` (selection, see below).
- `action_server_ids`: One2many to `ir.actions.server` through `base_automation_id`, with `default_usage='base_automation'`.
- `trg_selection_field_id` (selection value for "State/Priority is set to"), `trg_field_ref` (record for stage/tag triggers).
- `trg_date_id`, `trg_date_range`, `trg_date_range_mode` (after/before), `trg_date_range_type` (minutes/hour/day/month), `trg_date_calendar_id`.
- `filter_pre_domain` ("Before Update Domain"; not checked on create), `filter_domain` ("Apply on").
- `trigger_field_ids` (only these field changes fire the rule), `on_change_field_ids`.
- Webhook: `url`, `webhook_uuid`, `record_getter` (default `model.env[payload.get('_model')].browse(int(payload.get('_id')))`), `log_webhook_calls`.
- `last_run`.

### Trigger types

All values ([base_automation.py L161-186](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L161-L186)); groups from [trigger_selection_field.js L9-40](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/static/src/base_automation_trigger_selection_field.js#L9-L40):

| Group | Value | Label | How it runs |
|---|---|---|---|
| Values Updated | `on_stage_set`, `on_user_set`, `on_tag_set`, `on_state_set`, `on_priority_set`, `on_archive`, `on_unarchive` | "Stage is set to", ... | Patched `create`/`write`/`_compute_field_value`. `on_state_set` works only on a selection field named `state` or `x_studio_state` ([base_automation.py L561-562](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L561-L562)). |
| Custom | `on_create`, `on_create_or_write`, `on_unlink`, `on_change` | "On create", "On create and edit", "On deletion", "On UI change" | `on_change` allows only "Execute Code" actions ([base_automation.py L290-310](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L290-L310)). |
| Deprecated | `on_write` | "On update" | Use `on_create_or_write`. |
| Timing Conditions | `on_time`, `on_time_created`, `on_time_updated` | "Based on date field", "After creation", "After last update" | A cron checks them. Interval: 1 minute to 4 hours, 10 % of the shortest delay ([base_automation.py L704-719](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L704-L719), [base_automation.py L1161-1199](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L1161-L1199)). |
| Email Events | `on_message_received`, `on_message_sent` | "On incoming message", "On outgoing message" | Patched `message_post`; only on `mail.thread` models ([base_automation.py L155-159](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L155-L159), [base_automation.py L990-1012](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L990-L1012)). |
| External | `on_webhook` | "On webhook" | URL `/web/hook/<uuid>`; `record_getter` runs in `safe_eval` ([base_automation.py L272-278](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L272-L278), [base_automation.py L594-637](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L594-L637)). |

### ir.actions.server types

| State | Label | Added by | Main fields |
|---|---|---|---|
| `object_write` | Update Record | base ([ir_actions.py L591-597](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L591-L597)) | `update_path`, `update_field_id`, `update_property`, `evaluation_type` (value/sequence/equation), `value`, `resource_ref`, `selection_value`, `update_m2m_operation`, `update_boolean_value`, `html_value`, `sequence_id` |
| `object_create` | Create Record | base | `crud_model_id`, `value` (the name), `link_field_id`. The runner only calls `name_create(self.value)` ([ir_actions.py L1119-1132](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L1119-L1132)). |
| `object_copy` | Duplicate Record | base | `crud_model_id`, `resource_ref`, `link_field_id` |
| `code` | Execute Code | base | `code` (only group `base.group_system` can read or write it, [ir_actions.py L622-624](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L622-L624)) |
| `webhook` | Send Webhook Notification | base | `webhook_url`, `webhook_field_ids` (POST; always sends `_id`, `_model`, `_name`) |
| `multi` | Multi Actions | base | `child_ids`, run in `sequence` order ([ir_actions.py L1021-1026](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L1021-L1026)) |
| `next_activity`, `mail_post`, `log_note`, `followers`, `remove_followers` | Create Activity, Send Message, Log Note, Add/Remove Followers | `mail` ([mail ir_actions_server.py L23-39](https://github.com/odoo/odoo/blob/20.0/addons/mail/models/ir_actions_server.py#L23-L39)) | `template_id`, `mail_post_autofollow`, `log_note_note`, `followers_type`, `partner_ids`, `activity_*`, `activity_plan_id` |
| `sms` | Send SMS | `sms` ([sms ir_actions_server.py L11-13](https://github.com/odoo/odoo/blob/20.0/addons/sms/models/ir_actions_server.py#L11-L13)) | `sms_template_id` |
| "Send WhatsApp" | Send WhatsApp | WhatsApp app (E). Technical value UNVERIFIED. | WhatsApp template [S8] |
| "AI" | AI | AI app (E). Technical value UNVERIFIED. | Prompt / Instructions, Tools (server actions with "Use in AI") [S8], [S12] |
| "Request Signature" | Request Signature | Sign app (E) | Sign template, signers [S8] |

Common fields: `name`, `model_id`, `sequence` (default 5), `group_ids`, `usage` (`ir_actions_server`, `ir_cron`, `base_automation`), `base_automation_id` ([ir_actions.py L584-693](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L584-L693); [base_automation ir_actions_server.py L14-17](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/ir_actions_server.py#L14-L17)).

### How a module creates a rule in Python

Both are normal models, so a module uses the ORM. Constraints to respect: each action's `model_id` must equal the rule's model ([base_automation.py L259-270](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L259-L270)). An action with warnings refuses to run ([ir_actions.py L1217-1220](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L1217-L1220)).

```python
SO = env['ir.model']._get('sale.order')
state_sale = env['ir.model.fields.selection'].search([
    ('field_id.model', '=', 'sale.order'), ('field_id.name', '=', 'state'), ('value', '=', 'sale')])
rule = env['base.automation'].create({
    'name': 'AIWF-12: on SO confirm, create PO',
    'model_id': SO.id,
    'trigger': 'on_state_set',
    'trg_selection_field_id': state_sale.id,   # filter_domain becomes [('state', '=', 'sale')]
    'action_server_ids': [Command.create({
        'name': 'AIWF-12 step 1',
        'model_id': SO.id,
        'state': 'code',
        'code': "env['ai.workflow.step'].browse(41)._run(record)",  # fixed one-liner
    })],
})
```

This is a sketch from the source, not tested code.

### Order of actions

- `_process` runs `self.sudo().action_server_ids` one after another, for each record ([base_automation.py L801-807](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L801-L807)). The field order is `sequence,name,id` ([ir_actions.py L569](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L569)).
- The docs say: "By default, actions are executed in the order in which they were defined." [S8]
- A `multi` action runs its `child_ids` in sorted order ([ir_actions.py L1021-1026](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L1021-L1026)).
- If one action raises an error, `_process` re-raises it ([base_automation.py L809-812](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L809-L812)). The transaction then rolls back, so earlier actions in the same rule also roll back.

### Chained rules and recursion

- Rule B fires on a record that rule A created or changed. The patched `create` and `write` run for every ORM call, also inside an action ([base_automation.py L857-901](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L857-L901)).
- The guard: the context key `__action_done` maps each rule to the records it already processed. `_process` skips those records ([base_automation.py L759-783](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L759-L783)). So one rule runs at most once per record per transaction.
- Messages posted while rules run do not fire message triggers: the hook returns early when `__action_done` is in the context ([base_automation.py L997-998](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L997-L998)).
- I found no global depth or count limit in `base_automation.py` (20.0).
- The docs warn: without "When updating" fields, "the automated action may be executed multiple times per record". [S8]

### Safety limits

- Rule search and actions run in sudo mode: `_get_actions` searches with `sudo()`, and `_process` runs `self.sudo().action_server_ids` ([base_automation.py L673-683](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L673-L683), [base_automation.py L801-807](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L801-L807)).
- `ir.actions.server.run()` checks `group_ids`. If a rule has no groups, it checks write access on the model and the records ([ir_actions.py L1250-1277](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L1250-L1277)).
- Only `base.group_system` can see or edit Python code ([ir_actions.py L622-624](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L622-L624)).
- Code runs in `safe_eval`. It blocks `import` (only `_strptime`, `math`, `time` are pre-loaded), dunder names and opcodes outside a whitelist ([evaluation.py L66-79](https://github.com/odoo/odoo/blob/20.0/odoo/tools/safe_eval/evaluation.py#L66-L79), [evaluation.py L229-250](https://github.com/odoo/odoo/blob/20.0/odoo/tools/safe_eval/evaluation.py#L229-L250)). In 20.0 it also checks objects at run time (`--unsafe-policy`, default `log`).
- The code context gives `env`, `model`, `record`, `records`, `time`, `datetime`, `dateutil`, `timezone`, `float_compare`, `log`, `_logger`, `UserError`, `Command` [S8]; source: [ir_actions.py L1133-1171](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L1133-L1171).
- Webhook calls can be logged in `ir.logging` (`log_webhook_calls`). The UUID can be rotated ([base_automation.py L536-538](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L536-L538)).

## 4. Native Odoo AI (20.0)

### What it does (docs and release notes; Enterprise source is private)

- AI agents: a System Prompt, Skills (instructions plus tools), Knowledge sources, Subagents, and Triggers. "If an agent is not assigned any Skills, it can only provide information." [S11]
- Agent tools: "Generate image", "Web Search", "Self Update". [S11]
- Agent triggers: "On a schedule", "Based on a Date Field", "After creation", "After update". "Agents triggered automatically perform their tasks directly, without requesting user approval." [S11], [S12]
- AI server actions: a "Manager" (the AI action) picks one "Tool". A Tool is a normal server action with "Use in AI" and an "AI Schema" of arguments. "AI server actions do not automatically enforce business rules." [S12]
- AI fields: added in Studio or as property fields; types from Text to Tags; a daily cron fills empty AI fields. [S13]
- AI in chat: the AI icon or Ctrl+K opens an agent chat. "Open in Discuss" moves it to Discuss. [S10]
- AI in Live Chat: a "Livechat AI Agent" answers visitors and can create leads. [S10]
- MCP server: an Odoo database acts as a remote MCP server at `<database_url>/mcp` with OAuth or an API key with scope "MCP". It exposes server actions as tools. Default tools: Get Fields, Get Models, Retrieve initial context, Search, Read group. "Create Records" and "Update Records" exist but are hidden until an admin exposes them. [S14], [S15]

### Providers, edition, price

- Docs: "Odoo AI uses Odoo's In-App Purchase (IAP) service for AI requests." [S10]
- The AI API keys page says only "This page is currently under construction." [S16]
- 19.0 release notes: "ChatGPT 5.0 is now available" and "Use your own Gemini account as your Odoo AI provider." [S6]
- Whether your own keys still work in 20.0: UNVERIFIED.
- IAP page: 1.0 EUR per credit; packs of 10, 100, 500, 1,000 credits; 20 free credits for new accounts. "Credit usage varies based on the specific AI feature, task complexity, and the size of your request." [S17]
- Edition: the `ai` modules are not in odoo/odoo 20.0, so AI is Enterprise. The docs warn that installing the AI app on the Standard plan "automatically triggers an upsell to the Custom pricing plan". [S10]
- The pricing page lists "Agentic AI" only in the Custom plan, with Studio, multi-company, external API, Odoo.sh and on-premise. [S18]

### Can Odoo AI create automation rules from a sentence?

- No doc or release note says so. I found no such feature.
- Closest native features:
  1. A rule whose action is an AI Agent with Instructions [S8]. The AI then acts on each event. This is not a compiled rule.
  2. An agent "Trigger" tab with "I need help to choose", which "opens a conversation with the Odoo AI agent" to choose a trigger type. [S11]
  3. Agents "create records" and "update records" (20.0 notes) [S5]. MCP has "AI Tool: Create Records" [S15]. In theory these could write `base.automation` rows. Nothing documents or tests this; UNVERIFIED.

## 5. Chat box UI in Odoo

### (a) A bot user in Discuss

- OdooBot (`mail_bot`, Community, auto-install) overrides `discuss.channel._message_post_after_hook` and calls `mail.bot._apply_logic` ([mail_bot/models/discuss_channel.py L13-15](https://github.com/odoo/odoo/blob/20.0/addons/mail_bot/models/discuss_channel.py#L13-L15)).
- `_apply_logic` ignores the bot's own messages and non-comments. It answers with `channel.sudo().message_post(author_id=odoobot_id, message_type="comment", ...)` ([mail_bot.py L14-38](https://github.com/odoo/odoo/blob/20.0/addons/mail_bot/models/mail_bot.py#L14-L38)).
- The base hook is [discuss_channel.py L1499](https://github.com/odoo/odoo/blob/20.0/addons/mail/models/discuss/discuss_channel.py#L1499). `discuss.channel` inherits `mail.thread` ([discuss_channel.py L91](https://github.com/odoo/odoo/blob/20.0/addons/mail/models/discuss/discuss_channel.py#L91)).
- A custom module can copy this pattern. It needs a bot partner, one chat channel per user and an override of the hook. The override calls the LLM and replies with the preview. Discuss gives the UI, mobile, notifications and history for free.
- Odoo AI (Enterprise) also offers "Open in Discuss" for agent chats [S10]. Its hook code is private.

### (b) A custom OWL client action or systray item

- Client action: an `ir.actions.client` record with a `tag`, and a component in `registry.category("actions")`. [S27]
- Systray item: `registry.category("systray").add("myAddon.myItem", { Component })`, with an optional `sequence` and `isDisplayed`. [S28]
- Both need JS, XML templates, an asset bundle entry, and a controller or ORM calls for the LLM step.

### Size

- The Discuss bot is the smaller amount of code: Python only, about one model override plus data records. The OWL route adds a JS component, a template, assets and RPC code.
- OWL version: Odoo 20.0 bundles OWL `3.0.0-beta.2` (`3.0.0-alpha.49` at release). Odoo 19.0 bundles OWL `2.8.4` (section 1).

## 6. WhatsApp

### Odoo WhatsApp app (Enterprise; docs only)

- Edition: "WhatsApp is an Odoo Enterprise-only application that does not work in Odoo Community edition." [S19]
- Account type: it needs a "WhatsApp Business Platform" account. Personal and WhatsApp Business App accounts do not work. [S19]
- Connection: Odoo stores the Meta Phone Number ID, Access Token, App ID and WhatsApp Business Account ID. Odoo shows a Callback URL and a Webhook Verify Token that you paste into Meta's webhook setup. The callback URL must be public. Replace the temporary token with a permanent system-user token. [S19]
- Templates: create them in Odoo or in Meta. Categories: Marketing, Utility, Authentication. Header types: Text, Image, Video, Document, Location. Variables use `{{1}}`, `{{2}}`. Submit for approval, then "Sync Templates". [S19]
- Invoices: the docs show an invoice template body with a portal link variable ("To review your invoice or pay online: {{6}}"). [S19]
- Invoice PDF as an attachment: the docs list a "Document" header type. They do not say that Odoo attaches the invoice PDF automatically. UNVERIFIED (Enterprise source private).
- Receiving: "Odoo users can send and receive messages through Odoo's Discuss application." A customer-initiated chat opens a group chat with the channel operators. A reply within 15 days to a template opens a chat window. [S19]
- Server action: the automation docs list "Send WhatsApp": "select the appropriate WhatsApp Template". "One or more WhatsApp templates must be created." [S8]
- 20.0 additions: default recipients on templates, interactive templates, named parameters, number blocking, simpler account authentication. POS self-order receipts and eCommerce abandoned-cart follow-ups can use WhatsApp. [S5]

### A trigger on incoming WhatsApp messages?

- `base_automation` has no WhatsApp-specific trigger ([base_automation.py L161-186](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L161-L186)).
- `on_message_received` fires when `message_post` runs on a `mail.thread` model and the author is empty or a "share" partner (not an internal user). It skips notifications and internal notes ([base_automation.py L990-1012](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L990-L1012)).
- `discuss.channel` is a `mail.thread`. So an `on_message_received` rule on `discuss.channel` might fire for inbound WhatsApp messages. That depends on private Enterprise code: UNVERIFIED. Test it before you rely on it.

### Meta rules (Meta's own docs)

- "When a WhatsApp user messages you or calls you, a 24-hour timer called a customer service window starts." The timer resets on each new user message. [S30]
- "When the window closes, you can only send pre-approved template messages." [S30]
- "Template messages are the only type of message that can be sent to WhatsApp users outside of a customer service window." [S31]
- "Templates must have a status of APPROVED before they can be sent." Each template is authentication, marketing or utility, and the category "also factor[s] into pricing". [S31]
- Pricing: "Effective July 1, 2025 - Meta charges on a per-message basis". Meta charges only business-to-user messages. "Order confirmation" is a utility template example. [S32]
- Document messages: PDF up to 100 MB, by media ID or link. [S33]

### Community alternatives

| Project | Odoo versions | Licence | Note |
|---|---|---|---|
| OCA/social `mail_gateway_whatsapp` (+ `mail_gateway`) | 16.0, 17.0, 18.0 in OCA/social. In 19.0 the module moved to OCA/mail: https://github.com/OCA/mail/tree/19.0/mail_gateway_whatsapp (checked 2026-12-08; not yet in 20.0). | AGPL-3, Beta | "This module allows to respond whatsapp chats." It needs a WABA, a Meta app and a phone number. [S34] |
| Apps Store WhatsApp connectors (e.g. `open_whatsapp_connector`, `tus_meta_whatsapp_base` for 20.0) | various | mostly OPL-1 | Found in an Apps Store search; not reviewed. |
| Custom thin module on the Cloud API | any | yours | Send templates and documents through the Messages API; receive through a webhook (for example an `on_webhook` rule). |

## 7. Licences

### Texts

- Community: "Odoo is published under the GNU LESSER GENERAL PUBLIC LICENSE, Version 3 (LGPLv3)" (odoo/odoo `20.0` `LICENSE` file). The 20.0 docs licence page still says "Odoo 19" in its headings but states the same licences. [S24]
- OEEL-1 (Enterprise) text, key lines [S24]:
  - "can only be used (executed, modified, executed after modifications) with a valid Odoo Enterprise Subscription for the correct number of users."
  - "You may develop Odoo modules based on the Software and distribute them under the license of your choice, provided that it is compatible with the terms of the Odoo Enterprise Edition License (For example: LGPL, MIT, or proprietary licenses similar to this one)."
  - "It is forbidden to publish, distribute, sublicense, or sell copies of the Software or modified copies of the Software."
  - "The above copyright notice and this permission notice must be included in all copies or substantial portions of the Software."
- OPL-1 (Odoo Apps): you may "develop Odoo modules that use the Software as a library ... without copying any source code". It forbids reselling copies of the app itself. [S24]

### Answers

- Can a third party sell a module that depends on Enterprise? Yes, per OEEL-1, under a compatible licence (LGPL, MIT, or proprietary like OPL-1). The buyer still needs an Enterprise subscription to run it. Apps Store vendor rules for Enterprise dependencies: not checked, UNVERIFIED.
- Modifying or rebranding the Enterprise UI: OEEL-1 allows modification ("executed after modifications") for subscribers. It has no clause on branding or white-labelling. Two limits apply. Keep the copyright notice in copies. Keep the licence-check code unmodified (Subscription Agreement s.3 and s.6.1; breach fee "300% of the applicable list price") [S25]. Odoo trademark rules: not checked, UNVERIFIED.
- Enterprise as the base of a product for other businesses: the Agreement grants the Customer "a non-exclusive, non-transferable license" for its own Users [S25]. Each client business therefore needs its own Enterprise subscription (my reading). Odoo Partners may resell Enterprise subscriptions for a commission, and must not serve Enterprise to customers without a subscription [S26].
- Product on Community: LGPLv3 allows a commercial product. Your own separate modules can use any licence. Changes to LGPL files stay LGPL.

## 8. Prior art

Data from `gh api` on 2026-12-08 (stars; last push). "Fit" is my opinion.

| # | Project | What it does | Licence | Stars | Last push | Odoo version | Fit |
|---|---|---|---|---|---|---|---|
| 1 | [apexive/odoo-llm](https://github.com/apexive/odoo-llm) | LLM framework: providers (OpenAI, Anthropic, Mistral, Ollama, ...), `llm_tool` function calling, `llm_assistant`, chat threads, RAG, `llm_mcp_server` | LGPL-3 per manifests; GitHub detects no repo licence | 227 | 2026-11-09 | Branches 16.0, 18.0, 19.0. 18.0 has the full set; 19.0 has only llm, llm_tool, llm_mcp_server | Borrow ideas or use as the LLM layer: tool registry and chat UI exist. No rule compiler. |
| 2 | [myrrkel/odoo-ai](https://github.com/myrrkel/odoo-ai) | `ai_connector` (+ OpenAI, Anthropic, Mistral), `ai_chat` | LGPL-3 | 11 | 2026-12-03 | 16.0-19.0 | Borrow ideas: small provider abstraction. |
| 3 | [OCA/ai](https://github.com/OCA/ai) | `ai_oca_bridge` (bridge to external AI systems such as n8n), `ai_connection`, `ai_tool` | AGPL-3 | 60 | 2026-12-07 | 16.0-20.0 branches; 19.0 has 5 modules | Borrow ideas; good if the LLM step lives outside Odoo. |
| 4 | [OCA/automation](https://github.com/OCA/automation) `automation_oca` | Multi-step workflow automations beyond `base_automation` | AGPL-3, Beta | 29 | 2026-11-02 | 18.0 (19.0 branch empty) | Borrow ideas for the workflow model; no AI. |
| 5 | [ivnvxd/mcp-server-odoo](https://github.com/ivnvxd/mcp-server-odoo) | External MCP server for Odoo | MPL-2.0 | 424 | 2026-12-06 | (not checked) | Not a fit for the in-Odoo chat box; useful for dev testing. |
| 6 | [erpipe-org/mcp-odoo](https://github.com/erpipe-org/mcp-odoo) | MCP server, "gated writes, multi-instance" | MIT | 441 | 2026-08-25 | (not checked) | Borrow ideas: write gating. |
| 7 | [pantalytics/odoo-mcp-pro](https://github.com/pantalytics/odoo-mcp-pro) | MCP connector for Claude, ChatGPT, Cursor | NOASSERTION | 98 | 2026-12-06 | (not checked) | Not a fit; licence unclear. |
| 8 | [zarkidev/odoo-ai-agent-hub](https://github.com/zarkidev/odoo-ai-agent-hub) | "AI Agents for Odoo Community", from the Actions menu | LGPL-3 | 1 | 2026-07-23 | 19.0 | Borrow ideas; very young. |
| 9 | [alainbloos/odoo_os_ai](https://github.com/alainbloos/odoo_os_ai) | LLM computed fields via litellm | NOASSERTION | 3 | 2026-10-29 | 19.0 | Not a fit. |
| 10 | [martinpercu/Odoo-AI-Agent](https://github.com/martinpercu/Odoo-AI-Agent) | External LangGraph agent with "safe CRUD confirmation gates" | none | 12 | 2026-11-05 | (not checked) | Borrow the confirm-gate idea only; no licence. |
| 11 | [Apps Store: ai_automation_gt](https://apps.odoo.com/apps/modules/20.0/ai_automation_gt) | Rules that "execute AI actions when events occur"; prompt per rule | OPL-1, paid | n/a | n/a | 17.0-20.0 | Not a fit: AI at run time, no compile step. |
| 12 | [Apps Store: odoo_automations_studio](https://apps.odoo.com/apps/modules/19.0/odoo_automations_studio) | Visual flow builder; "AI generates complete flow with nodes, edges"; AI server action type | LGPL-3, paid | n/a | n/a | 18.0, 19.0 | Closest idea. It builds its own flow model, not native rules (per its page). |
| 13 | [Apps Store: sh_odoo_flow_engine](https://apps.odoo.com/apps/modules/20.0/sh_odoo_flow_engine) | Drag-and-drop flows; "Create workflow with AI"; OpenRouter | OPL-1, paid | n/a | n/a | 16.0-20.0 | Borrow ideas; own engine, closed licence. |
| 14 | [n8n](https://github.com/n8n-io/n8n) | Workflow tool with an Odoo node and AI features | Sustainable Use License (+ .ee files) | 213,434 | 2026-12-08 | Odoo node (XML-RPC) | Not a base: logic lives outside Odoo. Read the Sustainable Use License before you put it in a sold product. |
| 15 | [Activepieces](https://github.com/activepieces/activepieces) | AI workflow automation; has an Odoo piece | MIT (outside ee/) | 25,945 | 2026-12-08 | Odoo piece | Borrow ideas; external engine. |
| 16 | [Windmill](https://github.com/windmill-labs/windmill) | Code-first workflows and AI agents | AGPLv3 / Apache-2.0 / proprietary EE | 19,018 | 2026-12-08 | No Odoo integration in repo root (not searched further) | Not a fit. |
| 17 | [Node-RED](https://github.com/node-red/node-red) + [@feitas/node-red-odoo](https://www.npmjs.com/package/@feitas/node-red-odoo) | Flow tool + Odoo XML-RPC nodes | Apache-2.0 / ISC | 23,959 | 2026-12-07 | XML-RPC | Not a fit. |
| 18 | Odoo AI (Enterprise) | Agents, AI actions, MCP server | OEEL-1 | n/a | n/a | 19.0+, 20.0 | The native competitor. No sentence-to-rule compiler. |

Plain answer: nothing open compiles one sentence into native `base.automation` + `ir.actions.server` records with a preview. The closest items are paid Apps Store modules that build their own flow engines.

## 9. Feasibility check of the Gemini design

### Workflow A: "after an order is received, create a PO and an SO"

| Step | Native record | Gap | Native filler |
|---|---|---|---|
| "Order is received" | Ambiguous. `sale.order` `on_create` or `on_state_set` = sale; `pos.order` state = paid; or a webhook. | The LLM must ask which model. | Triggers exist for all three. |
| "Create a PO" | `object_create` only calls `name_create` ([ir_actions.py L1119-1132](https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_actions.py#L1119-L1132)). It cannot copy lines, vendor or prices. | Yes | Native MTO + Buy route (`sale_purchase_stock`) creates a PO from a confirmed SO, with no rule. Otherwise a pre-coded method in a `code` action. |
| "Create an SO" | Same limit. | Yes | Inter-company rules (Enterprise) create an SO from a PO between companies. Otherwise a pre-coded method. |

### Workflow B: "when the WhatsApp agent confirms an order, create X; after the payment is confirmed, send the invoice on WhatsApp"

| Step | Native record | Gap | Native filler |
|---|---|---|---|
| Agent confirms an order | If the agent confirms the SO, `state` -> sale fires `on_state_set`. | If "confirm" is only a chat message, there is no WhatsApp trigger. | `on_message_received` on `discuss.channel` (UNVERIFIED for WhatsApp); or `on_webhook` from an external agent. |
| Create X | Depends on X; simple records via `object_create` + `object_write` | Complex records need code. | Pre-coded methods. |
| "Wait for payment" across two records | No wait or join step in `base_automation`. | Yes | A second rule on `account.move`: `on_create_or_write` with `trigger_field_ids` = payment_state and `filter_domain` payment_state in (paid, in_payment). Computed `payment_state` changes are caught ([base_automation.py L903-938](https://github.com/odoo/odoo/blob/20.0/addons/base_automation/models/base_automation.py#L903-L938)). Or `account.payment` `on_state_set` = paid. |
| Find the SO's invoice | Not a field the rule sees directly. | Yes | The compiler records the link in `ai.workflow.definition`. A pre-coded method looks up the invoice from the SO (verify field names on 20.0). |
| Send the invoice on WhatsApp | Enterprise "Send WhatsApp" action with an approved template on `account.move` [S8]. | PDF attachment UNVERIFIED; Community has nothing. | Template with a portal-link variable (documented [S19]). In Community: a pre-coded method that renders the PDF and calls the Meta Messages API. |
| Business-initiated message | Meta rule | Outside the 24-hour window, only approved templates work. | A utility template approved in advance [S30], [S31]. |
| Delays ("3 days after") | `on_time` / `on_time_created` / `on_time_updated` | Cron precision: 1 min to 4 h. | Native. |

Verdict: yes, with a small set of pre-coded methods. Native records cover triggers, filters, order of steps and chaining. The methods must cover record creation with lines, cross-record lookups and WhatsApp in Community.

## Gemini claims checked

| Claim | Verdict | Source |
|---|---|---|
| "Odoo 20 Community was released in September 2026" | TRUE. "[REL] 20.0" on 2026-09-17; LGPLv3; docs say "September 2026". | [S3], [S7], [S5] |
| "Odoo 20 Enterprise includes native AI agents" | TRUE. Documented in 20.0; AI modules are not in Community; "Agentic AI" is Custom plan only. | [S11], [S18] |
| "...and built-in WhatsApp" | TRUE. "Enterprise-only application". It is not new: the 17.0 docs already have it. | [S19] |
| "those are proprietary" | TRUE. Enterprise is under OEEL-1. | [S24] |
| "cannot be white-labeled" | UNVERIFIED. OEEL-1 and the Subscription Agreement do not mention white-labelling. They require the copyright notice and unmodified licence-check code. Trademark rules not checked. | [S24], [S25] |
| "cannot be ... resold" | PARTLY. Selling copies is forbidden. Odoo Partners can resell subscriptions; each client needs its own subscription. | [S24], [S26] |
| Design: "Python writes native base.automation and ir.actions.server records" | TRUE. Both are normal ORM models. | section 3 |
| Design: whitelist + native records are enough for the examples | PARTLY. Native "Create Record" is name-only; no wait step; WhatsApp is Enterprise. | section 9 |

## Recommendations (agent's opinion)

1. Build on Odoo 20.0 Community plus `base_automation`. Keep Enterprise features (WhatsApp, AI) behind optional adapter modules.
2. Let the compiler emit a small set of triggers: `on_create_or_write` (with explicit `trigger_field_ids`, `filter_pre_domain`, `filter_domain`), `on_state_set`, `on_time*`, `on_webhook`, `on_message_received`. Each action is a `code` action with one fixed line. That line calls a whitelisted step by ID. Store step parameters as JSON on `ai.workflow.step`. Then no LLM text ever runs as code.
3. Validate the LLM JSON against a JSON schema, then against `fields_get()` and the whitelist. Show the preview as plain sentences and a list of records to create. Create rules inactive; activate them on confirm.
4. Track everything in `ai.workflow.definition` (rules, actions, versions, author, approver). Give it "Activate", "Deactivate" and "Delete all created records".
5. Prefer native features before custom steps: the MTO + Buy route for SO -> PO, payment providers for payment status, and Odoo templates for messages.
6. Start the chat box as a Discuss bot. Run the LLM call in a queued job or cron trigger, not inside the posting request. Add an OWL client action later for a rich preview. OWL 3 is still a pre-release build in 20.0, so keep custom JS small.
7. For WhatsApp on Community, write a thin Cloud API module (templates, documents, webhook in). The OCA gateway is not yet on 19.0 or 20.0.
8. Use apexive/odoo-llm (LGPL-3) or OCA/ai as the provider layer, or a direct API client. Do not put core logic in n8n if you plan to resell; its Sustainable Use License needs a legal check first.
9. If you sell the product to other businesses, keep your modules separate and under your own licence. Each client that wants Enterprise buys its own subscription.

## Open questions for the owner

1. Community or Enterprise? This decides WhatsApp, Odoo AI, Kitchen Display, Appointments, Documents, full Accounting and Studio.
2. Hosting: Odoo Online, Odoo.sh or self-host? Odoo.sh and on-premise are in the Custom plan only [S18]. Confirm that your host accepts a custom Python module.
3. Version: 20.0 (OWL 3 pre-release inside) or 19.0 (OWL 2.8.4, more third-party modules)?
4. Who is the "WhatsApp agent": an Odoo AI agent, an external bot, or a person? Which WhatsApp stack?
5. Which LLM provider (Gemini, OpenAI, Claude, local)? Where may customer data go?
6. In-house use only, or a product sold to other businesses?
7. Which user groups may create, approve and activate workflows?
8. Which actions go into the v1 whitelist?
9. Which languages must the chat box understand?
10. Does "order received" mean a sales order, a POS order, a web order, or a WhatsApp message?

## Sources

Code (odoo/odoo, branch `20.0`, head `9a5d489a07` on 2026-12-08) is linked inline with line ranges.

- [S1]: https://github.com/odoo/odoo/branches (branch list, owl.js history; via `gh api`)
- [S3]: https://github.com/odoo/odoo/commit/e264fedcb3dbc4d2e2d3511ff86f4dd104e63228 ("[REL] 20.0", 2026-09-17)
- [S4]: https://github.com/odoo/odoo/commits/saas-20.1/odoo/release.py ("[REL] saas-20.1", 2026-12-02)
- [S5]: https://www.odoo.com/odoo-20-release-notes
- [S6]: https://www.odoo.com/odoo-19-release-notes
- [S7]: https://www.odoo.com/documentation/20.0/administration/standard_extended_support.html
- [S8]: https://www.odoo.com/documentation/20.0/applications/studio/automated_actions.html
- [S9]: https://www.odoo.com/documentation/20.0/applications/studio/automated_actions/webhooks.html
- [S10]: https://www.odoo.com/documentation/20.0/applications/productivity/ai.html
- [S11]: https://www.odoo.com/documentation/20.0/applications/productivity/ai/agents.html
- [S12]: https://www.odoo.com/documentation/20.0/applications/productivity/ai/server-actions.html
- [S13]: https://www.odoo.com/documentation/20.0/applications/productivity/ai/fields.html
- [S14]: https://www.odoo.com/documentation/20.0/applications/productivity/ai/mcp_server.html
- [S15]: https://www.odoo.com/documentation/20.0/applications/productivity/ai/mcp_server/mcp_tools.html
- [S16]: https://www.odoo.com/documentation/20.0/applications/productivity/ai/apikeys.html
- [S17]: https://iap.odoo.com/iap/in-app-services/867
- [S18]: https://www.odoo.com/pricing-plan
- [S19]: https://www.odoo.com/documentation/20.0/applications/productivity/whatsapp.html
- [S20]: https://www.odoo.com/documentation/20.0/applications/sales/point_of_sale/extra/preparation.html
- [S21]: https://www.odoo.com/documentation/20.0/applications/sales/point_of_sale/restaurant.html
- [S22]: https://www.odoo.com/documentation/20.0/applications/productivity/appointments.html
- [S23]: https://www.odoo.com/documentation/20.0/applications/marketing/marketing_automation.html
- [S24]: https://www.odoo.com/documentation/20.0/legal/licenses.html (OEEL-1 and OPL-1 texts)
- [S25]: https://www.odoo.com/documentation/20.0/legal/terms/enterprise.html (Version 13, 2026-09-24)
- [S26]: https://www.odoo.com/documentation/20.0/legal/terms/partnership.html
- [S27]: https://www.odoo.com/documentation/20.0/developer/howtos/javascript_client_action.html
- [S28]: https://www.odoo.com/documentation/20.0/developer/reference/frontend/registries.html
- [S29]: https://www.odoo.com/documentation/20.0/developer/reference/backend/actions.html
- [S30]: https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/send-messages
- [S31]: https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/overview
- [S32]: https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing
- [S33]: https://developers.facebook.com/docs/whatsapp/cloud-api/messages/document-messages
- [S34]: https://github.com/OCA/social/tree/18.0/mail_gateway_whatsapp
- Docs source used for exact quotes: https://github.com/odoo/documentation/tree/20.0
- Odoo 20.0 licence file: https://github.com/odoo/odoo/blob/20.0/LICENSE
- Licences of workflow tools: https://github.com/n8n-io/n8n/blob/master/LICENSE.md, https://github.com/activepieces/activepieces/blob/main/LICENSE, https://github.com/windmill-labs/windmill/blob/main/LICENSE
- Odoo nodes: https://github.com/n8n-io/n8n/tree/master/packages/nodes-base/nodes/Odoo, https://github.com/activepieces/activepieces/tree/main/packages/pieces/community/odoo

[S1]: https://github.com/odoo/odoo/branches
[S3]: https://github.com/odoo/odoo/commit/e264fedcb3dbc4d2e2d3511ff86f4dd104e63228
[S4]: https://github.com/odoo/odoo/commits/saas-20.1/odoo/release.py
[S5]: https://www.odoo.com/odoo-20-release-notes
[S6]: https://www.odoo.com/odoo-19-release-notes
[S7]: https://www.odoo.com/documentation/20.0/administration/standard_extended_support.html
[S8]: https://www.odoo.com/documentation/20.0/applications/studio/automated_actions.html
[S9]: https://www.odoo.com/documentation/20.0/applications/studio/automated_actions/webhooks.html
[S10]: https://www.odoo.com/documentation/20.0/applications/productivity/ai.html
[S11]: https://www.odoo.com/documentation/20.0/applications/productivity/ai/agents.html
[S12]: https://www.odoo.com/documentation/20.0/applications/productivity/ai/server-actions.html
[S13]: https://www.odoo.com/documentation/20.0/applications/productivity/ai/fields.html
[S14]: https://www.odoo.com/documentation/20.0/applications/productivity/ai/mcp_server.html
[S15]: https://www.odoo.com/documentation/20.0/applications/productivity/ai/mcp_server/mcp_tools.html
[S16]: https://www.odoo.com/documentation/20.0/applications/productivity/ai/apikeys.html
[S17]: https://iap.odoo.com/iap/in-app-services/867
[S18]: https://www.odoo.com/pricing-plan
[S19]: https://www.odoo.com/documentation/20.0/applications/productivity/whatsapp.html
[S20]: https://www.odoo.com/documentation/20.0/applications/sales/point_of_sale/extra/preparation.html
[S21]: https://www.odoo.com/documentation/20.0/applications/sales/point_of_sale/restaurant.html
[S22]: https://www.odoo.com/documentation/20.0/applications/productivity/appointments.html
[S23]: https://www.odoo.com/documentation/20.0/applications/marketing/marketing_automation.html
[S24]: https://www.odoo.com/documentation/20.0/legal/licenses.html
[S25]: https://www.odoo.com/documentation/20.0/legal/terms/enterprise.html
[S26]: https://www.odoo.com/documentation/20.0/legal/terms/partnership.html
[S27]: https://www.odoo.com/documentation/20.0/developer/howtos/javascript_client_action.html
[S28]: https://www.odoo.com/documentation/20.0/developer/reference/frontend/registries.html
[S29]: https://www.odoo.com/documentation/20.0/developer/reference/backend/actions.html
[S30]: https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/send-messages
[S31]: https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/overview
[S32]: https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing
[S33]: https://developers.facebook.com/docs/whatsapp/cloud-api/messages/document-messages
[S34]: https://github.com/OCA/social/tree/18.0/mail_gateway_whatsapp
