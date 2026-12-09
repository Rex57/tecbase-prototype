from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    # A company created after install gets TecBase-blue email buttons (D6); the install hook covers the ones before.
    email_secondary_color = fields.Char(default="#205ad2")
