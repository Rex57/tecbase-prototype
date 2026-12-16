from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestContacts(HttpCase):
    """The Contacts page (run 8 T-9); its buttons have unit tests (static/tests/contacts_page.test.js)."""

    browser_size = "1440x900"

    def columns(self, xmlid):
        user = self.env.ref("base.user_admin")
        view_id = next(view for view, kind in self.env.ref(xmlid).with_user(user).views if kind == "list")
        arch = self.env["res.partner"].with_user(user)._get_view(view_id, "list")[0]
        return [field.get("name") for field in arch.iterchildren("field") if field.get("optional") != "hide" and field.get("column_invisible") not in ("1", "True")]

    def test_columns(self):
        # D10: the prototype's columns; each other one waits in the column choice. The other lists of contacts keep Odoo's.
        self.assertEqual(self.columns("contacts.action_contacts"), ["complete_name", "email", "phone", "category_id", "user_id"])
        self.assertEqual(self.columns("account.res_partner_action_customer")[-1], "activity_ids")

    def test_page(self):
        if self.env["ir.module.module"]._get("tecbase_form_dialog").state != "installed":
            self.skipTest("tecbase_form_dialog is not installed")
        self.env["res.partner"].create([{"name": f"Tour Contact {letter}"} for letter in "AB"])
        self.start_tour("/odoo/action-contacts.action_contacts?view_type=list", "tecbase_contacts", login="admin")
        self.assertTrue(self.env["res.partner"].search([("name", "=", "Tour Contact C")]))

    def test_search_menu(self):
        self.env["ir.filters"].create({"name": "Tour Segment", "model_id": "res.partner", "user_ids": self.env.ref("base.user_admin").ids, "action_id": self.env.ref("contacts.action_contacts").id})
        for size in ("1440x900", "390x844"):
            with self.subTest(size):
                self.browser_size = size
                self.start_tour("/odoo/contacts", "tecbase_contacts_search_menu", login="admin")
