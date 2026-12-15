from odoo import api, models


class StockQuant(models.Model):
    _inherit = "stock.quant"

    @api.model
    def action_view_inventory(self):
        # Odoo builds this action by hand, with no id: the name of its menu's action, for the button's text (run 8a D9).
        return {**super().action_view_inventory(), "xml_id": "stock.action_view_inventory_tree"}
