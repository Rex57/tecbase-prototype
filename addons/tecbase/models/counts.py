"""Run 8b T-8: the count columns of the set-up lists (F8B 1.3 and 2.3; SP10, D5, D11).

Each count is a computed field that is not stored: one grouped read of the counted model for the whole page, with the user's rights.
A user who may read fewer records sees a smaller count; one who may not read the model sees 0, never an error.
Each count is what Odoo's own list of the counted records shows when it is filtered on the item (archived records hidden, as there).
Odoo's own counts stay where they are one grouped read (Lost reasons: leads_count, Analytic plans: account_count)."""

from collections import defaultdict

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.fields import Domain

from .figures import converted, day_start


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
        # The distinct products in stock at the location and its sublocations, as Odoo's stock of a location (child_of): one grouped read
        # by the location's path and the product, so that a product in two sublocations counts once. The page's paths are read with its
        # other columns.
        Quant, paths, found = self.env["stock.quant"], [path for path in self._origin.mapped("parent_path") if path], []
        if paths and Quant.has_access("read"):
            found = Quant._read_group(Domain("quantity", ">", 0) & Domain.OR(Domain("location_id.parent_path", "=like", f"{path}%") for path in paths),
                                      ["location_id.parent_path", "product_id"])
        for location in self:
            path = location._origin.parent_path
            location.tecbase_product_count = len({product for under, product in found if path and under.startswith(path)})


class StockRoute(models.Model):
    _inherit = "stock.route"

    tecbase_applies_to = fields.Char("Applies to", compute="_compute_tecbase_applies_to")
    tecbase_steps = fields.Char("Steps", compute="_compute_tecbase_steps")

    @api.depends("product_selectable", "product_categ_selectable", "warehouse_selectable", "package_type_selectable")
    def _compute_tecbase_applies_to(self):
        for route in self:
            route.tecbase_applies_to = ", ".join(label for on, label in (
                (route.product_selectable, self.env._("Products")), (route.product_categ_selectable, self.env._("Product categories")),
                (route.warehouse_selectable, self.env._("Warehouses")), (route.package_type_selectable, self.env._("Package types")),
            ) if on) or False

    def _compute_tecbase_steps(self):
        # The route's active rules in their order as chains of locations ("WH/Stock → WH/Output → Partners/Customers"); a rule with no source
        # starts at its operation type's (a receipt: the vendors). One grouped read of the page's rules, with the user's rights.
        Rule, ids, chains = self.env["stock.rule"], self._origin.ids, {}
        if ids and Rule.has_access("read"):
            rules = Rule._read_group([("route_id", "in", ids)], ["route_id", "location_src_id.complete_name", "picking_type_id.default_location_src_id.complete_name",
                                     "location_dest_id.complete_name"], ["sequence:min", "id:min"])
            for route, source, type_source, dest, _sequence, _id in sorted(rules, key=lambda rule: rule[4:]):
                chain = chains.setdefault(route.id, [])
                source = source or type_source
                if not chain or chain[-1][-1] != source:
                    chain.append([source])
                chain[-1].append(dest)
        for route in self:
            route.tecbase_steps = ", ".join(" → ".join(filter(None, chain)) for chain in chains.get(route._origin.id, ())) or False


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


class PosCategory(models.Model):
    _inherit = "pos.category"

    tecbase_product_count = fields.Integer("Products", compute="_compute_tecbase_product_count")

    def _compute_tecbase_product_count(self):
        # Odoo's product_count searches the subcategories level by level; this is one grouped read of the products by till category, and a
        # category counts its subcategories' products too, each once, as Odoo's (its Products button).
        Product, ids, found = self.env["product.template"], set(self._origin.ids), {}
        if ids and Product.has_access("read"):
            for category, products in Product._read_group([("pos_categ_ids", "!=", False)], ["pos_categ_ids"], ["id:array_agg"]):
                while category:
                    if category.id in ids:
                        found.setdefault(category.id, set()).update(products)
                    category = category.parent_id
        for category in self:
            category.tecbase_product_count = len(found.get(category._origin.id, ()))


