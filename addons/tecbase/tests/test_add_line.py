import re

from odoo.tests import HttpCase, tagged
from odoo.tools import file_open

from .test_screens import ADD_LINE


@tagged("post_install", "-at_install")
class TestAddLine(HttpCase):
    """Run 8b D6: "+ Add a line" at the end of the set-up lists; the screen tours check it on each list (ADD_LINE)."""

    def test_table(self):
        """The table of static/src/add_line.js holds the actions of the menus of ADD_LINE, and no other."""
        with file_open("tecbase/static/src/add_line.js") as source:
            table = set(re.findall(r'^    "([\w.]+)",$', source.read(), re.M))
        admin = self.env.ref("base.user_admin")
        found = set()
        for xmlid in ADD_LINE:
            with self.subTest(xmlid):
                action = self.env.ref(xmlid).action.with_user(admin)
                opened = action.run() if action._name == "ir.actions.server" else action._get_action_dict()
                self.assertIn(opened["xml_id"], table)
                found.add(opened["xml_id"])
        self.assertEqual(table, found)

    def test_popup(self):
        """A click opens the Pop-up on a list not edited in place, and a line in place on one that is; a click on a row opens it as before."""
        if self.env["ir.module.module"]._get("tecbase_form_dialog").state != "installed":
            self.skipTest("the Pop-up's module is not in this database; dev/test.sh --all has it")
        self.env["product.tag"].create({"name": "Line Tag"})
        self.env["crm.tag"].create({"name": "Line Crm Tag"})  # a list with a row, not Odoo's empty page
        self.start_tour("/odoo/action-product.product_tag_action", "tecbase_add_line", login="admin")
        self.assertEqual(self.env["product.tag"].search_count([("name", "=", "Line New Tag")]), 1)
