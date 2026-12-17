from odoo import api, fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    nb_expenses = fields.Integer(compute_sudo=False)  # no button to an expense that the user may not open (run 8 F27)

    def _prepare_product_base_line_for_taxes_computation(self, product_line):
        # Odoo reads this with the user's rights, and a bookkeeper has none on expenses (D15): in the cache, its line finds the value (run 8 F24).
        product_line.sudo().expense_id.payment_mode
        return super()._prepare_product_base_line_for_taxes_computation(product_line)

    # A bill taken back leaves its expenses alike for each user (run 8 D18). Odoo does it with the user's rights, so for a bookkeeper, who sees
    # no expense (D15), the link stayed, and so did the customer's order of an expense that the customer pays (sale_expense, D22). These do
    # Odoo's own steps with full rights, for the expenses that the user does not see alone: the others stay Odoo's.
    def _hidden_expenses(self):
        return self.sudo().expense_ids - self.expense_ids

    def _reverse_moves(self, default_values_list=None, cancel=False):
        hidden = self._hidden_expenses()
        hidden._sale_expense_reset_sol_quantities()
        hidden.account_move_id = False
        return super()._reverse_moves(default_values_list=default_values_list, cancel=cancel)

    def button_draft(self):
        # All or nothing: the list's "Reset to Draft" goes on after a bill that Odoo refuses, and its order was at 0 already, for an administrator too.
        with self.env.cr.savepoint():
            self._hidden_expenses()._sale_expense_reset_sol_quantities()
            return super().button_draft()

    def button_cancel(self):
        res = super().button_cancel()
        self._hidden_expenses().account_move_id = False
        return res

    def unlink(self):
        self._hidden_expenses()._sale_expense_reset_sol_quantities()
        return super().unlink()

    @api.ondelete(at_uninstall=False)
    def _reset_linked_expense_to_submitted(self):
        hidden = self._hidden_expenses()
        super()._reset_linked_expense_to_submitted()
        hidden.approval_state = "submitted"
