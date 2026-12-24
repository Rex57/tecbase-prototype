import re

from lxml import html as lxml_html

from odoo import SUPERUSER_ID
from odoo.addons.point_of_sale.tests.common import CommonPosTest
from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon
from odoo.addons.tecbase import _post_init_hook
from odoo.addons.tecbase_theme.tests.common import odoo_marks, visible_text
from odoo.tests import TransactionCase, tagged
from odoo.tools import BinaryBytes
from odoo.tools.misc import file_open


@tagged("post_install", "-at_install")
class TestPosBundles(TransactionCase):
    def test_light_and_dark(self):
        # The POS and its customer display in TecBase colours, font and logo, light and dark (D8, D12; run 7)
        expected = {
            "primary": "--primary: #205ad2",
            "font face": re.compile(r'@font-face\{font-family: "dm sans"; src: url\("/tecbase_theme/static/fonts/dmsans\.ttf"\)'),
            "italic font face": re.compile(r'@font-face\{font-family: "dm sans"; src: url\("/tecbase_theme/static/fonts/dmsans-italic\.ttf"\)'),
            "logo": 'url("/tecbase_theme/static/src/img/logo.png")',
        }
        # The dark page, card, text and border colours (the prototype's theme.css)
        dark = ["#101822", "#172130", "#e7edf6", "#2e3d51"]
        for name, dark_colours in (
            ("point_of_sale.assets_prod", []),
            ("point_of_sale.assets_prod_dark", dark),
            ("point_of_sale.customer_display_assets", []),
            ("point_of_sale.customer_display_assets_dark", dark),
        ):
            bundle = self.env["ir.qweb"]._get_asset_bundle(name, js=False)
            css = bundle.preprocess_css().lower()
            self.assertEqual(bundle.css_errors, [], name)
            missing = [k for k, v in expected.items() if not (v.search(css) if isinstance(v, re.Pattern) else v in css)]
            self.assertEqual(missing, [], name)
            self.assertEqual([c for c in dark if c in css], dark_colours, name)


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


@tagged("post_install", "-at_install")
class TestPosConfigLogo(CommonPosTest):  # F2: no placeholder logo anywhere in the POS
    def test_config_logo(self):
        self.assertTrue(self.company.uses_default_logo)
        self.assertFalse(self.pos_config_usd.logo)
        # A config made before install still holds the placeholder: the install hook clears it.
        self.pos_config_usd.logo = self.company.logo
        self.assertTrue(self.pos_config_usd.logo)
        _post_init_hook(self.env(user=SUPERUSER_ID))  # an install hook runs as the superuser
        self.assertFalse(self.pos_config_usd.logo)
        with file_open("tecbase_theme/static/src/img/logo.png", "rb") as logo:
            self.company.logo = BinaryBytes(logo.read())
        self.assertEqual(self.pos_config_usd.logo.content, self.company.logo.content)


@tagged("post_install", "-at_install")
class TestPosPages(TestPointOfSaleHttpCommon):  # F2, F3
    def test_cashier_and_customer_pages(self):
        config = self.main_pos_config
        config.company_id.name = "Kedai Maju Jaya"
        self.assertTrue(config.company_id.uses_default_logo)
        self.authenticate("pos_user", "pos_user")  # admin is not in the test company
        cashier = lxml_html.fromstring(self.url_open(f"/pos/ui/{config.id}").text)
        self.assertEqual(cashier.findtext(".//title"), "TecBase POS")
        html = self.url_open(f"/pos_customer_display/{config.id}/screen1?access_token={config.access_token}").text
        title = lxml_html.fromstring(html).findtext(".//title")
        self.assertEqual(title, "Kedai Maju Jaya")
        self.assertEqual(odoo_marks(f"<p>{title}</p>"), [])
        # The display draws the name in place of a logo from these session values.
        self.assertIn('"company_name": "Kedai Maju Jaya"', html)
        self.assertIn('"has_logo": false', html)

    def test_tab_icons(self):
        config = self.main_pos_config
        config.self_ordering_mode = "consultation"
        self.authenticate("pos_user", "pos_user")
        for name, url in (
            ("till", f"/pos/ui/{config.id}/product/some-order"),
            ("customer display", f"/pos_customer_display/{config.id}/screen1?access_token={config.access_token}"),
            ("self-order", f"/pos-self/{config.id}?access_token={config.access_token}"),
        ):
            with self.subTest(name):
                icons = lxml_html.fromstring(self.url_open(url).text).xpath("//link[contains(@rel, 'icon')]/@href")
                self.assertEqual(icons, ["/tecbase_theme/static/src/img/favicon.ico"])


@tagged("post_install", "-at_install")
class TestAppTexts(TransactionCase):
    """The Point of Sale and the Inventory do not name Odoo, nor sell the barcode app (REQ-3, run 7)."""

    MODULES = ["point_of_sale", "pos_restaurant", "stock"]

    def named(self, model):
        data = self.env["ir.model.data"].search([("module", "in", self.MODULES), ("model", "=", model)])
        return {record.complete_name: self.env[model].browse(record.res_id).exists() for record in data}

    def test_views(self):
        found = {}
        for name, view in self.named("ir.ui.view").items():
            if view and view.type != "qweb" and view.mode == "primary":
                arch = view.with_context(lang=None)._get_combined_arch()
                texts = [*arch.itertext(), *arch.xpath("//@string|//@help|//@title|//@placeholder|//@confirm")]
                marks = [" ".join(text.split()) for text in texts if re.search(r"\bOdoo\b|barcode app", text)]
                if marks:
                    found[name] = marks
        self.assertEqual(found, {})

    def test_empty_lists(self):
        found = {name: str(action.help) for name, action in self.named("ir.actions.act_window").items()
                 if re.search(r"\bOdoo\b|barcode app", str(action.help or ""))}
        self.assertEqual(found, {})

    def test_empty_transfers(self):
        for code in ("incoming", "outgoing", "internal"):
            action = getattr(self.env["stock.picking"], f"get_action_picking_tree_{code}")()
            text = visible_text(f"<div>{action['help']}</div>")
            self.assertTrue(text, code)
            self.assertNotRegex(text, r"(?i)barcode app|speed up operations|\bodoo\b", code)

    def test_settings_help(self):
        arch = self.env["res.config.settings"].get_view(self.env.ref("point_of_sale.res_config_settings_view_form").id)["arch"]
        text = lxml_html.fromstring(arch).xpath("//setting[@id='pos_use_ticket_qr_code']/@help")
        self.assertEqual(len(text), 1)
        self.assertIn("customer portal", text[0])

    def test_bound_actions(self):  # the Actions and Print menus
        found = {}
        for model in ("ir.actions.server", "ir.actions.act_window", "ir.actions.report"):
            for name, action in self.named(model).items():
                if action.binding_model_id and re.search(r"\bOdoo\b|Install Barcode", action.name):
                    found[name] = action.name
        self.assertEqual(found, {})
