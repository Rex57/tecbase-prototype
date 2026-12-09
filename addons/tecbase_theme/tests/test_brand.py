from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged
from odoo.tools.misc import file_open


@tagged("post_install", "-at_install")
class TestBot(TransactionCase):
    def test_bot_partner(self):
        bot = self.env.ref("base.partner_root")
        self.assertEqual(bot.name, "TecBase Bot")
        with file_open("tecbase_theme/static/src/img/logo.png", "rb") as logo:
            self.assertEqual(bytes(bot.image_1920), logo.read())

    def test_no_chat_no_answer(self):
        user = new_test_user(self.env, login="new_employee", groups="base.group_user")
        bot = self.env.ref("base.partner_root")
        user._init_odoobot()
        chat = self.env["discuss.channel"].search([("channel_type", "=", "chat"), ("channel_member_ids.partner_id", "=", bot.id)])
        self.assertFalse(chat)
        # A message to the bot, as in a chat Odoo made before D10, gets no answer.
        channel = self.env["discuss.channel"].with_user(user)._get_or_create_chat([bot.id, user.partner_id.id])
        channel.with_user(user).message_post(body="help", message_type="comment")
        self.assertEqual(channel.message_ids.author_id, user.partner_id)

    def test_bot_user_kept(self):
        root = self.env.ref("base.user_root")
        self.assertEqual(root.partner_id, self.env.ref("base.partner_root"))
        self.assertEqual(root.name, "TecBase Bot")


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
