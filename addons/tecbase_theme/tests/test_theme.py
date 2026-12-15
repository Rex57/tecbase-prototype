import re

from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

DARK_CLOSE = re.compile(r"\.modal \.btn-close(?:,\s*\.o_notification \.btn-close)?\s*\{\s*filter:\s*invert\(1\) grayscale\(100%\) brightness\(200%\)")
DARK_BACKDROP = re.compile(r'\.modal:not\(\[data-bs-backdrop="false"\]\)\s*\{\s*background-color:\s*rgba\(0,\s*0,\s*0,\s*0\.6\)')


@tagged("post_install", "-at_install")
class TestTheme(TransactionCase):
    def assertBundle(self, bundle_name, expected):
        bundle = self.env["ir.qweb"]._get_asset_bundle(bundle_name, js=False)
        css = bundle.preprocess_css().lower()
        self.assertEqual(bundle.css_errors, [])
        # Names only: the bundle is too long for a failure message.
        missing = [name for name, text in expected.items() if not (text.search(css) if isinstance(text, re.Pattern) else text in css)]
        self.assertEqual(missing, [])

    def test_light_bundle(self):
        # The prototype's light tokens (styles.css; the borders: theme.css, run 8a): primary, page, text, borders (D5)
        self.assertBundle("web.assets_web", {
            "primary": "--primary: #205ad2",
            "page background": "#fafbfc",
            "text": "#13161b",
            "borders": "--border-color: #e2e7ee",
            "font face": re.compile(r'@font-face\{font-family: "dm sans"; src: url\("/tecbase_theme/static/fonts/dmsans\.ttf"\)'),
            "text font": '--font-sans-serif: "dm sans"',
            "italic font face": re.compile(r'@font-face\{font-family: "dm sans"; src: url\("/tecbase_theme/static/fonts/dmsans-italic\.ttf"\)[^}]*font-style: italic'),
        })

    def test_frontend_bundle(self):
        # The login, reset and portal pages (D10, D11: light only)
        self.assertBundle("web.assets_frontend", {
            "primary": "--primary: #205ad2",
            "font face": re.compile(r'@font-face\{font-family: "dm sans"; src: url\("/tecbase_theme/static/fonts/dmsans\.ttf"\)'),
            "italic font face": re.compile(r'@font-face\{font-family: "dm sans"; src: url\("/tecbase_theme/static/fonts/dmsans-italic\.ttf"\)[^}]*font-style: italic'),
            "text font": '--font-sans-serif: "dm sans"',
        })

    def test_dark_bundle(self):
        # The prototype's dark tokens (theme.css): page, surface, text, borders; the blue stays (D5)
        self.assertBundle("web.assets_web_dark", {
            "colour scheme": "color-scheme: dark",
            "page background": "--body-bg: #101822",
            "surface": "#172130",
            "text": "--body-color: #e7edf6",
            "borders": "--border-color: #2e3d51",
            "primary": "--primary: #205ad2",
            # F5: Bootstrap's white close on the dialogs' X, and a clear dim of the page behind
            "white close": DARK_CLOSE,
            "dim behind dialogs": DARK_BACKDROP,
        })

    def test_light_keeps_dialog_look(self):
        # F5: the dark dialog rules stay out of Light.
        css = self.env["ir.qweb"]._get_asset_bundle("web.assets_web", js=False).preprocess_css().lower()
        self.assertIsNone(DARK_CLOSE.search(css))
        self.assertIsNone(DARK_BACKDROP.search(css))


@tagged("post_install", "-at_install")
class TestColorScheme(HttpCase):
    def test_cookie_loads_dark_bundle(self):
        self.authenticate("admin", "admin")
        self.opener.cookies.set("color_scheme", "dark")
        self.assertIn("web.assets_web_dark", self.url_open("/odoo").text)
        for value in ("light", "Dark", "", "darker"):
            self.opener.cookies.set("color_scheme", value)
            self.assertNotIn("web.assets_web_dark", self.url_open("/odoo").text, value)
        del self.opener.cookies["color_scheme"]
        self.assertNotIn("web.assets_web_dark", self.url_open("/odoo").text)


@tagged("post_install", "-at_install")
class TestRole(HttpCase):
    def role_of(self, login):
        self.authenticate(login, login)
        return self.make_jsonrpc_request("/web/session/get_session_info")["tecbase_role"]

    def test_role_in_session_info(self):
        # The rule of decision D6: the admin made at setup, other Settings users, everyone else.
        new_test_user(self.env, login="settings_user", groups="base.group_user,base.group_system")
        new_test_user(self.env, login="internal_user", groups="base.group_user")
        self.assertEqual(self.role_of("admin"), "Owner")
        self.assertEqual(self.role_of("settings_user"), "Admin")
        self.assertEqual(self.role_of("internal_user"), "User")
