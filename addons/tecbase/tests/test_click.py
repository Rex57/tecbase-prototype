import logging
import time

from odoo import fields
from odoo.addons.base.tests.common import HttpCaseWithUserDemo
from odoo.tests import HttpCase, tagged

from .test_screens import appearance, on_each_page

_logger = logging.getLogger(__name__)

# Odoo's click test as Odoo starts it (odoo-src addons/web/tests/test_click_everywhere.py, TestMenusAdmin): the clickbot in its
# full mode, one browser run per root app. Odoo's own classes are not in TecBase's runs (tag -standard), so this one runs them
# with the TecBase modules (run 9, D2). Before the bot starts, the page must be in the test's mode, as the screen tours check it
# (tours/screens_tour.js: Odoo's dark bundle), so a Light page cannot pass as Dark (T-2).
CLICK = """const dark = Boolean(document.querySelector("[href*='web.assets_web_dark'], [src*='web.assets_web_dark']"));
if (dark !== (%(mode)r === "dark")) {
    console.error(`the test asks for %(mode)s but the page is in ${dark ? "dark" : "light"}`);
} else {
    odoo.loader.modules.get('@web/webclient/clickbot/clickbot_loader').startClickEverywhere({ xmlId: %(xmlid)r, logger: true });
}"""
# The clickbot goes back from a record by Odoo's back button (.o_back_button); TecBase opens a record in its pop-up, which goes back
# by its X, as the clickbot does for a dialog (EXCEPTION_RECORD_ACTIONS of lunch.menu_lunch in web/static/src/webclient/clickbot/clickbot.js).
POPUP_BACK = """new MutationObserver(() => document.querySelectorAll(".o_tecbase_popup .modal-header .btn-close").forEach((close) => close.classList.add("o_back_button")))
    .observe(document, { childList: true, subtree: true });"""
# Odoo's own error, skipped for the demo user only (run 9 D4): Expenses' filter "To Post" searches the expense's journal entry
# (account_move_id.state), which a normal user may not read, so it shows an Access Error with Odoo alone too (odoo-src
# addons/hr_expense/views/hr_expense_views.xml:507). The clickbot clicks no filter item with the class o_add_custom_filter.
SKIP_TO_POST = """new MutationObserver(() => {
    if (window.odoo?.__WOWL_DEBUG__?.root?.env.services.action.currentController?.props.resModel === "hr.expense") {
        document.querySelectorAll(".o_filter_menu > .o_menu_item").forEach((item) => item.textContent.trim() === "To Post" && item.classList.add("o_add_custom_filter"));
    }
}).observe(document, { childList: true, subtree: true });"""

# A tap on a row of the Kitchen Display's Tickets opens nothing (v1.0.1 T-8), and the clickbot clicks the first row of a list, when its
# cells have the class cursor-pointer, and waits for a form.
SKIP_TICKET_ROW = """new MutationObserver(() => {
    if (window.odoo?.__WOWL_DEBUG__?.root?.env.services.action.currentController?.props.resModel === "tecbase.kitchen.ticket") {
        document.querySelectorAll(".o_data_cell.cursor-pointer").forEach((cell) => cell.classList.remove("cursor-pointer"));
    }
}).observe(document, { childList: true, subtree: true });"""


class ClickEverywhere:
    """The click test of every root app that the user of login sees, each a subtest, in the mode of the class (light or dark)."""

    login = "admin"
    mode = "light"
    skips = ""  # a script that keeps the clickbot from Odoo's own errors (D4)
    allow_inherited_tests_method = True  # Odoo's loader runs only a class's own test methods without it

    def kitchen_ticket(self, till):
        """A row for the Kitchen Display's list of tickets."""
        session = self.env["pos.session"].create({"config_id": till.id})
        order = self.env["pos.order"].create({"session_id": session.id, "company_id": till.company_id.id, "amount_tax": 0, "amount_total": 0, "amount_paid": 0, "amount_return": 0})
        session.write({"state": "closed", "start_at": fields.Datetime.now(), "stop_at": fields.Datetime.now()})
        self.env["tecbase.kitchen.ticket"].create({"order_id": order.id, "station_id": self.env.ref("tecbase_kitchen.station_kitchen").id})

    def test_click(self):
        user = self.env["res.users"].search([("login", "=", self.login)])
        user.tour_enabled = False  # no onboarding tour over the clickbot
        till = self.env["pos.config"].create({"name": "Click Restaurant", "module_pos_restaurant": True})  # the Kitchen Display shows only with a restaurant till
        menus = self.env["ir.ui.menu"].with_user(user).load_menus(False)
        apps = [menus[app] for app in menus["root"]["children"]]
        self.assertEqual("tecbase_kitchen.menu_root" in [app["xmlid"] for app in apps], user.has_group("tecbase_kitchen.group_kitchen"))
        for app in apps:
            if app["xmlid"] == "tecbase_kitchen.menu_root":
                self.kitchen_ticket(till)  # not before the Point of Sale: with a session, its menu Register leaves the page and opens the till
            with self.subTest(app=app["name"]):
                start = time.monotonic()
                try:
                    with appearance(self.mode), on_each_page(POPUP_BACK + SKIP_TICKET_ROW + self.skips):
                        self.browser_js("/odoo", CLICK % {"mode": self.mode, "xmlid": app["xmlid"]}, "odoo.isReady === true", login=self.login, cookies={"color_scheme": self.mode},
                                        timeout=1200, success_signal="clickbot test succeeded")
                finally:
                    _logger.info("click test %s (%s), %s: %.0f s", app["name"], app["xmlid"], self.mode, time.monotonic() - start)


@tagged("post_install", "-at_install")
class TestClickAdmin(ClickEverywhere, HttpCase):
    pass


@tagged("post_install", "-at_install")
class TestClickAdminDark(ClickEverywhere, HttpCase):
    mode = "dark"


# Odoo's demo user, a normal internal user, made by Odoo's test class on a database without demo data (run 9 D9).
@tagged("post_install", "-at_install")
class TestClickDemo(ClickEverywhere, HttpCaseWithUserDemo):
    login = "demo"
    skips = SKIP_TO_POST


@tagged("post_install", "-at_install")
class TestClickDemoDark(ClickEverywhere, HttpCaseWithUserDemo):
    login = "demo"
    mode = "dark"
    skips = SKIP_TO_POST
