from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestPopupCrm(HttpCase):
    # The pop-up module's CRM checks live here: CRM is installed with tecbase, not with tecbase_form_dialog.
    def test_pipeline_kanban(self):
        admin = self.env.ref("base.user_admin")
        self.env["crm.lead"].create({"name": "Popup Lead", "type": "opportunity", "user_id": admin.id})
        self.start_tour("/odoo/crm", "tecbase_form_dialog_kanban", login="admin")
        Lead = self.env["crm.lead"].with_context(active_test=False)
        self.assertEqual(Lead.search_count([("name", "=", "Popup Lead Changed")]), 1)
        self.assertEqual(Lead.search_count([("name", "=", "Popup New Lead")]), 1)
        self.assertEqual(Lead.search_count([("name", "=", "Popup Quick")]), 1)
        self.assertEqual(Lead.search_count([("name", "=", "Popup Dropped")]), 0)
