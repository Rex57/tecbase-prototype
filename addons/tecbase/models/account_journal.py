from odoo import models


class AccountJournal(models.Model):
    _inherit = "account.journal"

    def _fill_sale_purchase_dashboard_data(self, dashboard_data):
        super()._fill_sale_purchase_dashboard_data(dashboard_data)
        for journal in self.filtered(lambda journal: journal.type in ("sale", "purchase")):  # no AI reads the file (run 8 F7)
            dashboard_data[journal.id]["drag_drop_settings"]["text"] = self.env._("Drop a file to make a draft")
