from odoo import fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    nb_expenses = fields.Integer(compute_sudo=False)  # no button to an expense that the user may not open (run 8 F27)

    def _prepare_product_base_line_for_taxes_computation(self, product_line):
        # Odoo reads this with the user's rights, and a bookkeeper has none on expenses (D15): in the cache, its line finds the value (run 8 F24).
        product_line.sudo().expense_id.payment_mode
        return super()._prepare_product_base_line_for_taxes_computation(product_line)
