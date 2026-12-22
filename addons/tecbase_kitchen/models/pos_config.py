from odoo import api, models


class PosConfig(models.Model):
    _inherit = "pos.config"

    @api.model_create_multi
    def create(self, vals_list):
        tills = super().create(vals_list)
        self.env["ir.ui.menu"]._tecbase_update_kitchen_menu()
        return tills

    def write(self, vals):
        res = super().write(vals)
        if "module_pos_restaurant" in vals or "active" in vals:
            self.env["ir.ui.menu"]._tecbase_update_kitchen_menu()
        return res

    def unlink(self):
        res = super().unlink()
        self.env["ir.ui.menu"]._tecbase_update_kitchen_menu()
        return res
