from odoo import models


class PosOrder(models.Model):
    _inherit = "pos.order"

    def order_receipt_generate_data(self, basic_receipt=False):
        data = super().order_receipt_generate_data(basic_receipt)
        # Odoo's placeholder "Your logo" never prints (D2): the receipt shows the company name instead.
        if self.config_id.logo and self.config_id.logo.content == self.env["res.company"]._get_logo().content:
            data["image"]["logo"] = False
        return data
