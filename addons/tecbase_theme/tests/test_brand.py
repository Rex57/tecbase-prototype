from markupsafe import Markup

from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged
from odoo.tools.misc import file_open


@tagged("post_install", "-at_install")
class TestBot(TransactionCase):
    def test_bot_partner(self):
        bot = self.env.ref("base.partner_root")
        self.assertEqual(bot.name, "TecBase Bot")
        with file_open("tecbase_theme/static/src/img/logo.png", "rb") as logo:
            self.assertEqual(bytes(bot.image_1920), logo.read())

    def test_welcome_message(self):
        user = new_test_user(self.env, login="new_employee", groups="base.group_user")
        channel = user._init_odoobot()
        bodies = " ".join(channel.message_ids.mapped("body"))
        self.assertIn("Hello", bodies)
        self.assertNotIn("Odoo", bodies)

    def test_bot_answer(self):
        user = new_test_user(self.env, login="new_employee", groups="base.group_user")
        channel = user._init_odoobot()
        # Odoo's answer to an emoji asks to type "@OdooBot".
        answer = self.env["mail.bot"].with_user(user)._get_answer(channel, "😊", channel.message_ids[:1])
        self.assertIn("@TecBase Bot", answer)
        self.assertNotIn("Odoo", answer)
        # Markup, or message_post escapes the answer's <br> and <b>.
        self.assertIsInstance(answer, Markup)

    def test_help_answer(self):
        user = new_test_user(self.env, login="new_employee", groups="base.group_user")
        channel = user._init_odoobot()
        user.odoobot_state = "idle"
        answer = self.env["mail.bot"].with_user(user)._get_answer(channel, "help", channel.message_ids[:1])
        self.assertEqual(answer, "If you need help with TecBase, please ask your administrator.")


@tagged("post_install", "-at_install")
class TestBrandPages(HttpCase):
    def test_tab_title_and_icon(self):
        self.authenticate("admin", "admin")
        html = self.url_open("/odoo").text
        self.assertIn("<title>TecBase</title>", html)
        self.assertIn('href="/tecbase_theme/static/src/img/favicon.ico"', html)
        self.assertNotIn("odoo-icon-ios.png", html)

    def test_brand_promotion_hidden(self):
        html = str(self.env["ir.qweb"]._render("web.brand_promotion"))
        self.assertNotIn("odoo.com", html)
        self.assertNotIn("Odoo", html)
