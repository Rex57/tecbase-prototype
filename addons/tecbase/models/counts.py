"""Run 8b T-8: the count columns of the set-up lists (F8B 1.3 and 2.3; SP10, D5, D11).

Each count is a computed field that is not stored: one grouped read of the counted model for the whole page, with the user's rights.
A user who may read fewer records sees a smaller count; one who may not read the model sees 0, never an error.
Each count is what Odoo's own list of the counted records shows when it is filtered on the item (archived records hidden, as there).
Odoo's own counts stay where they are one grouped read (Lost reasons: leads_count, Analytic plans: account_count)."""

from odoo import fields, models
from odoo.fields import Domain


def put_counts(records, fname, model, group, domain=(), aggregate="__count"):
    """records[fname] = the aggregate of the records of `model` grouped by `group` (a many2one or many2many to records)."""
    Model, ids = records.env[model], records._origin.ids
    found = {}
    if ids and Model.has_access("read"):
        found = {item.id: value for item, value in Model._read_group(Domain(group, "in", ids) & Domain(domain), [group], [aggregate])}
    for record in records:
        record[fname] = found.get(record._origin.id) or 0


class CrmRecurringPlan(models.Model):
    _inherit = "crm.recurring.plan"

    tecbase_opportunity_count = fields.Integer("Opportunities", compute="_compute_tecbase_opportunity_count")

    def _compute_tecbase_opportunity_count(self):
        put_counts(self, "tecbase_opportunity_count", "crm.lead", "recurring_plan", [("type", "=", "opportunity")])  # the Pipeline's list


class CrmTag(models.Model):
    _inherit = "crm.tag"

    tecbase_lead_count = fields.Integer("Used on", compute="_compute_tecbase_lead_count")  # CRM's list: leads and opportunities
    tecbase_order_count = fields.Integer("Orders", compute="_compute_tecbase_order_count")  # Sales' list: quotations and orders

    def _compute_tecbase_lead_count(self):
        put_counts(self, "tecbase_lead_count", "crm.lead", "tag_ids")

    def _compute_tecbase_order_count(self):
        put_counts(self, "tecbase_order_count", "sale.order", "tag_ids")


class ProductPricelist(models.Model):
    _inherit = "product.pricelist"

    tecbase_rule_count = fields.Integer("Rules", compute="_compute_tecbase_rule_count")

    def _compute_tecbase_rule_count(self):
        put_counts(self, "tecbase_rule_count", "product.pricelist.item", "pricelist_id")


class SaleOrderTemplate(models.Model):
    _inherit = "sale.order.template"

    tecbase_line_count = fields.Integer("Lines", compute="_compute_tecbase_line_count")
    tecbase_order_count = fields.Integer("Used", compute="_compute_tecbase_order_count")

    def _compute_tecbase_line_count(self):
        put_counts(self, "tecbase_line_count", "sale.order.template.line", "sale_order_template_id", [("display_type", "=", False)])  # not sections and notes

    def _compute_tecbase_order_count(self):
        put_counts(self, "tecbase_order_count", "sale.order", "sale_order_template_id")


class AccountPaymentTerm(models.Model):
    _inherit = "account.payment.term"

    tecbase_partner_count = fields.Integer("Used by", compute="_compute_tecbase_partner_count")

    def _compute_tecbase_partner_count(self):
        # D5: the contacts with the term as customer or vendor term, each once; one grouped read by both terms (of the active company).
        Partner, ids, found = self.env["res.partner"], set(self._origin.ids), {}
        if ids and Partner.has_access("read"):
            for customer, vendor, count in Partner._read_group(
                Domain("property_payment_term_id", "in", list(ids)) | Domain("property_supplier_payment_term_id", "in", list(ids)),
                ["property_payment_term_id", "property_supplier_payment_term_id"], ["__count"],
            ):
                for term in {customer.id, vendor.id} & ids:
                    found[term] = found.get(term, 0) + count
        for term in self:
            term.tecbase_partner_count = found.get(term._origin.id, 0)


class RestaurantFloor(models.Model):
    _inherit = "restaurant.floor"

    tecbase_table_count = fields.Integer("Tables", compute="_compute_tecbase_table_count")
    tecbase_seat_count = fields.Integer("Seats", compute="_compute_tecbase_seat_count")

    def _compute_tecbase_table_count(self):
        put_counts(self, "tecbase_table_count", "restaurant.table", "floor_id")

    def _compute_tecbase_seat_count(self):
        put_counts(self, "tecbase_seat_count", "restaurant.table", "floor_id", aggregate="seats:sum")


class StockWarehouse(models.Model):
    _inherit = "stock.warehouse"

    tecbase_location_count = fields.Integer("Locations", compute="_compute_tecbase_location_count")

    def _compute_tecbase_location_count(self):
        put_counts(self, "tecbase_location_count", "stock.location", "warehouse_id", [("usage", "=", "internal")])  # the list's "Internal" filter


class StockLocation(models.Model):
    _inherit = "stock.location"

    tecbase_product_count = fields.Integer("Products", compute="_compute_tecbase_product_count")

    def _compute_tecbase_product_count(self):
        # The products in stock at the location itself (not its sublocations: a product in two of them would count twice).
        put_counts(self, "tecbase_product_count", "stock.quant", "location_id", [("quantity", ">", 0)], "product_id:count_distinct")


class BarcodeNomenclature(models.Model):
    _inherit = "barcode.nomenclature"

    tecbase_rule_count = fields.Integer("Rules", compute="_compute_tecbase_rule_count")

    def _compute_tecbase_rule_count(self):
        put_counts(self, "tecbase_rule_count", "barcode.rule", "barcode_nomenclature_id")


class AccountJournalGroup(models.Model):
    _inherit = "account.journal.group"

    tecbase_journal_count = fields.Integer("Journals", compute="_compute_tecbase_journal_count")

    def _compute_tecbase_journal_count(self):
        put_counts(self, "tecbase_journal_count", "account.journal", "journal_group_id")


class AccountTaxGroup(models.Model):
    _inherit = "account.tax.group"

    tecbase_tax_count = fields.Integer("Taxes", compute="_compute_tecbase_tax_count")

    def _compute_tecbase_tax_count(self):
        put_counts(self, "tecbase_tax_count", "account.tax", "tax_group_id")


class ProductCategory(models.Model):
    _inherit = "product.category"

    tecbase_product_count = fields.Integer("Products", compute="_compute_tecbase_product_count")

    def _compute_tecbase_product_count(self):
        # Odoo's product_count searches each category's children by itself; this is one grouped read by the category's path,
        # and a category counts the products of its subcategories, as Odoo's (its Products button opens categ_id child_of).
        # The page's paths are read with its other columns.
        Product, paths, found = self.env["product.template"], [path for path in self._origin.mapped("parent_path") if path], []
        if paths and Product.has_access("read"):
            found = Product._read_group(Domain.OR(Domain("categ_id.parent_path", "=like", f"{path}%") for path in paths), ["categ_id.parent_path"], ["__count"])
        for category in self:
            path = category._origin.parent_path
            category.tecbase_product_count = sum(count for under, count in found if path and under.startswith(path))
