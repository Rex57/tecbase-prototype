from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestAvatar(TransactionCase):
    """Run 8a D11: without a photo, the prototype's blue initials (app-view.css .av-avatar); a photo stays."""

    def svg(self, name, **vals):
        return self.env["res.partner"].create({"name": name, **vals}).avatar_128.content.decode()

    def test_blue_initials(self):
        for name, initials in (("Abigail Peterson", "AP"), ("siti nur aisyah", "SN"), ("Lumber", "L"), ("  Ravi   Kumar ", "RK"), ("<b> & Co", "&lt;&amp;")):
            with self.subTest(name):
                svg = self.svg(name)
                self.assertIn(f">{initials}</text>", svg)
                for colour in ("#edf2f9", "#205ad2", "#1c2d47", "#91b6ff"):  # Light: the tint and the blue; Dark: theirs
                    self.assertIn(colour, svg)

    def test_photo_stays(self):
        photo = self.env.ref("base.user_admin").partner_id.image_1920 or self.env.company.logo
        self.assertTrue(photo)
        partner = self.env["res.partner"].create({"name": "With Photo", "image_1920": photo})
        self.assertEqual(partner.avatar_128, partner.image_128)
