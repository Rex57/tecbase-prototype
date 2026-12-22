import { _t } from "@web/core/l10n/translation";
import { registerTemplateProcessor } from "@web/core/templates";
import { patch } from "@web/core/utils/patch";
import { KanbanController } from "@web/views/kanban/kanban_controller";
import { ListController } from "@web/views/list/list_controller";
import { SaleTemplateDropdown } from "@sale_management/views/components/template_dropdown";

// Run 8a D9: the text of the New button, by the action of the screen; a screen that is not here shows "New".
const NEW_BUTTONS = {
    "crm.crm_lead_action_pipeline": _t("New opportunity"),
    "crm.crm_lead_action_my_activities": _t("New opportunity"),
    "sales_team.crm_team_action_pipeline": _t("New team"),
    "base.action_partner_form": _t("New customer"),
    "crm.crm_lead_all_leads": _t("New lead"),
    "crm.crm_lead_action_forecast": _t("New opportunity"),
    "sales_team.crm_team_action_config": _t("New team"),
    "sales_team.crm_team_member_action": _t("New member"),
    "sales_team.mail_activity_type_action_config_sales": _t("New activity type"),
    "crm.mail_activity_plan_action_lead": _t("New plan"),
    "crm.crm_recurring_plan_action": _t("New plan"),
    "crm.crm_stage_action": _t("New stage"),
    "sales_team.sales_team_crm_tag_action": _t("New tag"),
    "tecbase.action_sale_order_tags": _t("New tag"),
    "crm.crm_lost_reason_action": _t("New reason"),
    "sale.action_service_material": _t("New line"),
    "account.res_partner_action_customer": _t("New customer"),
    "sale.product_template_action": _t("New product"),
    "product.attribute_action": _t("New attribute"),
    "product.product_pricelist_action2": _t("New pricelist"),
    "tecbase.action_product_variants": _t("New variant"),
    "loyalty.loyalty_program_discount_loyalty_action": _t("New programme"),
    "loyalty.loyalty_program_gift_ewallet_action": _t("New programme"),
    "delivery.action_delivery_carrier_form": _t("New method"),
    "sale_management.sale_order_template_action": _t("New template"),
    "sale_pdf_quote_builder.quotation_document_action": _t("New page"),
    "account.action_payment_term_form": _t("New payment term"),
    "product.product_category_action_form": _t("New category"),
    "product.product_tag_action": _t("New tag"),
    "uom.uom_uom_action_list": _t("New unit"),
    "purchase.purchase_rfq": _t("New request"),
    "purchase_requisition.action_purchase_requisition": _t("New agreement"),
    "purchase.product_normal_action_puchased": _t("New product"),
    "product.product_supplierinfo_type_action": _t("New vendor price"),
    "l10n_my_edi_pos.action_consolidated_invoices": _t("New consolidated invoice"),
    "point_of_sale.product_template_action_pos_product": _t("New product"),
    "point_of_sale.pos_product_combo_choice_action": _t("New combo"),
    "point_of_sale.pos_product_pricelist_action": _t("New pricelist"),
    "point_of_sale.action_pos_payment_method_form": _t("New method"),
    "point_of_sale.action_pos_preset_form": _t("New preset"),
    "point_of_sale.action_pos_printer_form": _t("New printer"),
    "point_of_sale.action_pos_bill": _t("New value"),
    "pos_restaurant.action_restaurant_floor_form": _t("New floor"),
    "point_of_sale.action_pos_note_model": _t("New note"),
    "point_of_sale.action_pos_config_tree": _t("New point of sale"),
    "point_of_sale.product_pos_category_action": _t("New category"),
    "point_of_sale.pos_product_attribute_action": _t("New attribute"),
    "pos_restaurant.action_pos_course": _t("New course"),
    "tecbase_kitchen.action_stations": _t("New station"),
    "account.action_tax_form": _t("New tax"),
    "stock.action_picking_tree_internal": _t("New transfer"),
    "stock.stock_picking_batch_action": _t("New batch"),
    "tecbase.action_wave_transfers": _t("New wave"),
    "stock.action_view_inventory_tree": _t("New count"),
    "stock.stock_scrapped_moves_action": _t("New scrap"),
    "stock_landed_costs.action_stock_landed_cost": _t("New landed cost"),
    "stock.product_template_action_product": _t("New product"),
    "stock.action_production_lot_form": _t("New lot/serial"),
    "stock.action_package_view": _t("New package"),
    "sale_stock.action_stock_picking_return_report": _t("New return"),
    "stock.action_warehouse_form": _t("New warehouse"),
    "stock.action_picking_type_list": _t("New operation type"),
    "stock.action_location_form": _t("New location"),
    "stock.action_routes_form": _t("New route"),
    "stock.action_rules_form": _t("New rule"),
    "stock.action_storage_category": _t("New category"),
    "stock.action_putaway_tree": _t("New rule"),
    "barcodes.action_barcode_nomenclature_form": _t("New nomenclature"),
    "stock.action_orderpoint": _t("New rule"),
    "stock.action_package_type_view": _t("New package type"),
    "delivery.action_delivery_zip_prefix_list": _t("New prefix"),
    "printer.manage_printers_action": _t("New printer"),
    "sale.action_quotations": _t("New quotation"),
    "sale.action_quotations_with_onboarding": _t("New quotation"),
    "sale.action_orders": _t("New quotation"),
    "purchase.purchase_form_action": _t("New purchase order"),
    "account.res_partner_action_supplier": _t("New vendor"),
    "stock.action_picking_tree_incoming": _t("New receipt"),
    "stock.action_picking_tree_outgoing": _t("New delivery"),
    "base.action_partner_category_form": _t("New tag"),
    "account.action_move_out_invoice": _t("New invoice"),
    "account.action_move_out_refund_type_non_legacy": _t("New credit note"),
    "account.action_move_in_invoice": _t("New bill"),
    "account.action_account_supplier_accounts": _t("New bank account"),
    "account.action_account_payments": _t("New payment"),
    "account.action_account_payments_payable": _t("New payment"),
    "account.product_product_action_sellable": _t("New product"),
    "account.product_product_action_purchasable": _t("New product"),
    "account.action_move_in_refund_type": _t("New refund"),
    "account.action_move_journal_line": _t("New entry"),
    "account.action_account_form": _t("New account"),
    "account.action_account_journal_form": _t("New journal"),
    "account.open_account_journal_dashboard_kanban": _t("New journal"),
    "account.action_account_fiscal_position_form": _t("New fiscal position"),
    "account.rounding_list_action": _t("New rounding"),
    "analytic.account_analytic_plan_action": _t("New plan"),
    "analytic.action_account_analytic_account_form": _t("New analytic account"),
    "analytic.action_analytic_distribution_model": _t("New model"),
    "account.action_account_journal_group_list": _t("New ledger"),
    "account.action_tax_group": _t("New tax group"),
    "account.action_incoterms_tree": _t("New incoterm"),
    "hr_expense.hr_expense_actions_my_all": _t("New expense"),
    "hr_expense.action_hr_expense_account": _t("New expense"),
    "hr_expense.hr_expense_product": _t("New category"),
    "base.action_res_users": _t("New user"),
    "base.action_res_groups": _t("New group"),
    "base.action_res_company_form": _t("New company"),
    "contacts.action_contacts": _t("Add contact"),
    "base.res_partner_industry_action": _t("New industry"),
    "base.action_country_state": _t("New state"),
    "base_address_extended.action_res_city_tree": _t("New city"),
    "base.action_country_group": _t("New country group"),
};

