"""Run 8b T-11 (D8, F8B 1.6): the stock page, three pages of the Dashboard view linked by a tab strip (static/src/dashboard_view.js):
Items (Inventory / Reporting / Stock), Locations (Stock by Location) and Movements (Moves History). Read with the user's rights; the cost
and the value of stock only for who may read Odoo's value of stock (stock managers, stock_account's field groups)."""

from collections import defaultdict

from odoo import api, fields, models
from odoo.exceptions import AccessError
from odoo.fields import Domain

from .figures import NO_VALUE, day_and_time, money, number, panel, sees_stock_value, stock_values

COLUMNS = 5  # the prototype's location columns at most; the rest is summed in "Other"
ROWS = 80  # a page of 80 products or moves, as a list's page; with more, the page says so and points to Odoo's list


def stock_user(env):
    """The stock page is for Inventory users (its menus): another user gets an access error, not the stock figures Odoo lets him read."""
    if not env.user.has_group("stock.group_stock_user"):
        raise AccessError(env._("Only Inventory users see the stock page."))


def table(key, title, columns, rows, note=""):
    return {**panel(key, "table", title, rows, wide=True), "columns": [{"label": label, "numeric": numeric} for label, numeric in columns], "note": note}


def more(records, domain, what):
    """A full page (ROWS) of the search: how many it shows of how many, and Odoo's list for all; "" when the page shows them all."""
    count = records.search_count(domain) if len(records) == ROWS else len(records)
    return records.env._("%(shown)s of %(count)s %(what)s: the List view shows them all.", shown=len(records), count=count, what=what) if count > len(records) else ""


class ProductProduct(models.Model):
    _inherit = "product.product"

    @api.model
    def tecbase_tab_counts(self, domain, page):
        """The count of each tab of the stock page (P/erp-modules.js:46): the search's for the page shown; for the others, what their page
        shows when it opens (its action's domain and default filter: storable products, internal locations with stock, done moves)."""
        stock_user(self.env)
        mine = lambda name, default: domain if page == name else default
        return {
            "items": self.search_count(mine("items", [("is_storable", "=", True)])),
            "locations": len(self.env["stock.quant"]._read_group(Domain(mine("locations", [])) & Domain("location_id.usage", "=", "internal") & Domain("quantity", "!=", 0), ["location_id"])),
            "movements": self.env["stock.move.line"].search_count(mine("movements", [("state", "=", "done")])),
        }

    @api.model
    def tecbase_panels(self, domain, page):
        """Items: a row per product, its stock in each internal location with its sublocations (the five biggest, the rest in "Other"), its
        reorder level, and for a manager its cost and the value of its stock."""
        stock_user(self.env)
        _ = self.env._
        products = self.search(domain, limit=ROWS)
        tops = {}  # a location's path -> the internal location at its top, whose column it is in
        internal = self.env["stock.location"].search_fetch([("usage", "=", "internal")], ["parent_path", "complete_name"])
        ids = {location.id: location for location in internal}
        held = defaultdict(float)  # (product, column) -> quantity
        for product, path, quantity in self.env["stock.quant"]._read_group(
            [("product_id", "in", products.ids), ("location_id.usage", "=", "internal"), ("quantity", "!=", 0)], ["product_id", "location_id.parent_path"], ["quantity:sum"],
        ):
            # None: an archived internal location with no active one above it (a quant put there after its archive): in "Other"
            top = tops.setdefault(path, next((ids[int(part)] for part in path.split("/") if part and int(part) in ids), None))
            held[product, top] += quantity
        totals = defaultdict(float)
        for (_product, top), quantity in held.items():
            totals[top] += quantity
        shown = sorted(filter(None, totals), key=lambda top: (-totals[top], top.complete_name))[:COLUMNS]
        other = len(totals) > len(shown)
        reorder = dict(self.env["stock.warehouse.orderpoint"]._read_group([("product_id", "in", products.ids)], ["product_id"], ["product_min_qty:sum"]))
        value = sees_stock_value(self.env)
        worth = stock_values(self.env, [("product_id", "in", products.ids), ("location_id.usage", "=", "internal")], ["product_id"]) if value else {}
        rows = []
        for product in products:
            quantities = [held[product, top] for top in shown]
            rest = sum(quantity for (item, top), quantity in held.items() if item == product and top not in shown)
            total = sum(quantities) + rest
            level = number(self.env, reorder.get(product, 0))
            valued, amount = worth.get((product,), (0, 0))
            rows.append([
                {"text": product.with_context(display_default_code=False).display_name, "code": product.default_code or "",  # P/erp-modules.js:58: a link, the code under it
                 "res_model": product._name, "res_id": product.id},
                product.uom_id.name, *(number(self.env, quantity) for quantity in quantities), *([number(self.env, rest)] if other else []),
                {"text": level, "note": _("Below reorder level")} if total < reorder.get(product, 0) else level,  # P/erp-modules.js:58-59
                *([money(self.env, amount / valued if valued else product.standard_price), money(self.env, amount)] if value else []),
            ])
        columns = [(_("Item"), False), (_("Units"), False), *((top.complete_name, True) for top in shown), *([(_("Other"), True)] if other else []),
                   (_("Reorder level"), True), *([(_("Avg. cost"), True), (_("Stock value"), True)] if value else [])]
        return [table("items", _("Items"), columns, rows, more(products, domain, _("products")))]


