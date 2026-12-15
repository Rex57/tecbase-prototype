from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestNoGenerate(HttpCase):
    # Run 7 D17: Odoo's Generate button sells its paid lead service; the import stays in the gear menu.
    browser_size = "1440x900"

    def setUp(self):
        super().setUp()
        self.env.ref("base.user_admin").group_ids += self.env.ref("crm.group_use_lead")

    def test_pipeline(self):
        self.start_tour("/odoo/crm", "tecbase_no_generate", login="admin")

    def test_leads(self):
        self.start_tour("/odoo/action-crm.crm_lead_all_leads", "tecbase_no_generate", login="admin")

