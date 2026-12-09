import re

from lxml import html as lxml_html

from odoo.addons.point_of_sale.tests.common import CommonPosTest
from odoo.addons.tecbase_theme.tests.common import odoo_marks, visible_text
from odoo.tests import TransactionCase, tagged
from odoo.tools import BinaryBytes
from odoo.tools.misc import file_open


@tagged("post_install", "-at_install")
class TestPosBundles(TransactionCase):
    def test_light_and_dark(self):
        # The POS in TecBase colours, font and logo, light and dark (D8, D12)
        expected = {
            "primary": "--primary: #205ad2",
            "font face": re.compile(r'@font-face\{font-family: "dm sans"; src: url\("/tecbase_theme/static/fonts/dmsans\.ttf"\)'),
            "italic font face": re.compile(r'@font-face\{font-family: "dm sans"; src: url\("/tecbase_theme/static/fonts/dmsans-italic\.ttf"\)'),
            "logo": 'url("/tecbase_theme/static/src/img/logo.png")',
        }
        for name in ("point_of_sale.assets_prod", "point_of_sale.assets_prod_dark"):
            bundle = self.env["ir.qweb"]._get_asset_bundle(name, js=False)
            css = bundle.preprocess_css().lower()
            self.assertEqual(bundle.css_errors, [], name)
            missing = [k for k, v in expected.items() if not (v.search(css) if isinstance(v, re.Pattern) else v in css)]
            self.assertEqual(missing, [], name)


@tagged("post_install", "-at_install")
class TestPosReceipt(CommonPosTest):
    def receipt(self):
        product = self.env["product.product"].create({"name": "Kopi", "list_price": 5, "available_in_pos": True})
        order, _refund = self.create_backend_pos_order({"line_data": [{"product_id": product.id}]})
        return str(order.order_receipt_generate_html())

    def test_receipt_business_brand(self):  # D2, D8
        self.company.name = "Kedai Maju Jaya"
        self.assertTrue(self.company.uses_default_logo)
        html = self.receipt()
        text = visible_text(html)
        self.assertIn("Kopi", text)
        self.assertIn("Kedai Maju Jaya", text)
        self.assertNotIn("Powered by", text)
        self.assertEqual(odoo_marks(html), [])
        self.assertFalse(lxml_html.fromstring(html).xpath("//*[@name='logo']//img"))

    def test_receipt_real_logo(self):
        with file_open("tecbase_theme/static/src/img/logo.png", "rb") as logo:
            self.company.logo = BinaryBytes(logo.read())
        self.assertTrue(lxml_html.fromstring(self.receipt()).xpath("//*[@name='logo']//img"))
