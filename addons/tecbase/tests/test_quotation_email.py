from odoo import Command
from odoo.addons.mail.tests.common import MailCase
from odoo.addons.tecbase_theme.tests.common import odoo_marks, visible_text
from odoo.tests import tagged
from odoo.tools import BinaryBytes
from odoo.tools.misc import file_open


@tagged("post_install", "-at_install")
class TestQuotationEmail(MailCase):
    def test_business_brand_only(self):  # KEEP-4
        company = self.env.ref("base.main_company")
        company.name = "Kedai Maju Jaya"
        with file_open("tecbase_theme/static/src/img/logo.png", "rb") as logo:
            company.logo = BinaryBytes(logo.read())
        customer = self.env["res.partner"].create({"name": "Ana Customer", "email": "ana@example.com"})
        product = self.env["product.product"].create({"name": "Kopi", "list_price": 5})
        admin = self.env.ref("base.user_admin")
        admin.email = "owner@kedai.example"
        order = self.env["sale.order"].with_user(admin).create({
            "partner_id": customer.id, "order_line": [Command.create({"product_id": product.id})],
        })
        action = order.action_quotation_send()
        composer = self.env["mail.compose.message"].with_user(admin).with_context(action["context"]).create({})
        with self.mock_mail_gateway():
            composer.action_send_mail()
        [body] = [m["body"] for m in self._mails if "ana@example.com" in str(m["email_to"])]
        self.assertIn(order.name, body)
        self.assertIn("Kedai Maju Jaya", visible_text(body))
        self.assertIn(f"/logo.png?company={company.id}", body)
        self.assertEqual(odoo_marks(body), [])
        self.assertNotIn("tecbase", body.lower())
