from odoo import models


class ResGroups(models.Model):
    _inherit = "res.groups"

    def _get_light_group_xmlids(self):
        """Odoo gives the holders of each other group base.group_user_regular, and with it Contacts and more apps: the Kitchen right opens one app only (D4)."""
        return (*super()._get_light_group_xmlids(), "tecbase_kitchen.group_kitchen")
