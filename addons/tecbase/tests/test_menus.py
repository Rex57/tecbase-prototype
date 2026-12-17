from ast import literal_eval

from lxml import etree

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged
from odoo.tools.convert import convert_file

from .test_app_switches import switch

# D2, run 7 D6: the prototype's screens that Odoo 20 has no menu for.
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
    "tecbase.menu_pos_register": ("point_of_sale.menu_point_root", "tecbase.action_pos_register", []),  # run 8a D4
    # Run 7 D6: Point of Sale and Inventory
    "tecbase.menu_pos_product_variants": ("point_of_sale.pos_config_menu_catalog", "tecbase.action_product_variants", ["product.group_product_variant"]),
    "tecbase.menu_pos_points_of_sale": ("point_of_sale.menu_point_config_product", "point_of_sale.action_pos_config_tree", []),
    "tecbase.menu_stock_product_variants": ("stock.menu_stock_inventory_control", "tecbase.action_product_variants", ["product.group_product_variant"]),
    "tecbase.menu_stock_wave_transfers": ("stock.menu_stock_jobs", "tecbase.action_wave_transfers", ["stock.group_stock_picking_batch"]),
    "tecbase.menu_stock_reordering_rules": ("stock.menu_product_in_config_stock", "stock.action_orderpoint", []),
    # Run 8 T-3 (D4 and the inventory's row): Invoicing
    "tecbase.menu_account_employee_expenses": ("account.menu_finance_payables", "hr_expense.action_hr_expense_account", ["account.group_account_user", "hr_expense.group_hr_expense_user"]),
    "tecbase.menu_account_bank_accounts": ("tecbase.menu_account_banks", "account.action_account_supplier_accounts", []),
    # Run 8 T-6 (D4): Expenses; who sees them: test_expenses.py
    **{f"tecbase.menu_expenses_{step}": ("hr_expense.menu_hr_expense_expenses_to_process", f"tecbase.action_expenses_{step}", []) for step in ("to_approve", "to_post", "to_pay", "all")},
}
# Run 7 D6: Odoo's developer mode menus that a manager sees.
STOCK_MANAGER_MENUS = ["stock.menu_stock_references", "stock_account.valuation_adjustments_menu", "stock.menu_wms_barcode_nomenclature_all",
                       "stock_delivery.menu_delivery_zip_prefix"]
