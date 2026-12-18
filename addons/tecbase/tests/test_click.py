import logging
import time

from odoo.tests import HttpCase, tagged

from .test_screens import appearance, on_each_page

_logger = logging.getLogger(__name__)

# Odoo's click test as Odoo starts it (odoo-src addons/web/tests/test_click_everywhere.py, TestMenusAdmin): the clickbot in its
# full mode, one browser run per root app. Odoo's own classes are not in TecBase's runs (tag -standard), so this one runs them
# with the TecBase modules (run 9, D2).
CLICK = "odoo.loader.modules.get('@web/webclient/clickbot/clickbot_loader').startClickEverywhere({ xmlId: '%s', logger: true });"
# The clickbot goes back from a record by Odoo's back button (.o_back_button); TecBase opens a record in its pop-up, which goes back
# by its X, as the clickbot does for a dialog (EXCEPTION_RECORD_ACTIONS of lunch.menu_lunch in web/static/src/webclient/clickbot/clickbot.js).
POPUP_BACK = """new MutationObserver(() => document.querySelectorAll(".o_tecbase_popup .modal-header .btn-close").forEach((close) => close.classList.add("o_back_button")))
    .observe(document, { childList: true, subtree: true });"""


class ClickEverywhere:
    """The click test of the root apps in apps (their xmlids), each a subtest; no apps: every root app."""

    apps = ()
    mode = "light"
    allow_inherited_tests_method = True  # Odoo's loader runs only a class's own test methods without it

    def root_apps(self):
        menus = self.env["ir.ui.menu"].with_user(self.env.ref("base.user_admin")).load_menus(False)
        return [menus[app] for app in menus["root"]["children"] if not self.apps or menus[app]["xmlid"] in self.apps]

    def test_click(self):
        self.env.ref("base.user_admin").tour_enabled = False  # no onboarding tour over the clickbot
        apps = self.root_apps()
        self.assertTrue(apps)
        for app in apps:
            with self.subTest(app=app["name"]):
                start = time.monotonic()
                try:
                    with appearance(self.mode), on_each_page(POPUP_BACK):
                        self.browser_js("/odoo", CLICK % app["xmlid"], "odoo.isReady === true", login="admin", cookies={"color_scheme": self.mode},
                                        timeout=1200, success_signal="clickbot test succeeded")
                finally:
                    _logger.info("click test %s (%s), %s: %.0f s", app["name"], app["xmlid"], self.mode, time.monotonic() - start)


@tagged("post_install", "-at_install")
class TestClickAdmin(ClickEverywhere, HttpCase):
    pass
