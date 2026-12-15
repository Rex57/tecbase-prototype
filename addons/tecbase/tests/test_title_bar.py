import json
import re

from odoo.tests import HttpCase, TransactionCase, tagged
from odoo.tools import file_open

from .test_screens import NEW_BUTTONS


@tagged("post_install", "-at_install")
class TestNewButtonTable(TransactionCase):
    """Run 8a D9: the table of static/src/new_button.js has the text of each screen, by the action that its menu opens."""

    def test_whole_table(self):
        with file_open("tecbase/static/src/new_button.js") as source:
            table = dict(re.findall(r'^    "([\w.]+)": _t\("([^"]+)"\),$', source.read(), re.M))
        admin = self.env.ref("base.user_admin")
        found = {}
        for xmlid, text in NEW_BUTTONS.items():
            with self.subTest(xmlid):
                action = self.env.ref(xmlid).action.with_user(admin)
                opened = action.run() if action._name == "ir.actions.server" else action._get_action_dict()
                self.assertEqual(table.get(opened["xml_id"]), text)
                found[opened["xml_id"]] = text
        self.assertEqual(table, found)


@tagged("post_install", "-at_install")
class TestTitleBar(HttpCase):
    """Run 8a T-5: the title bar's steps, as a user goes along them."""

    browser_size = "1440x900"

    def setUp(self):
        super().setUp()
        self.customer = self.env["res.partner"].create({"name": "Trail Customer", "customer_rank": 1})
        self.order = self.env["sale.order"].create({"partner_id": self.customer.id, "user_id": self.env.ref("base.user_admin").id})

    def test_steps(self):
        trail = {"customer": self.customer.id, "order": self.order.id, "name": self.order.name}
        self.start_tour("/odoo", "tecbase_title_bar_steps", login="admin",
                        code=f"window.tecbaseTrail = {json.dumps(trail)}; odoo.startTour('tecbase_title_bar_steps')")

    def test_page_without_a_menu(self):
        self.start_tour("/odoo", "tecbase_title_bar_no_menu", login="admin")

    def test_page_by_its_address(self):
        self.start_tour(f"/odoo/res.partner/{self.customer.id}", "tecbase_title_bar_address", login="admin")


@tagged("post_install", "-at_install")
class TestTitleBarPhone(HttpCase):
    browser_size = "390x844"

    def test_long_name(self):
        customer = self.env["res.partner"].create({"name": "A Customer With A Very Long Name That No Phone Can Show In One Row"})
        self.start_tour(f"/odoo/res.partner/{customer.id}", "tecbase_title_bar_long_name", login="admin")
