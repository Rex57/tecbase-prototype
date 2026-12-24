import io
import re

from PIL import Image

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

    def test_guest_page_icon(self):
        channel = self.env["discuss.channel"]._create_channel(name="Open meeting", group_id=None)
        html = self.url_open(channel.invitation_url).text
        self.assertIn('href="/tecbase_theme/static/src/img/favicon.ico"', html)
        self.assertNotIn("/web/static/img/favicon.ico", html)

    def test_installed_app_name(self):
        # The name that the placeholder in Settings shows; a name set there wins.
        self.assertEqual(self.url_open("/web/manifest.webmanifest").json()["name"], "TecBase")
        self.env["ir.config_parameter"].set_str("web.web_app_name", "My Shop")
        self.assertEqual(self.url_open("/web/manifest.webmanifest").json()["name"], "My Shop")

    def test_installed_app_look(self):
        # Run 8 D21: the installed app has TecBase's icon and the top bar's colour, also the app of one path and the open page.
        manifest = self.url_open("/web/manifest.webmanifest").json()
        self.assertEqual([icon["sizes"] for icon in manifest["icons"]], ["192x192", "512x512"])
        for icon in manifest["icons"]:
            with self.subTest(icon["sizes"]):
                self.assertNotIn("odoo", icon["src"])
                answer = self.url_open(icon["src"])
                self.assertEqual((answer.status_code, answer.headers["Content-Type"], icon["type"]), (200, "image/png", "image/png"))
                self.assertEqual("%dx%d" % Image.open(io.BytesIO(answer.content)).size, icon["sizes"])
        one = self.url_open("/web/manifest.scoped_app_manifest?app_id=no_such_module&path=/app/x&app_name=Shop")
        for name, colours in (("the app", manifest), ("one path", one.json())):
            with self.subTest(name):
                self.assertEqual((colours["background_color"], colours["theme_color"]), ("#101b2c", "#101b2c"))
        self.assertEqual((one.headers["Content-Type"], one.json()["name"], one.json()["scope"]), ("application/manifest+json", "Shop", "/app/x"))
        self.authenticate("admin", "admin")
        self.assertEqual(re.findall(r'<meta name="theme-color" content="([^"]*)"', self.url_open("/odoo").text), ["#101b2c"])
        offline = self.url_open("/odoo/offline").text
        self.assertIn("TecBase will load as soon as you're back online.", offline)
        self.assertIn('alt="TecBase logo"', offline)
        self.assertIn("#205ad2", offline)
        for name, text in (("offline", offline), ("one path", one.text)):
            for mark in ("odoo-icon", "Odoo", "714B67"):
                with self.subTest(name, mark=mark):
                    self.assertNotIn(mark, text)

    def test_install_page(self):
        # Run 8 F45: the page behind "Install App" of a till.
        self.browser_js("/scoped_app?app_id=point_of_sale&path=pos-self%2F1&app_name=Shop", """
            const page = document.querySelector(".o_install_scoped_app");
            const marks = [...document.querySelectorAll("[href], [alt], [title], [placeholder]")].filter((el) => page.contains(el)).flatMap((el) => [...el.attributes].map((a) => a.value));
            const named = [document.title, page.innerText, ...marks].filter((text) => /odoo/i.test(text));
            console[named.length ? "error" : "log"](named.length ? `names Odoo: ${named.join(" | ")}` : "test successful");
        """, "document.querySelector('.o_install_scoped_app .fade.show h1')?.innerText === 'Shop'")

    def test_push_icon(self):
        # Run 8 D21: a message without an author has TecBase's icon on the device; with one, the author's picture.
        partner = self.env["res.partner"].create({"name": "Push Partner"})
        for author, icon in ((False, "/tecbase_theme/static/src/img/icon-192.png"), (partner.id, f"/web/image/res.partner/{partner.id}/avatar_128")):
            with self.subTest(icon):
                message = self.env["mail.message"].create({"model": "res.partner", "res_id": partner.id, "body": "Hello", "author_id": author})
                self.assertEqual(partner._notify_by_web_push_prepare_payload(message)["options"]["icon"], icon)

    def test_brand_promotion_hidden(self):
        html = str(self.env["ir.qweb"]._render("web.brand_promotion"))
        self.assertNotIn("odoo.com", html)
        self.assertNotIn("Odoo", html)
