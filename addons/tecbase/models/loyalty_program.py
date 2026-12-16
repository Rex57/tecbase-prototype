from odoo import api, fields, models


class LoyaltyProgram(models.Model):
    _inherit = "loyalty.program"

    tecbase_balance = fields.Monetary(string="Balance", compute="_compute_tecbase_balance")  # run 8a D13

    @api.depends("coupon_ids.points")
    def _compute_tecbase_balance(self):
        # A point of a gift card or an eWallet is one unit of money; the points of the other programs are not.
        # One query for all the cards, so the points that still count are Odoo's rule (loyalty.history _get_points_data).
        today = fields.Date.today()
        balances = {program: issued - used for program, issued, used in self.env["loyalty.history"]._read_group([
            ("card_id.program_id", "in", self.ids), ("card_id.active", "=", True), ("program_type", "in", ("gift_card", "ewallet")),
            "|", ("expiration_date", "=", False), ("expiration_date", ">=", today),
            "|", "|", ("linked_loyalty_history_id", "=", False), ("linked_loyalty_history_id.expiration_date", "=", False),
            ("linked_loyalty_history_id.expiration_date", ">=", today),
        ], ["card_id.program_id"], ["issued:sum", "used:sum"])}
        for program in self:
            program.tecbase_balance = balances.get(program, 0)
