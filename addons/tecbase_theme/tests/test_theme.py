import re

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestTheme(TransactionCase):
    def test_light_bundle(self):
        bundle = self.env["ir.qweb"]._get_asset_bundle("web.assets_web", js=False)
        css = bundle.preprocess_css().lower()
        self.assertEqual(bundle.css_errors, [])
        # The prototype's light tokens (styles.css): primary, page, text, borders (D5)
        expected = {
            "primary": "--primary: #205ad2",
            "page background": "#fafbfc",
            "text": "#13161b",
            "borders": "#e8ecf0",
            "font face": re.compile(r'@font-face\{font-family: "dm sans"; src: url\("/tecbase_theme/static/fonts/dmsans\.ttf"\)'),
            "text font": '--font-sans-serif: "dm sans"',
        }
        # Names only: the bundle is too long for a failure message.
        missing = [name for name, text in expected.items() if not (text.search(css) if isinstance(text, re.Pattern) else text in css)]
        self.assertEqual(missing, [])
