from odoo import models


class IrUiMenu(models.Model):
    _inherit = "ir.ui.menu"

    def write(self, vals):
        res = super().write(vals)
        # The switch of the Point of Sale app in Settings takes the Kitchen Display along (D5).
        if "active" in vals and self.env.ref("point_of_sale.menu_point_root", raise_if_not_found=False) in self:
            self._tecbase_update_kitchen_menu()
        return res

    def _register_hook(self):
        super()._register_hook()
        # A module update writes active=True on its menuitems (Odoo's convert.py).
        self._tecbase_update_kitchen_menu()

    def _tecbase_update_kitchen_menu(self):
        """Show the Kitchen Display while an active till is a bar or restaurant and the Point of Sale app is on (D5)."""
        env = self.sudo().env
        kitchen = env.ref("tecbase_kitchen.menu_root", raise_if_not_found=False)
        if not kitchen:
            return
        tills = env["pos.config"].with_context(active_test=True).search_count([("module_pos_restaurant", "=", True)], limit=1)
        shown = bool(tills) and env.ref("point_of_sale.menu_point_root").active
        if kitchen.active != shown:
            kitchen.active = shown