/** The component's template shows the text of the table. */
export function nameNewButton({ prototype }) {
    patch(prototype, {
        get newButtonText() {
            const { actionXmlId, viewType } = this.env.config;
            return (viewType !== "form" && NEW_BUTTONS[actionXmlId]) || _t("New");
        },
    });
}
[ListController, KanbanController, SaleTemplateDropdown].forEach(nameNewButton); // the hierarchy: hierarchy_button.js

// The text stands in Odoo's templates themselves: many views (CRM's, Sales', the till's) have a copy of them.
const TEMPLATES = ["web.ListView.Buttons", "web.KanbanView.Buttons", "sale_management.SaleTemplateDropdown", "web_hierarchy.HierarchyButtons"];
registerTemplateProcessor((doc) => {
    if (TEMPLATES.includes(doc.documentElement.getAttribute("t-name"))) {
        for (const button of doc.querySelectorAll("button:is([data-bounce-button], .o_hierarchy_button_add)")) { // the New button; Save and Discard have no such mark
            const text = doc.createElement("t");
            text.setAttribute("t-out", "this.newButtonText");
            button.replaceChildren(text);
            if (doc.documentElement.getAttribute("t-name").startsWith("web.")) { // the Contacts page has it in its title bar (contacts_page.js)
                button.setAttribute("t-if", `!this.env.config.contactsPage and (${button.getAttribute("t-if")})`);
            }
        }
    }
});
