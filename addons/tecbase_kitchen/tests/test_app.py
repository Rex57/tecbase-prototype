from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged
from odoo.tools import file_open


def app_names(env, user):
    return [app["name"] for group in env["ir.ui.menu"].with_user(user).get_tecbase_home() for app in group["apps"]]


@tagged("post_install", "-at_install")
class TestKitchenApp(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.admin = cls.env.ref("base.user_admin")
        cls.env["pos.config"].search([]).module_pos_restaurant = False
        cls.till = cls.env["pos.config"].create({"name": "Kitchen Test Till"})

    def assertApp(self, shown):
        self.assertEqual("Kitchen Display" in app_names(self.env, self.admin), shown)

    def test_till_set_to_restaurant_and_back(self):
        self.assertApp(False)
        self.till.module_pos_restaurant = True
        self.assertApp(True)
        second = self.env["pos.config"].create({"name": "Second Till", "module_pos_restaurant": True})
        self.till.module_pos_restaurant = False
        self.assertApp(True)  # the second one is still a restaurant
        second.module_pos_restaurant = False
        self.assertApp(False)

    def test_new_restaurant_till(self):
        self.env["pos.config"].create({"name": "New Restaurant", "module_pos_restaurant": True})
        self.assertApp(True)

    def test_last_restaurant_archived(self):
        self.till.module_pos_restaurant = True
        self.till.active = False
        self.assertApp(False)
        self.till.active = True
        self.assertApp(True)

    def test_last_restaurant_deleted(self):
        self.till.module_pos_restaurant = True
        self.till.unlink()
        self.assertApp(False)

    def test_a_manager_of_the_point_of_sale_changes_the_till(self):
        # The manager may not write a menu; the app follows the till all the same.
        manager = new_test_user(self.env, login="kitchen_manager", groups="point_of_sale.group_pos_manager")
        self.till.with_user(manager).module_pos_restaurant = True
        self.assertApp(True)

    def test_after_a_module_update(self):
        # An update writes active=True on the menus of a module (Odoo's convert.py); the registry load after it corrects that.
        menu = self.env.ref("tecbase_kitchen.menu_root")
        menu.active = True
        self.env["ir.ui.menu"]._register_hook()
        self.assertApp(False)
        self.till.module_pos_restaurant = True
        menu.active = False
        self.env["ir.ui.menu"]._register_hook()
        self.assertApp(True)

    def test_who_sees_the_app(self):
        self.till.module_pos_restaurant = True
        plain = set(app_names(self.env, new_test_user(self.env, login="kitchen_none", groups="base.group_user")))
        # Odoo gives the right of a cashier more apps (Contacts, for example), and the right of a chef none.
        regular = set(app_names(self.env, new_test_user(self.env, login="kitchen_regular", groups="base.group_user,base.group_user_regular")))
        for login, groups, apps in (
            ("kitchen_only", "tecbase_kitchen.group_kitchen", plain | {"Kitchen Display"}),
            ("kitchen_cashier", "point_of_sale.group_pos_user", regular | {"Kitchen Display", "Point of Sale"}),
            ("kitchen_pos_manager", "point_of_sale.group_pos_manager", regular | {"Kitchen Display", "Point of Sale", "Inventory"}),
        ):
            with self.subTest(login):
                user = new_test_user(self.env, login=login, groups=groups)
                self.assertEqual(set(app_names(self.env, user)), apps)
                self.assertEqual(user.has_group("base.group_user_regular"), login != "kitchen_only")

    def test_tile(self):
        self.till.module_pos_restaurant = True
        sales, = [group for group in self.env["ir.ui.menu"].with_user(self.admin).get_tecbase_home() if group["id"] == "sales"]
        tile, = [app for app in sales["apps"] if app["name"] == "Kitchen Display"]
        self.assertEqual(tile["color"], "#b45309")
        with file_open("tecbase_kitchen/static/description/icon.svg", "rb") as picture:
            self.assertEqual(self.env.ref("tecbase_kitchen.menu_root").web_icon_data.content, picture.read())


@tagged("post_install", "-at_install")
class TestKitchenBoard(HttpCase):
    def test_empty_board(self):
        self.env["pos.config"].create({"name": "Kitchen Tour Till", "module_pos_restaurant": True})
        new_test_user(self.env, login="kitchen_tour", groups="tecbase_kitchen.group_kitchen")
        self.start_tour("/odoo/apps-home", "tecbase_kitchen_empty", login="kitchen_tour")