class ResPartner(models.Model):
    """Run 8b T-9 (SP11): the figures of the customers lists of CRM and Sales. A contact person's orders are its company's, as in Odoo's sales
    report; Owed is Odoo's credit, with its field groups (Invoicing rights)."""

    _inherit = "res.partner"

    tecbase_order_count = fields.Integer("Orders", compute="_compute_tecbase_orders")
    tecbase_quote_count = fields.Integer("Open quotes", compute="_compute_tecbase_orders")
    tecbase_last_order = fields.Date("Last order", compute="_compute_tecbase_orders")
    tecbase_sales_year = fields.Monetary("Sales this year", compute="_compute_tecbase_sales_year")

    def _compute_tecbase_orders(self):
        # One grouped read: the confirmed orders, their last date, and the quotations not sent or sent.
        Order, ids, found = self.env["sale.order"], self._origin.ids, {}
        if ids and Order.has_access("read"):
            for customer, state, count, last in Order._read_group(
                Domain("partner_id.commercial_partner_id", "in", ids) & Domain("state", "in", ("draft", "sent", "sale")),
                ["partner_id.commercial_partner_id", "state"], ["__count", "date_order:max"],
            ):
                orders, quotes, latest = found.get(customer.id, (0, 0, False))
                if state == "sale":
                    found[customer.id] = (orders + count, quotes, fields.Datetime.context_timestamp(self, last).date())
                else:
                    found[customer.id] = (orders, quotes + count, latest)
        for partner in self:
            partner.tecbase_order_count, partner.tecbase_quote_count, partner.tecbase_last_order = found.get(partner._origin.id, (0, 0, False))

    def _compute_tecbase_sales_year(self):
        # This year's confirmed orders before tax, in the active company's currency (as the customers' figure card).
        year = fields.Date.context_today(self).replace(month=1, day=1)
        put_counts(self, "tecbase_sales_year", "sale.order", "partner_id.commercial_partner_id", Domain("state", "=", "sale")
                   & Domain("date_order", ">=", day_start(self.env, year)) & Domain("date_order", "<", day_start(self.env, year + relativedelta(years=1))),
                   "amount_untaxed:sum_currency")


class CrmTeam(models.Model):
    """Run 8b T-9 (SP11): the figures of the teams lists. No Target and no Progress: no data in Odoo (D5)."""

    _inherit = "crm.team"

    tecbase_member_count = fields.Integer("Members", compute="_compute_tecbase_member_count")
    tecbase_open_count = fields.Integer("Open opportunities", compute="_compute_tecbase_pipeline")
    tecbase_pipeline = fields.Monetary("Pipeline", compute="_compute_tecbase_pipeline", currency_field="tecbase_currency_id")
    tecbase_invoiced = fields.Monetary("Invoiced this month", compute="_compute_tecbase_invoiced", currency_field="tecbase_currency_id")
    tecbase_currency_id = fields.Many2one("res.currency", compute="_compute_tecbase_currency_id")  # a team of no company has no currency_id

    def _compute_tecbase_currency_id(self):
        self.tecbase_currency_id = self.env.company.currency_id

    def _tecbase_sums(self, model, domain, field):
        """{team id: (count, the sum of field)}: each company's amounts (in its currency) in the active company's currency (review F2)."""
        Model, ids, found = self.env[model], self._origin.ids, defaultdict(lambda: [0, []])
        if ids and Model.has_access("read"):
            for team, company, count, amount in Model._read_group(Domain("team_id", "in", ids) & Domain(domain), ["team_id", "company_id"], ["__count", f"{field}:sum"]):
                found[team.id][0] += count
                found[team.id][1].append(((company or self.env.company).currency_id, amount))
        return {team: (count, converted(self.env, pairs)) for team, (count, pairs) in found.items()}

    def _compute_tecbase_member_count(self):
        put_counts(self, "tecbase_member_count", "crm.team.member", "crm_team_id")

    def _compute_tecbase_pipeline(self):
        # The open opportunities: not won (a lost one is archived), not leads; their expected revenue (each company's, in the active company's currency).
        found = self._tecbase_sums("crm.lead", [("type", "=", "opportunity"), ("stage_id.is_won", "=", False)], "expected_revenue")
        for team in self:
            team.tecbase_open_count, team.tecbase_pipeline = found.get(team._origin.id, (0, 0))

    def _compute_tecbase_invoiced(self):
        # This month's posted customer invoices of the team before tax, less its credit notes (the signed amount of each company, in the active company's currency).
        month = fields.Date.context_today(self).replace(day=1)
        found = self._tecbase_sums("account.move", [
            ("move_type", "in", ("out_invoice", "out_refund")), ("state", "=", "posted"),
            ("invoice_date", ">=", month), ("invoice_date", "<", month + relativedelta(months=1)),
        ], "amount_untaxed_signed")
        for team in self:
            team.tecbase_invoiced = found.get(team._origin.id, (0, 0))[1]

    @api.model
    def _get_view_cache_key(self, view_id=None, view_type="form", **options):
        """The views are cached once for all users: who may read invoices gets his own list (below)."""
        return (*super()._get_view_cache_key(view_id, view_type, **options), self.env["account.move"].has_access("read"))

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        """Invoiced this month only for who may read invoices (D-b): its column leaves the list of the others."""
        arch, view = super()._get_view(view_id, view_type, **options)
        if view_type == "list" and not self.env["account.move"].has_access("read"):
            for field in arch.xpath("//field[@name='tecbase_invoiced']"):
                field.getparent().remove(field)
        return arch, view
