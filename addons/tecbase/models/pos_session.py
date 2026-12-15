from odoo import api, fields, models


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

    def _handle_cash_statement_entries(self, payment_method_closing={}):
        # Odoo calls it at the opening too, when the session has no statement: the float in the drawer is no difference.
        statement = self.bank_statement_id
        expected = statement.balance_end
        result = super()._handle_cash_statement_entries(payment_method_closing)
        if statement:
            self.tecbase_cash_difference = statement.balance_end - expected
        return result
