from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged
from odoo.tools.convert import convert_file

from .test_app_switches import switch

# D2: the prototype's Sales and Purchase screens that Odoo 20 has no menu for (facts part 4).
# xml id: (parent, action, groups on the menu itself)
NEW_MENUS = {
    "tecbase.menu_sale_to_invoice_orders": ("tecbase.menu_sale_to_invoice", "tecbase.action_orders_to_invoice", []),
    "tecbase.menu_sale_to_upsell_orders": ("tecbase.menu_sale_to_invoice", "tecbase.action_orders_to_upsell", []),
    "tecbase.menu_sale_product_variants": ("sale.product_menu_catalog", "tecbase.action_product_variants", ["product.group_product_variant"]),
    "tecbase.menu_purchase_product_variants": ("purchase.menu_purchase_products", "tecbase.action_product_variants", ["product.group_product_variant"]),
    "tecbase.menu_sale_payment_methods": ("sale.menu_sale_config", "payment.action_payment_method", []),
    "tecbase.menu_sale_order_tags": ("sale.menu_sales_config", "sales_team.sales_team_crm_tag_action", []),
    "tecbase.menu_sale_payment_terms": ("sale.menu_sales_config", "account.action_payment_term_form", ["account.group_account_invoice", "account.group_account_readonly"]),
    "tecbase.menu_sale_product_categories": ("tecbase.menu_sale_config_products", "product.product_category_action_form", []),
    "tecbase.menu_sale_product_tags": ("tecbase.menu_sale_config_products", "product.product_tag_action", []),
    "tecbase.menu_sale_uom": ("tecbase.menu_sale_config_products", "uom.uom_uom_action_list", ["uom.group_uom"]),
    "tecbase.menu_purchase_vendor_performance": ("purchase.purchase_report_main", "purchase_stock.action_purchase_vendor_delay_report", []),
}
SALES_CONFIG_MENUS = [xmlid for xmlid in NEW_MENUS if NEW_MENUS[xmlid][0] in ("sale.menu_sale_config", "sale.menu_sales_config", "tecbase.menu_sale_config_products")]


def visible(env, user, xmlid):
    """Shown in the user's menus: the menu and each of its parents pass their groups (as load_menus builds the tree)."""
    ids = env["ir.ui.menu"].with_user(user)._visible_menu_ids()
    menu = env.ref(xmlid)
    return all(m.id in ids for m in menu + menu.parent_id + menu.parent_id.parent_id + menu.parent_id.parent_id.parent_id)


