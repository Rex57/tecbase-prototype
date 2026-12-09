from odoo.tests import HttpCase, tagged
from odoo.tools import convert_file


@tagged("post_install", "-at_install")
class TestSignup(HttpCase):
    def scope(self):
        return self.env["ir.config_parameter"].get_str("auth_signup.invitation_scope")

    def test_on_invitation_after_install(self):  # D5
        self.assertEqual(self.scope(), "b2b")
        response = self.url_open("/web/signup")
        self.assertEqual(response.status_code, 404)
        self.assertNotIn("oe_signup_form", response.text)
        self.assertNotIn("/web/signup", self.url_open("/web/login").text)

    def test_free_signup_kept(self):
        admin = self.env.ref("base.user_admin")
        self.env["res.config.settings"].with_user(admin).create({"auth_signup_uninvited": "b2c"}).execute()
        self.assertEqual(self.scope(), "b2c")
        self.assertIn('href="/web/signup?', self.url_open("/web/login").text)
        # The update step (-u base) loads tecbase's data file again.
        convert_file(self.env, "tecbase", "data/tecbase_data.xml", None, mode="update")
        self.assertEqual(self.scope(), "b2c")
