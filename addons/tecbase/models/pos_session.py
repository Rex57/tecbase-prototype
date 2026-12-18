import json
from urllib.parse import quote

from odoo import api, fields, models
from odoo.fields import Domain
from odoo.tools import format_date

CHOICES = 20  # shortcut: the newest 20 closed sessions of the search in the choice; Odoo's Sessions list has them all


class PosSession(models.Model):
    _inherit = "pos.session"

    # The money columns of the Sessions list (run 8a D13); monetary, so a total of two currencies is converted.
    tecbase_sales = fields.Monetary(string="Sales", compute="_compute_tecbase_sales")
    # Stored at the closing: Odoo keeps the difference only as one of the lines of the cash statement.
    tecbase_cash_difference = fields.Monetary(string="Cash Difference", readonly=True, copy=False)

    @api.depends("total_payments_amount")
    def _compute_tecbase_sales(self):
        for session in self:
            session.tecbase_sales = session.total_payments_amount

    @api.model
    def tecbase_panels(self, domain, page, session_id=False):
        """The Session Report (run 8b D7, P/app-views-sales.js:178): the Payments of the search's last closed session, or of the chosen one,
        from Odoo's sales details (its Session Report): Expected, Counted and Difference per payment method, and the Total; the cash row from the close."""
        _ = self.env._
        closed = Domain(domain) & Domain("state", "=", "closed")
        sessions = self.search(closed, order="stop_at desc, id desc", limit=CHOICES)
        session = session_id and self.search(closed & Domain("id", "=", session_id)) or sessions[:1]
        if not session:
            return []
        # sudo: pos_hr's wizard reads the session's employees (hr.employee), which a cashier may not read; the session is the user's own search (run 9 T-4)
        report = self.env["pos.daily.sales.reports.wizard"].sudo().new({"pos_session_id": session.id})._get_report_data()
        details = self.env["report.point_of_sale.report_saledetails"]._get_report_values([], data=report)  # what the PDF shows
        methods = self.env["pos.payment.method"].browse(payment["id"] for payment in details["payments"] if payment.get("id"))
        # Odoo's line of a cash method with no payment has no id, only "Cash <session>": the till's cash method's name (review F7)
        cash = session.config_id.payment_method_ids.filtered(lambda method: method.type == "cash")[:1].name
        difference = session.tecbase_cash_difference

        def figures(payment):
            # The cash line: the close's figures, as the till's closing window and the Sessions list; Odoo's sales details count a float put in
            # at the opening as a difference too (review F1, D12). Odoo's cash line of a session with no cash payment has no id.
            if payment.get("cash") or not payment.get("id"):
                return payment["money_counted"] - difference, payment["money_counted"], difference
            return (payment.get(key, payment["total"] if key != "money_difference" else 0) for key in ("final_count", "money_counted", "money_difference"))

        rows = [[methods.browse(payment["id"]).name if payment.get("id") else cash or payment["name"], *figures(payment)]
                for payment in details["payments"]]  # a method Odoo does not count: its total, as counted
        rows.append([_("Total"), *(sum(row[n] for row in rows) for n in (1, 2, 3))])

        def day(found):
            return format_date(self.env, fields.Datetime.context_timestamp(self, found.stop_at), date_format="d MMM")

        money = session.currency_id.format
        return [{
            "key": "payments", "kind": "table", "title": _("Payments"), "wide": True, "total": True,
            "columns": [{"label": f"{session.config_id.name}, {day(session)}", "numeric": False}, *({"label": label, "numeric": True} for label in (_("Expected"), _("Counted"), _("Difference")))],
            "rows": [[name, *map(money, values)] for name, *values in rows],
            "chosen": session.id, "choices": [{"id": found.id, "label": f"{found.name}, {day(found)}"} for found in sessions | session],
            "pdf": f"/report/pdf/point_of_sale.report_saledetails?options={quote(json.dumps(report))}",
        }]

    def _handle_cash_statement_entries(self, payment_method_closing={}):
        # Odoo calls it at the opening too, when the session has no statement: the float in the drawer is no difference.
        statement = self.bank_statement_id
        expected = statement.balance_end
        result = super()._handle_cash_statement_entries(payment_method_closing)
        if statement:
            self.tecbase_cash_difference = statement.balance_end - expected
        return result
