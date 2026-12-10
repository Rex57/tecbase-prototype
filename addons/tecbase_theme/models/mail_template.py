from odoo import models


class MailTemplate(models.Model):
    _inherit = "mail.template"

    def _render_lang(self, res_ids, engine="inline_template"):
        """The staff invite is in English in every language: Odoo's translations of it say "Odoo" (F4)."""
        if self == self.env.ref("auth_signup.set_password_email", raise_if_not_found=False):
            return dict.fromkeys(res_ids, "en_US")
        return super()._render_lang(res_ids, engine=engine)
