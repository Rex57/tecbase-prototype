from odoo import models


def _unreadable(env, model, res_id):
    """Whether the user may not read the record, or it does not exist."""
    if model not in env:
        return False  # Odoo's own answer
    records = env[model].sudo(False)
    return not records.has_access("read") or not records.browse(res_id).exists()._filtered_access("read")


# Odoo gives the name of the record that an activity or a message points to with full rights, also in an onchange, which makes no record and so
# checks no document: any user got the name of any record of any model (run 8 D23). One that is stored has Odoo's own access check.
class MailActivity(models.Model):
    _inherit = "mail.activity"

    def _compute_res_name(self):
        hidden = self.filtered(lambda a: not a.id and a.res_model and a.res_id and _unreadable(self.env, a.res_model, a.res_id))
        hidden.res_name = False
        super(MailActivity, self - hidden)._compute_res_name()

    def write(self, vals):
        res = super().write(vals)
        if vals.keys() & {"res_id", "res_model", "res_model_id"}:
            # Odoo checks the record of a new activity, but not the one that a user moves an own activity to.
            self.filtered(lambda a: a.res_model and a.res_id).check_access("create")
        return res


class MailMessage(models.Model):
    _inherit = "mail.message"

    def _compute_record_name(self):
        # With full rights it is a message that Odoo itself makes for an email.
        hidden = self.filtered(lambda m: not self.env.su and not m.id and m.model and m.res_id and _unreadable(self.env, m.model, m.res_id))
        hidden.record_name = False
        super(MailMessage, self - hidden)._compute_record_name()
