from lxml import html as lxml_html

from odoo import Command
from odoo.addons.tecbase_theme.tests.common import odoo_marks, visible_text
from odoo.tests import HttpCase, tagged
from odoo.tools import BinaryBytes
from odoo.tools.misc import file_open

# Odoo's document layouts (Settings > Document Layout)
LAYOUTS = [
    "web.external_layout_standard", "web.external_layout_wave", "web.external_layout_bubble",
    "web.external_layout_folder", "web.external_layout_center", "web.external_layout_dual",
    "web.external_layout_lines", "web.external_layout_compact",
]
LOGO_IMAGE = "//img[contains(@class, 'o_company_logo')]"


@tagged("post_install", "-at_install")
class TestQuotationDocuments(HttpCase):  # KEEP-4
    def setUp(self):
        super().setUp()
        self.company = self.env.ref("base.main_company")
        self.company.name = "Kedai Maju Jaya"
        customer = self.env["res.partner"].create({"name": "Ana Customer", "email": "ana@example.com"})
        product = self.env["product.product"].create({"name": "Kopi", "list_price": 5})
        self.order = self.env["sale.order"].with_user(self.env.ref("base.user_admin")).create({
            "partner_id": customer.id, "order_line": [Command.create({"product_id": product.id})],
        })

    def pdf_html(self, layout):
        self.company.external_report_layout_id = self.env.ref(layout)
        html = self.env["ir.actions.report"]._render_qweb_html("sale.action_report_saleorder", self.order.ids)[0]
        return html.decode()

    def assertBusinessOnly(self, html, layout):
        self.assertIn(self.order.name, html, layout)
        self.assertIn("Kedai Maju Jaya", visible_text(html), layout)
        self.assertEqual(odoo_marks(html), [], layout)
        self.assertNotIn("tecbase", html.lower(), layout)

    def test_pdf_placeholder_logo(self):  # D2: the name, no "Your logo" picture
        self.assertTrue(self.company.uses_default_logo)
        for layout in LAYOUTS:
            html = self.pdf_html(layout)
            self.assertBusinessOnly(html, layout)
            self.assertFalse(lxml_html.fromstring(html).xpath(LOGO_IMAGE), layout)

    def test_pdf_real_logo(self):
        with file_open("tecbase_theme/static/src/img/logo.png", "rb") as logo:
            self.company.logo = BinaryBytes(logo.read())
        for layout in LAYOUTS:
            html = self.pdf_html(layout)
            self.assertBusinessOnly(html, layout)
            self.assertTrue(lxml_html.fromstring(html).xpath(LOGO_IMAGE), layout)

    def test_portal_quotation_page(self):  # D7: no "Powered by Odoo" beside a document
        self.order._portal_ensure_token()
        response = self.url_open(self.order.get_portal_url())
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.order.name, response.text)
        self.assertEqual(odoo_marks(response.text), [])
        self.assertNotIn("Powered by", visible_text(response.text))