SALES_CONFIG_MENUS = [xmlid for xmlid in NEW_MENUS if NEW_MENUS[xmlid][0] in ("sale.menu_sale_config", "sale.menu_sales_config", "tecbase.menu_sale_config_products")]
VARIANT_MENUS = [xmlid for xmlid in NEW_MENUS if xmlid.endswith("_product_variants")]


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
        self.assertEqual(self.env.ref("tecbase.menu_account_banks").parent_id, self.env.ref("account.menu_finance_configuration"))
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
        user = new_test_user(self.env, login="menu_no_variants", groups="base.group_user,sales_team.group_sale_salesman,purchase.group_purchase_user,point_of_sale.group_pos_user,stock.group_stock_user")
        self.env.ref("base.group_user").implied_ids -= self.env.ref("product.group_product_variant")
        user.group_ids -= self.env.ref("product.group_product_variant")
        self.assertNotIn(self.env.ref("product.group_product_variant"), user.all_group_ids)
        for xmlid in VARIANT_MENUS:
            with self.subTest(xmlid):
                self.assertFalse(visible(self.env, user, xmlid))
        user.group_ids += self.env.ref("product.group_product_variant")
        for xmlid in VARIANT_MENUS:
            with self.subTest(xmlid):
                self.assertTrue(visible(self.env, user, xmlid))

    def test_sales_off_hides_new_menus(self):
        # Failure path: with Sales switched off (run 5), no new Sales menu shows (their root is inactive).
        admin = self.env.ref("base.user_admin")
        switch(self.env(user=admin), tecbase_app_sale=False)
        menus = self.env["ir.ui.menu"].with_user(admin).load_menus(False)
        for xmlid in [x for x in NEW_MENUS if x.startswith("tecbase.menu_sale_")] + ["tecbase.menu_sale_to_invoice"]:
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

    def test_wave_transfers_shows_only_waves(self):
        # Run 7 D6: the action's domain lists a wave and no plain batch; a record made there is a wave.
        Batch = self.env["stock.picking.batch"]
        wave, batch = Batch.create([{"is_wave": True}, {"is_wave": False}])
        action = self.env["ir.actions.act_window"]._for_xml_id("tecbase.action_wave_transfers")
        self.assertEqual(action["res_model"], "stock.picking.batch")
        listed = Batch.search(literal_eval(action["domain"]))
        self.assertIn(wave, listed)
        self.assertNotIn(batch, listed)
        self.assertTrue(Batch.with_context(literal_eval(action["context"])).create({}).is_wave)

    def test_developer_menus_for_managers(self):
        # Run 7 D6: without developer mode, for managers only; so are Points of Sale and Reordering Rules.
        cases = [
            ("point_of_sale.group_pos_user", "point_of_sale.group_pos_manager", ["point_of_sale.menu_action_tax_form_open", "tecbase.menu_pos_points_of_sale"]),
            ("stock.group_stock_user", "stock.group_stock_manager", [*STOCK_MANAGER_MENUS, "tecbase.menu_stock_reordering_rules"]),
        ]
        for i, (user_group, manager_group, xmlids) in enumerate(cases):
            user = new_test_user(self.env, login=f"dev_menu_user_{i}", groups=f"base.group_user,{user_group}")
            manager = new_test_user(self.env, login=f"dev_menu_manager_{i}", groups=f"base.group_user,{manager_group}")
            for xmlid in xmlids:
                with self.subTest(xmlid):
                    self.assertTrue(visible(self.env, manager, xmlid))
                    self.assertFalse(visible(self.env, user, xmlid))

    def test_run_scheduler_stays_in_developer_mode(self):
        # Run 7 D6, failure path: a click on the menu runs the scheduler.
        manager = new_test_user(self.env, login="scheduler_manager", groups="base.group_user,stock.group_stock_manager,base.group_system")
        for user in (manager, self.env.ref("base.user_admin")):
            menus = self.env["ir.ui.menu"].with_user(user).load_menus(False)
            self.assertIn(self.env.ref("stock.menu_stock_procurement").id, menus)
            self.assertNotIn(self.env.ref("stock.menu_procurement_compute").id, menus)

    def test_wave_transfers_need_the_setting(self):
        # Run 7 D6, failure path: without the Batch, Wave & Cluster Transfers setting's group, no Wave Transfers menu.
        group = self.env.ref("stock.group_stock_picking_batch")
        self.env.ref("base.group_user").implied_ids -= group
        user = new_test_user(self.env, login="menu_no_waves", groups="base.group_user,stock.group_stock_manager")
        self.assertNotIn(group, user.all_group_ids)
        self.assertFalse(visible(self.env, user, "tecbase.menu_stock_wave_transfers"))
        user.group_ids += group
        self.assertTrue(visible(self.env, user, "tecbase.menu_stock_wave_transfers"))

    def test_pos_off_hides_new_menus(self):
        # Run 7 D6, failure path: with Point of Sale switched off (run 5), none of its new or shown menus shows.
        admin = self.env.ref("base.user_admin")
        xmlids = ["tecbase.menu_pos_product_variants", "tecbase.menu_pos_points_of_sale", "point_of_sale.menu_action_tax_form_open"]
        admin.group_ids += self.env.ref("product.group_product_variant")
        menus = self.env["ir.ui.menu"].with_user(admin).load_menus(False)
        self.assertLessEqual({self.env.ref(x).id for x in xmlids}, set(menus))
        switch(self.env(user=admin), tecbase_app_point_of_sale=False)
        menus = self.env["ir.ui.menu"].with_user(admin).load_menus(False)
        for xmlid in xmlids:
            with self.subTest(xmlid):
                self.assertNotIn(self.env.ref(xmlid).id, menus)


