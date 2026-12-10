from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

# The Apps home as the owner sees it (D2, spec "Solution"): the groups in order, the apps in D1's order.
BASE_HOME = [
    ("Sales", ["CRM", "Sales", "Point of Sale"]),
    ("Customers", ["Contacts"]),
    ("Supply chain", ["Purchase", "Inventory"]),
    ("Finance", ["Invoicing", "Expenses"]),
    ("Other", ["Employees"]),
]


def names(home):
    return [(group["name"], [app["name"] for app in group["apps"]]) for group in home]


@tagged("post_install", "-at_install")
class TestAppsHome(TransactionCase):
    def test_base_groups_as_admin(self):
        home = self.env["ir.ui.menu"].with_user(self.env.ref("base.user_admin")).get_tecbase_home()
        self.assertEqual(names(home), BASE_HOME)

    def test_other_apps_left_out(self):
        # Decision "Odoo's other apps": Discuss, Calendar and Dashboards are not on the Apps home.
        apps = [app for _group, group_apps in names(self.env["ir.ui.menu"].get_tecbase_home()) for app in group_apps]
        for name in ("Discuss", "Calendar", "Dashboards"):
            self.assertNotIn(name, apps)

    def test_menu_rights(self):
        # A user without the Point of Sale groups does not see its app (Odoo's menu groups).
        user = new_test_user(self.env, login="home_user", groups="base.group_user")
        apps = [app for _group, group_apps in names(self.env["ir.ui.menu"].with_user(user).get_tecbase_home()) for app in group_apps]
        self.assertNotIn("Point of Sale", apps)
        self.assertIn("Employees", apps)


@tagged("post_install", "-at_install")
class TestAppsHomeTour(HttpCase):
    def test_apps_home_tour(self):
        self.env.ref("base.user_admin").name = "Aisha Rahman"
        self.start_tour("/odoo/apps-home", "tecbase_apps_home", login="admin")

    def test_start_page(self):
        # D4: the Apps home after login.
        self.start_tour("/web/login", "tecbase_login_apps_home")

    def test_own_home_action(self):
        # D4: a user's own Home Action still wins.
        new_test_user(self.env, login="home_contacts", groups="base.group_user,base.group_partner_manager",
                      action_id=self.env.ref("contacts.action_contacts").id)
        self.start_tour("/web/login", "tecbase_login_home_action")

    def test_app_switcher(self):
        customer = self.env["res.partner"].create({"name": "Switcher Customer"})
        self.env["sale.order"].create({"partner_id": customer.id, "user_id": self.env.ref("base.user_admin").id})
        self.start_tour("/odoo/sales", "tecbase_app_switcher", login="admin")
