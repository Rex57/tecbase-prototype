from odoo import api, fields, models


class MyinvoisDocument(models.Model):
    _inherit = "myinvois.document"

    tecbase_total = fields.Monetary(string="Total", compute="_compute_tecbase_total")  # run 8a D13

    @api.depends("pos_order_ids.amount_total")
    def _compute_tecbase_total(self):
        totals = dict(self.env["pos.order"]._read_group(
            [("consolidated_invoice_ids", "in", self.ids)], ["consolidated_invoice_ids"], ["amount_total:sum"]))
        for document in self:
            document.tecbase_total = totals.get(document, 0)
