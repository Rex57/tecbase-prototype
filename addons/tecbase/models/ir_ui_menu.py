import logging

from odoo import fields, models

_logger = logging.getLogger(__name__)


def line(n, one, many, warning=False):
    """A count line of a tile: "1 quotation", "2 quotations"; a warning only when there is something to do."""
    return {"text": f"{n} {one if n == 1 else many}", "warning": warning and n > 0}


def crm_counts(env):
    Lead = env["crm.lead"]
    open_ = [("type", "=", "opportunity"), ("probability", "<", 100)]  # Odoo's "Open Opportunities"
    return [
        line(Lead.search_count(open_), "open opportunity", "open opportunities"),
        line(Lead.search_count([*open_, ("activity_state", "=", "overdue")]), "with an overdue activity", "with an overdue activity", warning=True),
    ]


def sale_counts(env):
    Order = env["sale.order"]
    return [
        line(Order.search_count([("state", "in", ("draft", "sent"))]), "quotation", "quotations"),
        line(Order.search_count([("state", "=", "sale")]), "sales order", "sales orders"),
    ]


def pos_counts(env):
    return [line(env["pos.session"].search_count([("state", "!=", "closed")]), "session open", "sessions open")]


def contact_counts(env):
    return [line(env["res.partner"].search_count([]), "contact", "contacts")]


def purchase_counts(env):
    return [
        line(env["purchase.order"].search_count([("state", "=", "purchase")]), "purchase order", "purchase orders"),
        line(env["res.partner"].search_count([("supplier_rank", ">", 0)]), "vendor", "vendors"),
    ]


def stock_counts(env):
    Picking = env["stock.picking"]
    today = fields.Date.context_today(Picking)
    # Odoo's "Late" filter (stock_picking_views.xml), without its computed deadline-issue flag
    late = [("state", "in", ("assigned", "waiting", "confirmed")), "|", ("scheduled_date", "<", today), ("date_deadline", "<", today)]
    return [
        line(Picking.search_count([("state", "=", "assigned")]), "transfer ready", "transfers ready"),
        line(Picking.search_count(late), "late", "late", warning=True),
    ]


def invoice_counts(env):
    Move = env["account.move"]
    invoices = Move.search_count([("move_type", "=", "out_invoice"), ("state", "!=", "cancel")])
    drafts = Move.search_count([("move_type", "in", ("out_invoice", "in_invoice")), ("state", "=", "draft")])
    to_confirm = line(drafts, "draft to confirm", "drafts to confirm", warning=True) if drafts else {"text": env._("All posted"), "warning": False}
    return [line(invoices, "invoice", "invoices"), to_confirm]


def expense_counts(env):
    return [line(env["hr.expense"].search_count([("state", "=", "submitted")]), "expense to approve", "expenses to approve")]


def employee_counts(env):
    return [line(env["hr.employee"].search_count([]), "employee", "employees")]


# The Base apps' count lines (D1), each a search_count as the current user (record rules apply):
# root menu xmlid -> function(env) -> lines.
BASE_COUNTS = {
    "crm.crm_menu_root": crm_counts,
    "sale.sale_menu_root": sale_counts,
    "point_of_sale.menu_point_root": pos_counts,
    "contacts.menu_contacts": contact_counts,
    "purchase.menu_purchase_root": purchase_counts,
    "stock.menu_stock_root": stock_counts,
    "account.menu_finance": invoice_counts,
    "hr_expense.menu_hr_expense_root": expense_counts,
    "hr.menu_hr_root": employee_counts,
}


class IrUiMenu(models.Model):
    _inherit = "ir.ui.menu"

    def _tecbase_home_counts(self):
        counts = super()._tecbase_home_counts()
        for xmlid, count in BASE_COUNTS.items():
            menu = self.env.ref(xmlid, raise_if_not_found=False)
            if menu not in self:
                continue
            try:
                with self.env.cr.savepoint():
                    counts[menu.id] = count(self.env)
            except Exception:
                _logger.warning("Apps home: the counts of %s failed", menu.name, exc_info=True)
        return counts
