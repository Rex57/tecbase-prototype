from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged
from odoo.tools import convert_file
from odoo.tools.misc import file_open


@tagged("post_install", "-at_install")
class TestBot(TransactionCase):
    def test_bot_partner(self):
        bot = self.env.ref("base.partner_root")
        self.assertEqual(bot.name, "TecBase Bot")
        with file_open("tecbase_theme/static/src/img/logo.png", "rb") as logo:
            self.assertEqual(bytes(bot.image_1920), logo.read())

    def test_names_after_update(self):
        # Run 8 T-8: Odoo's records are noupdate, so a database from before run 8 gets these through an update too.
        bot, inbox = self.env.ref("base.partner_root"), self.env.ref("mail.group_mail_notification_type_inbox")
        for old in (False, True):
            if old:
                bot.email, inbox.name = "odoobot@example.com", "Receive notifications in Odoo"
                convert_file(self.env, "tecbase_theme", "data/res_partner_data.xml", {}, mode="update")
            with self.subTest(old=old):
                self.assertEqual(self.env.ref("base.user_root").email, "tecbase-bot@example.com")
                self.assertEqual(inbox.name, "Receive notifications in TecBase")

    def test_own_address_kept(self):
        bot = self.env.ref("base.partner_root")
        bot.email = "bot@business.example"
        convert_file(self.env, "tecbase_theme", "data/res_partner_data.xml", {}, mode="update")
        self.assertEqual(bot.email, "bot@business.example")

    def test_field_labels(self):
        labels = self.env["res.users"].fields_get(["odoobot_state", "odoobot_failed", "notification_type"])
        self.assertEqual(labels["odoobot_state"]["string"], "Bot Status")
        self.assertEqual(labels["odoobot_failed"]["string"], "Bot Failed")
        self.assertEqual(dict(labels["notification_type"]["selection"])["inbox"], "In TecBase")
        self.assertNotIn("Odoo", labels["notification_type"]["help"])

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

    def test_installed_app_name(self):
        # The name that the placeholder in Settings shows; a name set there wins.
        self.assertEqual(self.url_open("/web/manifest.webmanifest").json()["name"], "TecBase")
        self.env["ir.config_parameter"].set_str("web.web_app_name", "My Shop")
        self.assertEqual(self.url_open("/web/manifest.webmanifest").json()["name"], "My Shop")

    def test_brand_promotion_hidden(self):
        html = str(self.env["ir.qweb"]._render("web.brand_promotion"))
        self.assertNotIn("odoo.com", html)
        self.assertNotIn("Odoo", html)
