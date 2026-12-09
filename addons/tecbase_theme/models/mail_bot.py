from markupsafe import Markup

from odoo import models


def tecbase_debrand(text):
    """The bot's words with TecBase in place of Odoo (D7): plain or Markup text."""
    new = str(text).replace("OdooBot", "TecBase Bot").replace("Odoo", "TecBase")
    return Markup(new) if isinstance(text, Markup) else new


class MailBot(models.AbstractModel):
    _inherit = "mail.bot"

    def _get_answer(self, channel, body, message, command=False):
        answer = super()._get_answer(channel, body, message, command)
        if answer and "odoo.com/documentation" in answer:  # Odoo's help answer (D9)
            return self.env._("If you need help with TecBase, please ask your administrator.")
        if isinstance(answer, list):
            return [tecbase_debrand(part) for part in answer]
        return tecbase_debrand(answer) if answer else answer
