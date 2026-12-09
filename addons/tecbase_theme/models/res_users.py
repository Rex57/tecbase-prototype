from odoo import models


class ResUsers(models.Model):
    _inherit = "res.users"

    def _tecbase_role(self):
        """The role under the user's name in the top bar (decision D6)."""
        self.ensure_one()
        if self == self.env.ref("base.user_admin", raise_if_not_found=False):
            return self.env._("Owner")
        return self.env._("Admin") if self.has_group("base.group_system") else self.env._("User")

    def _init_odoobot(self):
        """No welcome chat with the bot (D10)."""
