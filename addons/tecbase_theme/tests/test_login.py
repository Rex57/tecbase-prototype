import os
from unittest.mock import patch

from lxml import html as lxml_html

from odoo.tests import HttpCase, tagged
from odoo.tools import BinaryBytes
from odoo.tools.misc import file_open

from .common import odoo_marks, visible_text


@tagged("post_install", "-at_install")
class TestLoginPage(HttpCase):
    def setUp(self):
        super().setUp()
        self.company = self.env.ref("base.main_company")
        self.company.name = "Kedai Maju Jaya"
        self.env["ir.config_parameter"].set_str("auth_signup.invitation_scope", "b2b")  # On invitation (D5)

    def page(self, url="/web/login"):
        response = self.url_open(url)
        self.assertEqual(response.status_code, 200)
        return response.text

    def test_brand_panel_and_form(self):
        html = self.page()
        text = visible_text(html)
        for words in ("Welcome back", "Log in to Kedai Maju Jaya", "Sales, stock and accounts. One place.",
                      "Sales", "Supply chain", "Finance", "Built by TecBase · tecbase.io ↗"):
            self.assertIn(words, text)
        doc = lxml_html.fromstring(html)
        self.assertTrue(doc.xpath("//a[normalize-space()='Forgot password?'][starts-with(@href, '/web/reset_password')]"))
        self.assertTrue(doc.xpath("//*[contains(., 'Built by TecBase')]/a[@href='https://tecbase.io'][contains(., 'tecbase.io')]"))

    def test_version_in_footer(self):
        # As built: the dev containers and an image built with no version (D13).
        self.assertIn("TecBase dev", visible_text(self.page()))
        with patch.dict(os.environ, {"TECBASE_VERSION": "1.2.3"}):
            self.assertIn("TecBase v1.2.3", visible_text(self.page()))
        with patch.dict(os.environ):
            os.environ.pop("TECBASE_VERSION", None)
            text = visible_text(self.page())
            self.assertIn("TecBase dev", text)
            self.assertNotIn("TecBase v", text)

    def test_no_prototype_only_parts(self):
        text = visible_text(self.page())
        for words in ("Create an account", "Don't have an account?", "Keep me signed in", "Preview", "Privacy"):
            self.assertNotIn(words, text)

    def test_company_mark(self):
        self.assertTrue(self.company.uses_default_logo)
        doc = lxml_html.fromstring(self.page())
        self.assertEqual([s.text_content() for s in doc.xpath("//*[hasclass('o_tecbase_initials')]")], ["KM"])
        self.assertIn("Kedai Maju Jaya", visible_text(self.page()))
        self.assertFalse(doc.xpath("//img[contains(@src, 'company_logo')]"))

        with file_open("tecbase_theme/static/src/img/logo.png", "rb") as logo:
            self.company.logo = BinaryBytes(logo.read())
        self.assertFalse(self.company.uses_default_logo)
        doc = lxml_html.fromstring(self.page())
        self.assertTrue(doc.xpath("//img[contains(@src, 'company_logo')]"))
        self.assertFalse(doc.xpath("//*[hasclass('o_tecbase_initials')]"))

    def test_no_odoo_brand(self):
        self.assertEqual(odoo_marks(self.page()), [])
        self.assertEqual(odoo_marks(self.page("/web/reset_password")), [])

    def test_shared_check_fails_on_odoo(self):
        for bad in (
            '<p>Powered by <a href="https://www.odoo.com?utm_source=db">Odoo</a></p>',
            "<p>Made with odoo</p>",
            '<p><a href="https://odoo.com/help">Help</a></p>',
            '<p><img src="/x.png" alt="ODOO"/></p>',
        ):
            self.assertTrue(odoo_marks(bad), bad)
        self.assertEqual(odoo_marks('<p class="o_odoo_x">Kedai Maju Jaya <script>odoo.define()</script></p>'), [])
