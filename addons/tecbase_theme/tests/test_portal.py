from lxml import html as lxml_html

from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools import BinaryBytes
from odoo.tools.misc import file_open

from .common import odoo_marks, visible_text

LOGO_IMAGE = "//img[contains(@src, 'company_logo') or contains(@src, 'logo.png?company')]"


@tagged("post_install", "-at_install")
class TestPortal(HttpCase):
    def setUp(self):
        super().setUp()
        self.company = self.env.ref("base.main_company")
        self.company.name = "Kedai Maju Jaya"
        new_test_user(self.env, login="ana_portal", groups="base.group_portal")
        self.authenticate("ana_portal", "ana_portal")

    def page(self):
        response = self.url_open("/my")
        self.assertEqual(response.status_code, 200)
        return response.text

    def test_no_odoo_brand(self):
        html = self.page()
        self.assertEqual(odoo_marks(html), [])
        security = self.url_open("/my/security?debug=1")  # debug shows the API key section
        self.assertEqual(security.status_code, 200)
        self.assertIn("Two-factor authentication", security.text)
        self.assertEqual(odoo_marks(security.text), [])
        self.assertNotIn("Powered by", visible_text(html))

    def test_tecbase_colours(self):  # D7: TecBase blue, never the company's email colours
        self.company.email_secondary_color = "#00aa55"
        self.company.email_primary_color = "#123456"
        html = self.page()
        self.assertIn("--portal-primary-color: #205ad2;", html)
        self.assertIn("--portal-text-color: #FFFFFF;", html)
        self.assertNotIn("#00aa55", html)
        self.assertNotIn("#123456", html)

    def test_company_mark(self):  # D2, D7
        self.assertTrue(self.company.uses_default_logo)
        html = self.page()
        doc = lxml_html.fromstring(html)
        self.assertEqual([s.text_content() for s in doc.xpath("//header//*[hasclass('o_tecbase_initials')]")], ["KM"])
        self.assertIn("Kedai Maju Jaya", visible_text(html))
        self.assertFalse(doc.xpath(LOGO_IMAGE))

        with file_open("tecbase_theme/static/src/img/logo.png", "rb") as logo:
            self.company.logo = BinaryBytes(logo.read())
        doc = lxml_html.fromstring(self.page())
        self.assertTrue(doc.xpath("//header" + LOGO_IMAGE))
        self.assertFalse(doc.xpath("//*[hasclass('o_tecbase_initials')]"))
