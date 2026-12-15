import re

from lxml import etree

from odoo.exceptions import AccessError
from odoo.tests import Form, TransactionCase, new_test_user, tagged

from odoo.addons.point_of_sale.tests.common import CommonPosTest


def app_names(env):
    return [app["name"] for group in env["ir.ui.menu"].get_tecbase_home() for app in group["apps"]]


def switch(env, **apps):
    """Save the TecBase apps switches in Settings, as the settings form does."""
    env["res.config.settings"].create(apps).execute()


@tagged("post_install", "-at_install")
class TestAppSwitches(TransactionCase):
    def setUp(self):
        super().setUp()
        self.admin_env = self.env(user=self.env.ref("base.user_admin"))
        self.pos = self.env.ref("point_of_sale.menu_point_root")

    def test_pos_off_and_on(self):
        self.assertTrue(self.admin_env["res.config.settings"].create({}).tecbase_app_point_of_sale)
        switch(self.admin_env, tecbase_app_point_of_sale=False)
        self.assertFalse(self.pos.active)
        self.assertNotIn("Point of Sale", app_names(self.admin_env))
        self.assertFalse(self.admin_env["res.config.settings"].create({}).tecbase_app_point_of_sale)
        self.assertIn("Sales", app_names(self.admin_env))  # only POS goes

        switch(self.admin_env, tecbase_app_point_of_sale=True)
        self.assertTrue(self.pos.active)
        self.assertIn("Point of Sale", app_names(self.admin_env))

    def test_menu_put_back_by_hand_stays_on(self):
        # F2: POS off by the switch, then its menu written active by an admin: on after the next registry load too.
        switch(self.admin_env, tecbase_app_point_of_sale=False)
        self.pos.with_env(self.admin_env).write({"active": True})
        self.assertFalse(self.pos.tecbase_hidden)
        self.assertTrue(self.admin_env["res.config.settings"].create({}).tecbase_app_point_of_sale)
        self.env["ir.ui.menu"]._register_hook()
        self.assertTrue(self.pos.active)

    def test_refused_without_settings_rights(self):
        # Failure path, every route: the settings form and a direct write of the menu (D5: Settings rights only).
        for login, groups in (
            ("switch_user", "base.group_user"),
            ("switch_sales_manager", "base.group_user,sales_team.group_sale_manager"),
            ("switch_rights_admin", "base.group_user,base.group_erp_manager"),
        ):
            user_env = self.env(user=new_test_user(self.env, login=login, groups=groups))
            with self.subTest(login), self.assertRaises(AccessError):
                switch(user_env, tecbase_app_point_of_sale=False)
            with self.subTest(login), self.assertRaises(AccessError):
                self.pos.with_env(user_env).write({"active": False})
            self.assertTrue(self.pos.active)


@tagged("post_install", "-at_install")
class TestAppSwitchKeepsData(CommonPosTest):
    def test_order_still_opens(self):
        # D5: hiding is no delete; a POS order made before the switch still reads and opens by its form action.
        product = self.env["product.product"].create({"name": "Switch Kopi", "list_price": 5, "available_in_pos": True})
        order, _refund = self.create_backend_pos_order({"line_data": [{"product_id": product.id}]})
        switch(self.env(user=self.env.ref("base.user_admin")), tecbase_app_point_of_sale=False)
        self.assertFalse(self.env.ref("point_of_sale.menu_point_root").active)

        action = self.env["ir.actions.act_window"]._for_xml_id("point_of_sale.action_pos_pos_form")
        self.assertEqual(action["res_model"], "pos.order")
        form_view = [view_id for view_id, view_type in action["views"] if view_type == "form"][0]
        self.assertEqual(Form(order, view=form_view).name, order.name)
        self.assertEqual(len(order.lines), 1)


@tagged("post_install", "-at_install")
class TestNoUpgrade(TransactionCase):
    """No setting sells Odoo Enterprise (REQ-3): such an option opens Odoo's upgrade window and never turns on."""

    def test_settings(self):
        arch = self.env["res.config.settings"]._get_view()[0]
        hidden = "ancestor-or-self::*[@invisible='1']"
        upgrades = arch.xpath("//field[starts-with(@widget, 'upgrade_')]")
        self.assertTrue(upgrades)
        self.assertEqual([field.get("name") for field in upgrades if not field.xpath(hidden)], [])
        # Nor does a box of a module that this Odoo lacks (Pricer, AvaTax, the Austrian till); a real module's box stays.
        boxes = {field.get("name"): field for field in arch.xpath("//field") if re.match(r"(pos_)?module_", field.get("name"))}
        modules = set(self.env["ir.module.module"].search([]).mapped("name"))
        visible = [name for name, field in boxes.items() if not field.xpath(hidden)]
        self.assertEqual([name for name in visible if name.removeprefix("pos_").removeprefix("module_") not in modules], [])
        self.assertIn("pos_module_pos_hr", visible)
        # The owner has not every group that a setting asks for.
        seen = etree.fromstring(self.env(user=self.env.ref("base.user_admin"))["res.config.settings"].get_view()["arch"])
        shown = "not(@invisible='1')"
        for form in (arch, seen):
            self.assertEqual([block.get("title") for block in form.xpath(f"//block[*][{shown}][not(*[{shown}])]")], [])
        # The working options beside one stay.
        beside = {
            field.get("name")
            for upgrade in upgrades
            for field in upgrade.xpath("ancestor::setting[1]//field[not(starts-with(@widget, 'upgrade_'))]")
            if not field.xpath(hidden)
        }
        self.assertIn("pos_self_ordering_mode", beside)
