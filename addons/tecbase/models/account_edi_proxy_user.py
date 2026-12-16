from odoo import fields, models


class AccountEdiProxyClientUser(models.Model):
    _inherit = "account_edi_proxy_client.user"
    _rec_name = "edi_identification"

    private_key_id = fields.Many2one(exportable=False)
    refresh_token = fields.Char(exportable=False)
