import json
from unittest.mock import patch

from odoo.exceptions import AccessError
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

from odoo.addons.auth_totp.models.totp import TOTP

from .test_screens import appearance


@tagged("post_install", "-at_install")
class TestOwnProfile(TransactionCase):
    """Run 8 T-10: the page writes with the user's own rights, so Odoo's list of the fields that a user may write on their own
    record is its guard."""

    def setUp(self):
        super().setUp()
        self.user = new_test_user(self.env, login="own_profile", groups="base.group_user")
        self.other = new_test_user(self.env, login="other_profile", groups="base.group_user")

    def test_own_fields(self):
        own = self.user.with_user(self.user)
        own.write({"name": "My Name", "signature": "Me", "notification_type": "inbox"})
        self.assertEqual((self.user.name, self.user.notification_type), ("My Name", "inbox"))

    def test_another_user(self):
        for values in ({"name": "Not Mine"}, {"signature": "Not mine"}, {"image_1920": False}, {"lang": "en_US"}):
            with self.subTest(values), self.assertRaises(AccessError):
                self.other.with_user(self.user).write(values)

    def test_a_field_outside_the_list(self):
        for values in ({"login": "boss"}, {"group_ids": [(4, self.env.ref("base.group_system").id)]}, {"company_ids": [(5,)]}):
            with self.subTest(values), self.assertRaises(AccessError):
                self.user.with_user(self.user).write(values)

    def test_the_business_is_closed(self):
        # The side shows these links to users with Settings rights alone; the server refuses the others.
        self.assertFalse(self.user.has_group("base.group_system"))
        with self.assertRaises(AccessError):
            self.env.company.with_user(self.user).write({"name": "Mine now"})
        with self.assertRaises(AccessError):
            self.env["res.config.settings"].with_user(self.user).create({}).execute()


class ProfileTour(HttpCase):
    """The profile tour (tours/profile_tour.js): the two account pages, as an employee who has Settings rights."""

    def setUp(self):
        super().setUp()
        self.env["res.lang"]._activate_lang("en_GB")
        self.user = new_test_user(self.env, login="pat_profile", password="pat_profile", name="Pat Profile", email="pat@example.com", lang="en_US", tz="UTC",
                                  groups="base.group_system,base.group_partner_manager")
        self.env["hr.employee"].create({"name": "Pat Profile", "user_id": self.user.id})

    def flow(self, name, login="pat_profile"):
        self.start_tour("/odoo/contacts", name, login=login, timeout=180)


@tagged("post_install", "-at_install")
class TestProfile(ProfileTour):
    browser_size = "1440x900"

    def test_pages(self):
        self.flow("tecbase_profile")
        self.assertEqual(self.user.name, "Pat New Name")
        self.assertEqual(self.user.lang, "en_GB")
        self.assertTrue(bytes(self.user.image_1920).startswith(b"\x89PNG"))
        self.assertEqual(self.user.notification_type, "inbox")
        self.assertEqual(self.user.res_users_settings_id.channel_notifications, "no_notif")
        self.assertEqual(self.user.private_phone, "+60 12-345 6789")  # typed, then the other page opened

    def test_security(self):
        with patch.object(TOTP, "match", lambda self, code, *args, **kwargs: 1 if code == 123456 else None):
            self.flow("tecbase_profile_security")
        self.assertTrue(self.user.totp_enabled)
        self.assertEqual(self.user.api_key_ids.mapped("name"), ["Tour key"])
        credential = {"login": self.user.login, "password": "a new password 1", "type": "password"}
        self.assertTrue(self.user.with_user(self.user)._check_credentials(credential, {"interactive": True}))

    def test_without_settings_rights(self):
        new_test_user(self.env, login="plain_profile", name="Plain Profile", groups="base.group_user")
        self.flow("tecbase_profile_plain", login="plain_profile")


class ProfileScreens(ProfileTour):
    """Both pages in Light and Dark: the contrast, no cut value, no text that names Odoo."""

    def screens(self, mode):
        self.user.image_1920 = False
        with appearance(mode):
            self.start_tour("/odoo", "tecbase_profile_screens", login="pat_profile", cookies={"color_scheme": mode}, timeout=120,
                            code=f"window.tecbaseScreen = {json.dumps({'mode': mode, 'brand': True})}; odoo.startTour('tecbase_profile_screens', {{stepDelay: 0, debug: false}})")

    def test_light(self):
        self.screens("light")

    def test_dark(self):
        self.screens("dark")


@tagged("post_install", "-at_install")
class TestProfileScreens1440(ProfileScreens):
    browser_size = "1440x900"
    allow_inherited_tests_method = True


@tagged("post_install", "-at_install")
class TestProfileScreens390(ProfileScreens):
    browser_size = "390x844"
    allow_inherited_tests_method = True
