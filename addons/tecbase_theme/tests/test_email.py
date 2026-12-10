from odoo.addons.mail.tests.common import MailCase
from odoo.tests import tagged
from odoo.tools import BinaryBytes
from odoo.tools.misc import file_open

from ..hooks import _post_init_hook
from .common import odoo_marks, visible_text

LAYOUTS = ["mail.mail_notification_layout", "mail.mail_notification_light"]


@tagged("post_install", "-at_install")
class TestEmails(MailCase):
    def setUp(self):
        super().setUp()
        self.company = self.env.ref("base.main_company")
        self.company.name = "Kedai Maju Jaya"
        self.customer = self.env["res.partner"].create({"name": "Ana Customer", "email": "ana@example.com"})

    def email(self, layout):
        admin = self.env.ref("base.user_admin")
        admin.email = "owner@kedai.example"
        with self.mock_mail_gateway():
            self.customer.with_user(admin).with_context(
                email_notification_force_header=True, email_notification_force_footer=True,
            ).message_post(
                body="Your order is ready.", partner_ids=self.customer.ids, email_layout_xmlid=layout,
                message_type="comment", subtype_xmlid="mail.mt_comment",
            )
        [mail] = [m for m in self._mails if "ana@example.com" in str(m["email_to"])]
        return mail["body"]

    def test_no_powered_by(self):
        for layout in LAYOUTS:
            body = self.email(layout)
            self.assertIn("Your order is ready.", body, layout)
            self.assertEqual(odoo_marks(body), [], layout)
            self.assertNotIn("Powered by", body, layout)

    def test_company_name_or_logo(self):
        self.assertTrue(self.company.uses_default_logo)
        for layout in LAYOUTS:
            body = self.email(layout)
            self.assertIn("Kedai Maju Jaya", visible_text(body), layout)
            self.assertNotIn("logo.png", body, layout)
        with file_open("tecbase_theme/static/src/img/logo.png", "rb") as logo:
            self.company.logo = BinaryBytes(logo.read())
        for layout in LAYOUTS:
            self.assertIn(f"/logo.png?company={self.company.id}", self.email(layout), layout)

    def test_button_colour(self):  # D6
        # After install, and in dev/test.sh's second run after the update step (-u base).
        self.assertEqual(self.company.email_secondary_color, "#205ad2")
        # A company created after install gets the TecBase blue (F7).
        self.assertEqual(self.env["res.company"].create({"name": "New shop"}).email_secondary_color, "#205ad2")
        odoo_purple, lower_case, empty, own = self.env["res.company"].create([
            {"name": "Odoo purple", "email_secondary_color": "#875A7B"},
            {"name": "Lower case", "email_secondary_color": "#875a7b"},
            {"name": "Empty", "email_secondary_color": False},
            {"name": "Own colour", "email_secondary_color": "#00aa55"},
        ])
        _post_init_hook(self.env)
        self.assertEqual(
            (odoo_purple | lower_case | empty | own).mapped("email_secondary_color"),
            ["#205ad2", "#205ad2", "#205ad2", "#00aa55"],
        )

    def test_record_subtitle_kept(self):  # only emails about a user change the subtitle
        self.customer.name = "Odoo migration"
        self.assertIn("Odoo migration", self.email(LAYOUTS[0]))

    def test_staff_invite(self):  # F4
        admin = self.env.ref("base.user_admin")
        admin.email = "owner@kedai.example"
        with self.mock_mail_gateway():
            self.env["res.users"].with_user(admin).create({
                "name": "Bob Staff", "login": "bob@example.com", "email": "bob@example.com",
                "group_ids": [(6, 0, self.env.ref("base.group_user").ids)],
            })
        [mail] = [m for m in self._mails if "bob@example.com" in str(m["email_to"])]
        self.assertIn("Accept invitation", mail["body"])
        self.assertEqual(odoo_marks(f"<p>{mail['subject']}</p>"), [])
        self.assertEqual(odoo_marks(mail["body"]), [])

    def test_staff_invite_other_language(self):  # F4, every installed language
        self.env["res.lang"]._activate_lang("zh_CN")
        self.env["ir.module.module"]._load_module_terms(["auth_signup", "mail"], ["zh_CN"], overwrite=True)
        admin = self.env.ref("base.user_admin")
        admin.email = "owner@kedai.example"
        with self.mock_mail_gateway():
            self.env["res.users"].with_user(admin).create({
                "name": "Li Staff", "login": "li@example.com", "email": "li@example.com", "lang": "zh_CN",
                "group_ids": [(6, 0, self.env.ref("base.group_user").ids)],
            })
        [mail] = [m for m in self._mails if "li@example.com" in str(m["email_to"])]
        self.assertEqual(odoo_marks(f"<p>{mail['subject']}</p>"), [])
        self.assertEqual(odoo_marks(mail["body"]), [])