@tagged("post_install", "-at_install")
class TestMenus(TransactionCase):
    def test_new_menus(self):
        for xmlid, (parent, action, groups) in NEW_MENUS.items():
            with self.subTest(xmlid):
                menu = self.env.ref(xmlid)
                self.assertEqual(menu.parent_id, self.env.ref(parent))
                self.assertEqual(menu.action, self.env.ref(action))
                self.assertEqual(menu.group_ids, self.env["res.groups"].browse([self.env.ref(g).id for g in groups]))
        self.assertEqual(self.env.ref("tecbase.menu_sale_to_invoice").parent_id, self.env.ref("sale.sale_menu_root"))
        self.assertEqual(self.env.ref("tecbase.menu_sale_to_invoice").group_ids, self.env.ref("sales_team.group_sale_salesman"))
        self.assertEqual(self.env.ref("tecbase.menu_sale_config_products").parent_id, self.env.ref("sale.menu_sale_config"))
        self.assertEqual(self.env.ref("tecbase.action_product_variants").res_model, "product.product")

    def test_orders_to_invoice_and_upsell_filters(self):
        for action, flt in (("tecbase.action_orders_to_invoice", "to_invoice"), ("tecbase.action_orders_to_upsell", "to_upsell")):
            with self.subTest(action):
                data = self.env["ir.actions.act_window"]._for_xml_id(action)
                self.assertEqual(data["res_model"], "sale.order")
                self.assertEqual(data["search_view_id"][0], self.env.ref("sale.sale_order_view_search_inherit_sale").id)
                self.assertEqual(data["context"], f"{{'search_default_{flt}': 1}}")

    def test_sales_user_without_config(self):
        # Failure path: a Sales user who is not a Sales manager does not see the Sales > Configuration menus.
        user = new_test_user(self.env, login="menu_salesman", groups="base.group_user,sales_team.group_sale_salesman,account.group_account_invoice,uom.group_uom")
        manager = new_test_user(self.env, login="menu_sale_manager", groups="base.group_user,sales_team.group_sale_manager,account.group_account_invoice,uom.group_uom")
        # Payment methods: Odoo lets only Settings users read payment.method (as for Odoo's own Payments menu next to it).
        admin = new_test_user(self.env, login="menu_sale_admin", groups="base.group_user,sales_team.group_sale_manager,base.group_system")
        for xmlid in SALES_CONFIG_MENUS:
            with self.subTest(xmlid):
                self.assertFalse(visible(self.env, user, xmlid))
                self.assertTrue(visible(self.env, admin if xmlid == "tecbase.menu_sale_payment_methods" else manager, xmlid))
        self.assertTrue(visible(self.env, user, "tecbase.menu_sale_to_invoice_orders"))

    def test_variants_need_the_setting(self):
        # Failure path: without the Variants setting's group, no Product variants menu.
        user = new_test_user(self.env, login="menu_no_variants", groups="base.group_user,sales_team.group_sale_salesman,purchase.group_purchase_user")
        self.env.ref("base.group_user").implied_ids -= self.env.ref("product.group_product_variant")
        user.group_ids -= self.env.ref("product.group_product_variant")
        self.assertNotIn(self.env.ref("product.group_product_variant"), user.all_group_ids)
        for xmlid in ("tecbase.menu_sale_product_variants", "tecbase.menu_purchase_product_variants"):
            with self.subTest(xmlid):
                self.assertFalse(visible(self.env, user, xmlid))
        user.group_ids += self.env.ref("product.group_product_variant")
        self.assertTrue(visible(self.env, user, "tecbase.menu_sale_product_variants"))

    def test_sales_off_hides_new_menus(self):
        # Failure path: with Sales switched off (run 5), no new Sales menu shows (their root is inactive).
        admin = self.env.ref("base.user_admin")
        switch(self.env(user=admin), tecbase_app_sale=False)
        menus = self.env["ir.ui.menu"].with_user(admin).load_menus(False)
        for xmlid in [x for x in NEW_MENUS if "purchase" not in x] + ["tecbase.menu_sale_to_invoice"]:
            with self.subTest(xmlid):
                self.assertNotIn(self.env.ref(xmlid).id, menus)

    def test_team_members_for_sales_managers(self):
        # D8: CRM > Configuration > Team members without developer mode, for Sales managers only.
        manager = new_test_user(self.env, login="members_manager", groups="base.group_user,sales_team.group_sale_manager")
        user = new_test_user(self.env, login="members_salesman", groups="base.group_user,sales_team.group_sale_salesman_all_leads")
        self.assertTrue(visible(self.env, manager, "crm.crm_team_member_config"))
        self.assertFalse(visible(self.env, user, "crm.crm_team_member_config"))

    def test_vendor_performance_for_purchase_managers(self):
        # T-5, review F10: Vendor Performance shows to Purchase managers only (the group of its parent, Reporting).
        user = new_test_user(self.env, login="vendor_perf_user", groups="base.group_user,purchase.group_purchase_user")
        manager = new_test_user(self.env, login="vendor_perf_manager", groups="base.group_user,purchase.group_purchase_manager")
        self.assertFalse(visible(self.env, user, "tecbase.menu_purchase_vendor_performance"))
        self.assertTrue(visible(self.env, manager, "tecbase.menu_purchase_vendor_performance"))


@tagged("post_install", "-at_install")
class TestCrmSettings(TransactionCase):
    def test_leads_and_recurring_on(self):
        # D6, D7: every internal user has Leads and Recurring revenues.
        user = new_test_user(self.env, login="crm_settings_user", groups="base.group_user,sales_team.group_sale_salesman")
        for group in ("crm.group_use_lead", "crm.group_use_recurring_revenues"):
            with self.subTest(group):
                self.assertIn(self.env.ref(group), user.all_group_ids)
        self.assertTrue(visible(self.env, user, "crm.crm_menu_leads"))
        manager = new_test_user(self.env, login="crm_settings_manager", groups="base.group_user,sales_team.group_sale_manager")
        self.assertTrue(visible(self.env, manager, "crm.crm_recurring_plan_menu_config"))  # under Configuration: managers

    def test_switched_off_stays_off_after_update(self):
        # D6/D7 failure path: a Business that switches them off keeps them off after an update of tecbase.
        admin = self.env.ref("base.user_admin")
        self.env(user=admin)["res.config.settings"].create({"group_use_lead": False, "group_use_recurring_revenues": False}).execute()
        convert_file(self.env, "tecbase", "data/tecbase_data.xml", {}, mode="update")
        for group in ("crm.group_use_lead", "crm.group_use_recurring_revenues"):
            with self.subTest(group):
                self.assertNotIn(self.env.ref(group), admin.all_group_ids)
                self.assertNotIn(self.env.ref(group), self.env.ref("base.group_user").all_implied_ids)


@tagged("post_install", "-at_install")
class TestOrdersToInvoiceTour(HttpCase):
    def test_orders_to_invoice(self):
        self.start_tour("/odoo", "tecbase_orders_to_invoice", login="admin")
