from odoo import models


class MailBot(models.AbstractModel):
    _inherit = "mail.bot"

    def _apply_logic(self, channel, message, command=None):
        """The bot answers nothing (D10)."""
