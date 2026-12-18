import { patch } from "@web/core/utils/patch";
import { ListRenderer } from "@web/views/list/list_renderer";

// Run 8b D6: the set-up lists that end with "+ Add a line" in the prototype (facts-8b.md 1.1 and 2.2), by the action of the screen.
export const ADD_LINE = new Set([
    // CRM
    "sales_team.mail_activity_type_action_config_sales",
    "crm.mail_activity_plan_action_lead",
    "crm.crm_recurring_plan_action",
    "crm.crm_stage_action",
    "sales_team.sales_team_crm_tag_action",
    // Sales
    "tecbase.action_sale_order_tags",
    "sale.product_template_action",
    "product.attribute_action",
    "tecbase.action_product_variants",
    "delivery.action_delivery_carrier_form",
    "sale_management.sale_order_template_action",
    "sale_pdf_quote_builder.quotation_document_action",
    "account.action_payment_term_form",
    "product.product_category_action_form",
    "product.product_tag_action",
    "uom.uom_uom_action_list",
    // Purchase
    "purchase.product_normal_action_puchased",
    // Point of Sale
    "point_of_sale.pos_product_combo_choice_action",
    "point_of_sale.action_pos_payment_method_form",
    "point_of_sale.action_pos_preset_form",
    "point_of_sale.action_pos_printer_form",
    "point_of_sale.action_pos_bill",
    "pos_restaurant.action_restaurant_floor_form",
    "point_of_sale.action_pos_note_model",
    "point_of_sale.product_pos_category_action",
    "point_of_sale.pos_product_attribute_action",
    "pos_restaurant.action_pos_course",
    "account.action_tax_form",
    // Inventory
    "stock.action_package_view",
    "stock.action_warehouse_form",
    "stock.action_picking_type_list",
    "stock.action_location_form",
    "stock.action_routes_form",
    "stock.action_rules_form",
    "stock.action_storage_category",
    "stock.action_putaway_tree",
    "stock.action_orderpoint",
    "stock.action_package_type_view",
    "delivery.action_delivery_zip_prefix_list",
    "printer.manage_printers_action",
    "barcodes.action_barcode_nomenclature_form",
    // Invoicing and Expenses
    "account.product_product_action_sellable",
    "account.product_product_action_purchasable",
    "account.action_account_form",
    "account.action_account_journal_form",
    "account.action_account_fiscal_position_form",
    "account.action_account_journal_group_list",
    "account.action_tax_group",
    "account.rounding_list_action",
    "account.action_incoterms_tree",
    "analytic.action_analytic_distribution_model",
    "analytic.action_account_analytic_account_form",
    "analytic.account_analytic_plan_action",
    "base.action_currency_form",
    "hr_expense.hr_expense_product",
]);

patch(ListRenderer.prototype, {
    /** The row on a list of the table where New shows; a line list in a form keeps Odoo's own row (add_line.xml). Its click is New's. */
    get addLine() {
        return !this.isX2Many && !this.env.inDialog && this.canCreate && ADD_LINE.has(this.env.config.actionXmlId);
    },
});
