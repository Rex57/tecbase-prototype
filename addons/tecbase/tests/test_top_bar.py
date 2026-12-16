from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon
from odoo.exceptions import AccessError
from odoo.tests import HttpCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestTopBarSearch(HttpCase):
    """Run 8a D4: the search button of the top bar."""

    def test_search(self):
        self.start_tour("/odoo", "tecbase_top_bar_search", login="admin")


@tagged("post_install", "-at_install")
class TestRegister(TestPointOfSaleHttpCommon):
    """Run 8a D4: Point of Sale > Register."""

    def setUp(self):
        super().setUp()
        self.till = self.main_pos_config
        self.env["pos.config"].search([("company_id", "=", self.till.company_id.id), ("id", "!=", self.till.id)]).active = False
        self.till.with_user(self.pos_user).open_ui()

    def test_one_till(self):
        self.start_tour("/odoo", "tecbase_register_one_till", login="pos_user")

    def test_two_tills(self):
        self.till.copy({"name": "Second Till"})
        self.start_tour("/odoo", "tecbase_register_two_tills", login="pos_user")

    def test_no_rights(self):
        # Failure path: no menu, and the action behind it refuses.
        in_company = {"company_id": self.till.company_id.id, "company_ids": [(6, 0, self.till.company_id.ids)]}
        groups = {"register_no_pos": "base.group_partner_manager", "register_stock": "stock.group_stock_manager", "register_sales": "sales_team.group_sale_manager"}
        for login, group in groups.items():
            user = new_test_user(self.env, login=login, groups=f"base.group_user,{group}", **in_company)
            with self.subTest(login), self.assertRaises(AccessError):
                self.env.ref("tecbase.action_pos_register").with_user(user).run()
        self.start_tour("/odoo", "tecbase_register_no_rights", login="register_no_pos")
