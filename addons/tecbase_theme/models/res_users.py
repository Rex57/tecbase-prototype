from odoo import models

from .mail_bot import tecbase_debrand


class ResUsers(models.Model):
    _inherit = "res.users"

    def _tecbase_role(self):
        """The role under the user's name in the top bar (decision D6)."""
        self.ensure_one()
        if self == self.env.ref("base.user_admin", raise_if_not_found=False):
            return self.env._("Owner")
        return self.env._("Admin") if self.has_group("base.group_system") else self.env._("User")

    def _init_odoobot(self):
        channel = super()._init_odoobot()
        # The welcome is posted before the web client loads, so the user only sees this text.
        bot = self.env.ref("base.partner_root")
        for message in channel.sudo().message_ids.filtered(lambda m: m.author_id == bot):
            message.body = tecbase_debrand(message.body)
        return channel
