from odoo import api, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        """The Contacts app has no activity mark, as the prototype (run 8 D10): the mark that every list gets waits in the column choice there."""
        arch, view = super()._get_view(view_id, view_type, **options)
        if view == self.env.ref("tecbase.view_partner_tree_contacts", raise_if_not_found=False):
            arch.find("field[@name='activity_ids']").set("optional", "hide")
        return arch, view
