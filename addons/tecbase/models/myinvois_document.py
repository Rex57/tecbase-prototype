from odoo import api, fields, models


class MyinvoisDocument(models.Model):
    _inherit = "myinvois.document"

    tecbase_total = fields.Monetary(string="Total", compute="_compute_tecbase_total")  # run 8a D13

    @api.depends("pos_order_ids.amount_total")
    def _compute_tecbase_total(self):
        for document in self:
            document.tecbase_total = sum(document.pos_order_ids.mapped("amount_total"))
