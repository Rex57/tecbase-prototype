from odoo import fields, models


class ResUsers(models.Model):
    _inherit = "res.users"

    odoobot_state = fields.Selection(string="Bot Status")
    odoobot_failed = fields.Boolean(string="Bot Failed")
    notification_type = fields.Selection(
        selection_add=[("inbox", "In TecBase")],
        help="How notifications for document messages and system updates are delivered:\n"
             "- By email: Notifications are sent to your email address.\n"
             "- In TecBase: Notifications appear in your TecBase inbox.")

    def _tecbase_role(self):
        """The role under the user's name in the top bar (decision D6)."""
        self.ensure_one()
        if self == self.env.ref("base.user_admin", raise_if_not_found=False):
            return self.env._("Owner")
        return self.env._("Admin") if self.has_group("base.group_system") else self.env._("User")

    def _init_odoobot(self):
        """No welcome chat with the bot (D10)."""
