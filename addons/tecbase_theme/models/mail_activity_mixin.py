from lxml.builder import E

from odoo import api, models


class MailActivityMixin(models.AbstractModel):
    _inherit = "mail.activity.mixin"

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        """Odoo's activity mark at the end of each row, as in the prototype (run 8a SP4): some lists hide it, others lack it."""
        arch, view = super()._get_view(view_id, view_type, **options)
        if view_type == "list" and self._name not in ("product.template", "product.product"):  # a catalogue: the prototype has no mark there
            mark = next(iter(arch.xpath("./field[@name='activity_ids']")), None)
            if mark is None:
                mark = E.field(name="activity_ids", widget="list_activity")
            mark.set("optional", "show")
            arch.append(mark)
        return arch, view