@tagged("post_install", "-at_install")
class TestInvoicingRights(TransactionCase):
    """Run 8 D7, D15: the Invoicing role "Administrator" sees the Dashboard, Accounting and Review, and no one's expenses; the role "Invoicing" stays as it is."""

    MENUS = ("account.menu_board_journal_1", "account.menu_finance_entries", "account.account_audit_menu")  # Dashboard, Accounting, Review
    # D14: Odoo's developer mode menus that the administrator sees.
    SHOWN = ("account.menu_action_tax_group", "account.menu_action_incoterm_open", "account_edi_proxy_client.menu_account_proxy_client_user")

    def test_administrator(self):
        manager = new_test_user(self.env, login="invoicing_manager", groups="base.group_user,account.group_account_manager")
        for user in (manager, self.env.ref("base.user_admin")):
            for xmlid in (*self.MENUS, *self.SHOWN, "tecbase.menu_account_bank_accounts"):
                with self.subTest(xmlid, user=user.login):
                    self.assertTrue(visible(self.env, user, xmlid))
            self.assertFalse(visible(self.env, user, "account.menu_action_secure_entries"))  # D14: it locks entries for good
        self.env["account.journal"].with_user(manager).get_account_dashboard_kpis()  # no AccessError
        self.assertEqual(len(self.env["account.journal"].with_user(manager).tecbase_figures([])), 4)

    def test_administrator_posts_an_entry(self):
        # D15: with the buttons on the screen, "New entry" on the general journal's card and "Post" on the entry.
        env = self.env(user=new_test_user(self.env, login="invoicing_manager", groups="base.group_user,account.group_account_manager"))
        board = etree.fromstring(env["account.journal"].get_view(self.env.ref("account.account_journal_dashboard_kanban_view").id)["arch"])
        self.assertTrue(board.xpath("//button[@id='new_misc_entry_button']"))
        form = etree.fromstring(env["account.move"].get_view(self.env.ref("account.view_move_form").id)["arch"])
        self.assertTrue(form.xpath("//header//button[@name='action_post'][@string='Post']"))
        journal = env["account.journal"].search([("type", "=", "general")], limit=1)
        one, two = env["account.account"].search([("account_type", "in", ("expense", "income"))], limit=2)
        entry = env["account.move"].create({"move_type": "entry", "journal_id": journal.id, "line_ids": [
            Command.create({"name": "x", "account_id": one.id, "debit": 10}), Command.create({"name": "x", "account_id": two.id, "credit": 10})]})
        entry.action_post()
        self.assertEqual(entry.state, "posted")

    def test_edi_user_without_its_key(self):
        # D14, failure path: no key and no token of an EDI user on the screen, also for an admin.
        env = self.env(user=self.env.ref("base.user_admin"))
        for view_type in ("list", "form"):
            with self.subTest(view_type):
                arch = etree.fromstring(env["account_edi_proxy_client.user"].get_view(self.env.ref("account_edi_proxy_client.view_tree_account_edi_proxy_client_user" if view_type == "list" else "account_edi_proxy_client.view_form_account_edi_proxy_client_user").id)["arch"])
                self.assertTrue(arch.xpath("//field[@name='edi_identification']"))
                self.assertEqual(arch.xpath("//field[@name='private_key_id' or @name='refresh_token']/@name"), [])

    def test_administrator_after_update(self):
        # A database from before run 8: the update sets the rights too.
        manager = self.env.ref("account.group_account_manager")
        rights = self.env.ref("account.group_account_basic") + self.env.ref("account.group_account_readonly")
        manager.implied_ids -= rights
        user = new_test_user(self.env, login="invoicing_manager", groups="base.group_user,account.group_account_manager")
        self.assertFalse(rights & user.all_group_ids)
        convert_file(self.env, "tecbase", "data/tecbase_data.xml", {}, mode="update")
        for xmlid in self.MENUS:
            with self.subTest(xmlid):
                self.assertTrue(visible(self.env, user, xmlid))

    def test_invoicing_only(self):
        # Failure path: none of the menus, and the Dashboard's data refuses the user.
        user = new_test_user(self.env, login="invoicing_user", groups="base.group_user,account.group_account_invoice")
        self.assertTrue(visible(self.env, user, "account.menu_action_move_out_invoice_type"))
        for xmlid in (*self.MENUS, *self.SHOWN, "account.menu_action_secure_entries", "tecbase.menu_account_employee_expenses", "tecbase.menu_account_bank_accounts"):
            with self.subTest(xmlid):
                self.assertFalse(visible(self.env, user, xmlid))
        with self.assertRaises(AccessError):
            self.env["account.journal"].with_user(user).get_account_dashboard_kpis()

    def test_no_odoo_in_the_texts(self):
        # The help of an empty screen of Invoicing, and the notes of an invoice or a bill.
        menus = self.env["ir.ui.menu"].with_context(**{"ir.ui.menu.full_list": True}).search([("id", "child_of", self.env.ref("account.menu_finance").id)])
        helps = {menu.complete_name: menu.action.help for menu in menus if menu.action and menu.action._name == "ir.actions.act_window"}
        self.assertEqual([name for name, text in helps.items() if "Odoo" in (text or "")], [])
        self.assertNotIn("by Odoo", self.env["account.move"].get_view(view_type="form")["arch"])


@tagged("post_install", "-at_install")
class TestEdiUsers(HttpCase):
    def test_export(self):
        # Run 8 F28: the export's list of fields has no key and no token, also for a Settings admin.
        self.authenticate("admin", "admin")
        found = {field["id"] for field in self.make_jsonrpc_request("/web/export/get_fields", {"model": "account_edi_proxy_client.user", "domain": []})}
        self.assertIn("edi_identification", found)
        self.assertFalse(found & {"private_key_id", "refresh_token"})

    def test_name(self):
        # Run 8 F29: the title of its form.
        key = self.env["certificate.key"].sudo()._generate_rsa_private_key(self.env.company)
        user = self.env["account_edi_proxy_client.user"].create({"id_client": "name-client", "edi_identification": "C20830570210", "private_key_id": key.id, "proxy_type": "l10n_my_edi", "edi_mode": "demo"})
        self.assertEqual(user.display_name, "C20830570210")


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
class TestDigestName(TransactionCase):
    def test_after_update(self):
        # Run 8 T-8: an update takes Odoo's name out of the digest, and keeps a name that the Business gave.
        digest = self.env.ref("digest.digest_digest_default")
        self.assertEqual(digest.name, "Your Periodic Digest")
        for name, after in (("Your Odoo Periodic Digest", "Your Periodic Digest"), ("Weekly figures", "Weekly figures")):
            with self.subTest(name):
                digest.name = name
                convert_file(self.env, "tecbase", "views/odoo_texts.xml", {}, mode="update")
                self.assertEqual(digest.name, after)


@tagged("post_install", "-at_install")
class TestOrdersToInvoiceTour(HttpCase):
    def test_orders_to_invoice(self):
        self.start_tour("/odoo", "tecbase_orders_to_invoice", login="admin")
