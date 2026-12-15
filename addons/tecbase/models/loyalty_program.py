from odoo import api, fields, models


class LoyaltyProgram(models.Model):
    _inherit = "loyalty.program"

    tecbase_balance = fields.Monetary(string="Balance", compute="_compute_tecbase_balance")  # run 8a D13

    @api.depends("coupon_ids.points")
    def _compute_tecbase_balance(self):
        for program in self:
            # A point of a gift card or an eWallet is one unit of money; the points of the other programs are not.
            program.tecbase_balance = sum(program.coupon_ids.mapped("points")) if program.program_type in ("gift_card", "ewallet") else 0