class StockQuant(models.Model):
    _inherit = "stock.quant"

    @api.model
    def tecbase_panels(self, domain, page):
        """Locations: a card per internal location with stock of the search, three a row (P/erp-modules.js:47): "type · address", its warehouse, and
        for a manager its stock's value."""
        stock_user(self.env)
        _ = self.env._
        value = sees_stock_value(self.env)
        shown = Domain(domain) & Domain("location_id.usage", "=", "internal") & Domain("quantity", "!=", 0)
        locations = [location for [location] in self._read_group(shown, ["location_id"])]
        worth = stock_values(self.env, shown, ["location_id"]) if value else {}
        usage = dict(self.env["stock.location"]._fields["usage"]._description_selection(self.env))
        def meta(location):
            address = location.warehouse_id.partner_id
            return " · ".join(filter(None, [usage[location.usage], ", ".join(filter(None, [address.street, address.city]))]))

        return [{**panel(f"location_{location.id}", "lines", location.complete_name, [
            {"label": _("Warehouse"), "text": location.warehouse_id.name or NO_VALUE},
            *([{"label": _("Stock value"), "text": money(self.env, worth.get((location,), (0, 0))[1])}] if value else []),
        ]), "meta": meta(location), "card": True} for location in sorted(locations, key=lambda location: location.complete_name)]

    def action_view_quants(self):
        """Stock by Location opens on its Dashboard page (D8), Odoo's list one click away."""
        action = super().action_view_quants()
        return {**action, "view_mode": f"dashboard,{action['view_mode']}", "views": [(self.env.ref("tecbase.stock_quant_dashboard").id, "dashboard"), *action["views"]]}


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    @api.model
    def tecbase_panels(self, domain, page):
        """Movements: the search's moves, the newest first: when, the product, from, to, the quantity (+ into stock, - out of it), the document."""
        stock_user(self.env)
        _ = self.env._
        rows = []
        today = fields.Date.context_today(self.env.user)
        lines = self.search(domain, limit=ROWS, order="date desc, id desc")
        for line in lines:
            into, out = line.location_dest_id.usage == "internal", line.location_id.usage == "internal"
            sign = "+" if into and not out else "-" if out and not into else ""
            when = day_and_time(self.env, line.date)
            if fields.Datetime.context_timestamp(self.env.user, line.date).date() == today:
                when = _("Today %s", when)  # P/erp-modules.js: "Today 08:10"
            rows.append([when, line.product_id.display_name, line.location_id.complete_name, line.location_dest_id.complete_name,
                         {"text": sign + number(self.env, line.quantity), "tone": {"+": "in", "-": "out"}.get(sign, "")}, line.reference or ""])  # erp-in, erp-out
        columns = [(_("When"), False), (_("Item"), False), (_("From"), False), (_("To"), False), (_("Quantity"), True), (_("Source document"), False)]
        return [table("movements", _("Movements"), columns, rows, more(lines, domain, _("moves")))]
