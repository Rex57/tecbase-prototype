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

    @api.model
    def _load_pos_data_read(self, records, config):
        read_records = super()._load_pos_data_read(records, config)
        if read_records:
            # The till shows Order for these categories, with or without a printer (static/src/pos/pos_config.js).
            stations = self.env["tecbase.kitchen.station"]._of_till(config)
            read_records[0]["_tecbase_kitchen_categories"] = self.env["pos.category"].search([]).filtered(stations._for_categories).ids
        return read_records

    def unlink(self):
        # A station with no till chosen takes the dishes of every till: one that loses its last till stops instead.
        stations = self.env["tecbase.kitchen.station"].sudo().search([]).filtered(lambda station: (tills := station._chosen_tills()) and tills <= self)
        res = super().unlink()
        stations.active = False
        self.env["ir.ui.menu"]._tecbase_update_kitchen_menu()
        return res
