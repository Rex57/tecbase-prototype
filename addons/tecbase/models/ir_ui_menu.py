import logging

from odoo import fields, models

_logger = logging.getLogger(__name__)


def line(n, one, many, warning=False):
    """A count line of a tile from translated texts ("%s quotation", "%s quotations"); a warning only when there is something to do."""
    return {"text": (one if n == 1 else many) % n, "warning": warning and n > 0}


def crm_counts(env):
    Lead = env["crm.lead"]
    open_ = [("type", "=", "opportunity"), ("probability", "<", 100)]  # Odoo's "Open Opportunities"
    return [
        line(Lead.search_count(open_), env._("%s open opportunity"), env._("%s open opportunities")),
        line(Lead.search_count([*open_, ("activity_state", "=", "overdue")]), env._("%s with an overdue activity"), env._("%s with an overdue activity"), warning=True),
    ]


def sale_counts(env):
    Order = env["sale.order"]
    return [
        line(Order.search_count([("state", "in", ("draft", "sent"))]), env._("%s quotation"), env._("%s quotations")),
        line(Order.search_count([("state", "=", "sale")]), env._("%s sales order"), env._("%s sales orders")),
    ]


def pos_counts(env):
    return [line(env["pos.session"].search_count([("state", "!=", "closed")]), env._("%s session open"), env._("%s sessions open"))]


def contact_counts(env):
    return [line(env["res.partner"].search_count([]), env._("%s contact"), env._("%s contacts"))]


def purchase_counts(env):
    return [
        line(env["purchase.order"].search_count([("state", "=", "purchase")]), env._("%s purchase order"), env._("%s purchase orders")),
        line(env["res.partner"].search_count([("supplier_rank", ">", 0)]), env._("%s vendor"), env._("%s vendors")),
    ]


def stock_counts(env):
    Picking = env["stock.picking"]
    today = fields.Date.context_today(Picking)
    # Odoo's "Late" filter (stock_picking_views.xml), without its computed deadline-issue flag
    late = [("state", "in", ("assigned", "waiting", "confirmed")), "|", ("scheduled_date", "<", today), ("date_deadline", "<", today)]
    return [
        line(Picking.search_count([("state", "=", "assigned")]), env._("%s transfer ready"), env._("%s transfers ready")),
        line(Picking.search_count(late), env._("%s late"), env._("%s late"), warning=True),
    ]


def invoice_counts(env):
    Move = env["account.move"]
    invoices = Move.search_count([("move_type", "=", "out_invoice"), ("state", "!=", "cancel")])
    drafts = Move.search_count([("move_type", "in", ("out_invoice", "in_invoice")), ("state", "=", "draft")])
    to_confirm = line(drafts, env._("%s draft to confirm"), env._("%s drafts to confirm"), warning=True) if drafts else {"text": env._("All posted"), "warning": False}
    return [line(invoices, env._("%s invoice"), env._("%s invoices")), to_confirm]


def expense_counts(env):
    return [line(env["hr.expense"].search_count([("state", "=", "submitted")]), env._("%s expense to approve"), env._("%s expenses to approve"))]


def employee_counts(env):
    return [line(env["hr.employee"].search_count([]), env._("%s employee"), env._("%s employees"))]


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

    tecbase_hidden = fields.Boolean(help="Switched off in Settings, TecBase apps: stays archived through module updates")

    def write(self, vals):
        # A menu put back on by hand (not by the switch) stays on: _register_hook archives only tecbase_hidden menus.
        if vals.get("active") and "tecbase_hidden" not in vals:
            vals = {**vals, "tecbase_hidden": False}
        return super().write(vals)

    def _register_hook(self):
        super()._register_hook()
        # A module update writes active=True on its menuitems (Odoo's convert.py): an app switched off stays off.
        self.search([("tecbase_hidden", "=", True)]).active = False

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
