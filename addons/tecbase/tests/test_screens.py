import json
from datetime import date, datetime, timedelta
from unittest.mock import patch

from lxml import etree

from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tests.common import ChromeBrowser
from odoo.tools import file_open
from odoo.tools.safe_eval import safe_eval

from odoo.addons.tecbase_kitchen.tests.common import KitchenSync


def on_each_page(script):
    """A patch for a tour: the browser runs this script before each page's own."""
    navigate_to = ChromeBrowser.navigate_to

    def with_script(browser, url, wait_stop=False):
        browser._websocket_request("Page.addScriptToEvaluateOnNewDocument", params={"source": script})
        return navigate_to(browser, url, wait_stop)

    return patch.object(ChromeBrowser, "navigate_to", with_script)


def appearance(mode):
    """The user menu's Appearance choice, kept in this browser (tecbase_theme appearance.js): a cookie alone is written back to
    the System choice on load (run 5, D19)."""
    return on_each_page(f"localStorage.setItem('tecbase.appearance', '{mode}')")


# Run 8a D9: the text of the New button on the screen of a menu, from the prototype's screens (the run's facts-8a.md). Every other screen: "New".
NEW_BUTTONS = {
    "crm.menu_crm_opportunities": "New opportunity",
    "crm.crm_lead_menu_my_activities": "New opportunity",  # not the prototype's "New activity": Odoo's button makes an opportunity
    "crm.sales_team_menu_team_pipeline": "New team",
    "crm.res_partner_menu_customer": "New customer",
    "crm.crm_menu_leads": "New lead",
    "crm.crm_menu_forecast": "New opportunity",
    "crm.crm_team_config": "New team",
    "crm.crm_team_member_config": "New member",
    "crm.crm_team_menu_config_activity_types": "New activity type",
    "crm.mail_activity_plan_menu_config_lead": "New plan",
    "crm.crm_recurring_plan_menu_config": "New plan",
    "crm.menu_crm_lead_stage_act": "New stage",
    "crm.menu_crm_lead_categ": "New tag",
    "crm.menu_crm_lost_reason": "New reason",
    "sale.menu_service_material": "New line",
    "sale.res_partner_menu": "New customer",
    "sale.menu_product_template_action": "New product",
    "sale.menu_product_attribute_action": "New attribute",
    "sale.menu_product_pricelist_main": "New pricelist",
    "tecbase.menu_sale_product_variants": "New variant",
    "sale_loyalty.menu_discount_loyalty_type_config": "New programme",
    "sale_loyalty.menu_gift_ewallet_type_config": "New programme",
    "sale.sales_team_config": "New team",
    "delivery.sale_menu_action_delivery_carrier_form": "New method",
    "sale_management.sale_order_template_menu": "New template",
    "sale_pdf_quote_builder.sale_menu_quotation_document_action": "New page",
    "tecbase.menu_sale_order_tags": "New tag",
    "tecbase.menu_sale_payment_terms": "New payment term",
    "tecbase.menu_sale_product_categories": "New category",
    "tecbase.menu_sale_product_tags": "New tag",
    "tecbase.menu_sale_uom": "New unit",
    "purchase.menu_purchase_rfq": "New request",
    "purchase_requisition.menu_purchase_requisition_pro_mgt": "New agreement",
    "purchase.menu_procurement_partner_contact_form": "New product",
    "tecbase.menu_purchase_product_variants": "New variant",
    "purchase.menu_product_pricelist_action2_purchase": "New vendor price",
    "purchase.menu_product_attribute_action": "New attribute",
    "purchase.menu_product_category_config_purchase": "New category",
    "purchase.menu_purchase_uom_form_action": "New unit",
    "l10n_my_edi_pos.menu_consolidated_invoices": "New consolidated invoice",
    "point_of_sale.menu_pos_products": "New product",
    "point_of_sale.menu_product_combo": "New combo",
    "point_of_sale.pos_config_menu_action_product_pricelist": "New pricelist",
    "tecbase.menu_pos_product_variants": "New variant",
    "pos_loyalty.menu_discount_loyalty_type_config": "New programme",
    "pos_loyalty.menu_gift_ewallet_type_config": "New programme",
    "point_of_sale.menu_pos_payment_method": "New method",
    "point_of_sale.menu_pos_preset": "New preset",
    "point_of_sale.menu_pos_printers": "New printer",
    "point_of_sale.menu_pos_bill": "New value",
    "pos_restaurant.menu_restaurant_floor_all": "New floor",
    "point_of_sale.menu_pos_note_model": "New note",
    "tecbase.menu_pos_points_of_sale": "New point of sale",
    "point_of_sale.menu_products_pos_category": "New category",
    "point_of_sale.pos_menu_products_attribute_action": "New attribute",
    "point_of_sale.pos_menu_products_tag_action": "New tag",
    "pos_restaurant.menu_pos_course": "New course",
    "tecbase_kitchen.menu_stations": "New station",
    "point_of_sale.menu_action_tax_form_open": "New tax",
    "stock.int_picking": "New transfer",
    "stock.stock_picking_batch_menu": "New batch",
    "tecbase.menu_stock_wave_transfers": "New wave",
    "stock.menu_action_inventory_tree": "New count",
    "stock.menu_stock_scrap": "New scrap",
    "stock_landed_costs.menu_stock_landed_cost": "New landed cost",
    "stock.menu_product_variant_config_stock": "New product",
    "stock.menu_action_production_lot_form": "New lot/serial",
    "stock.menu_package": "New package",
    "tecbase.menu_stock_product_variants": "New variant",
    "sale_stock.menu_stock_picking_return_report": "New return",
    "stock.menu_action_warehouse_form": "New warehouse",
    "stock.menu_pickingtype": "New operation type",
    "stock.menu_action_location_form": "New location",
    "stock.menu_routes_config": "New route",
    "stock.menu_action_rules_form": "New rule",
    "stock.menu_storage_categoty_config": "New category",
    "stock.menu_putaway": "New rule",
    "stock.menu_product_category_config_stock": "New category",
    "stock.menu_attribute_action": "New attribute",
    "stock.menu_stock_uom_form_action": "New unit",
    "stock.menu_wms_barcode_nomenclature_all": "New nomenclature",
    "tecbase.menu_stock_reordering_rules": "New rule",
    "stock_delivery.menu_action_delivery_carrier_form": "New method",
    "stock.menu_packaging_types": "New package type",
    "stock_delivery.menu_delivery_zip_prefix": "New prefix",
    "stock_delivery.manage_printers_action": "New printer",
    "sale_crm.sale_order_menu_quotations_crm": "New quotation",
    "sale.menu_sale_quotations": "New quotation",
    "sale.menu_sale_order": "New quotation",
    "purchase.menu_purchase_form_action": "New purchase order",
    "purchase.menu_procurement_management_supplier_name": "New vendor",
    "point_of_sale.menu_point_of_sale_customer": "New customer",
    "stock.in_picking": "New receipt",
    "stock.out_picking": "New delivery",
    "contacts.menu_partner_category_form": "New tag",
    "account.menu_account_customer": "New customer",
    "account.menu_account_supplier": "New vendor",
    "account.menu_action_move_out_invoice_type": "New invoice",
    "account.menu_action_move_out_refund_type": "New credit note",
    "account.menu_action_move_in_invoice_type": "New bill",
    "tecbase.menu_account_employee_expenses": "New expense",
    "tecbase.menu_account_bank_accounts": "New bank account",
    "account.menu_action_account_payments_receivable": "New payment",
    "account.menu_action_account_payments_payable": "New payment",
    "account.product_product_menu_sellable": "New product",
    "account.product_product_menu_purchasable": "New product",
    "account.menu_action_move_in_refund_type": "New refund",
    "account.menu_action_move_journal_line_form": "New entry",
    "account.menu_action_account_form": "New account",
    "account.menu_action_tax_form": "New tax",
    "account.menu_action_account_journal_form": "New journal",
    "account.menu_action_account_fiscal_position_form": "New fiscal position",
    "account.menu_action_payment_term_form": "New payment term",
    "account.menu_action_rounding_form_view": "New rounding",
    "account.account_analytic_plan_menu": "New plan",
    "account.account_analytic_def_account": "New analytic account",
    "account.menu_analytic__distribution_model": "New model",
    "account.menu_action_account_journal_group_list": "New ledger",
    "account.menu_action_tax_group": "New tax group",
    "account.menu_action_incoterm_open": "New incoterm",
    "account.menu_product_product_categories": "New category",
    "hr_expense.menu_hr_expense_my_expenses_all": "New expense",
    "hr_expense.menu_hr_product": "New category",
    "account.menu_board_journal_1": "New journal",
    "base.menu_action_res_users": "New user",
    "base.menu_action_res_groups": "New group",
    "base.menu_action_res_company_form": "New company",
    "contacts.res_partner_menu_contacts": "Add contact",
    "contacts.res_partner_industry_menu": "New industry",
    "contacts.menu_country_state_partner": "New state",
    "contacts.menu_res_city": "New city",
    "contacts.menu_country_group": "New country group",
}

# Screens of the prototype with a New button in which Odoo lets no one create: the consolidated invoices (they have
# "Consolidate Orders"), the report of the returns, the EDI users (run 8 D14). The managers' lists of expenses: an expense is made in My Expenses, as in the prototype (run 8 F9).
NO_NEW_BUTTON = ("l10n_my_edi_pos.menu_consolidated_invoices", "sale_stock.menu_stock_picking_return_report",
                 "account_edi_proxy_client.menu_account_proxy_client_user", "tecbase.menu_expenses_to_approve", "tecbase.menu_expenses_to_post", "tecbase.menu_expenses_to_pay", "tecbase.menu_expenses_all")
# On a phone Odoo opens the teams as a board, in which it lets no one create (sales_team, create="0"); the list at 1440 has the button.
NO_NEW_BUTTON_390 = ("crm.crm_team_config", "sale.sales_team_config", "crm.sales_team_menu_team_pipeline")  # run 8b T-9: CRM's Teams open the list first

# Run 8b D4: the menus that open as a Dashboard view, with (figure cards, panels).
DASHBOARDS = {
    "sale.menu_reporting_sales": (4, 3), "sale.menu_reporting_salespeople": (0, 2), "sale.menu_reporting_product": (0, 2), "sale.menu_reporting_customer": (0, 2),
    "crm.crm_opportunity_report_menu": (4, 3), "crm.crm_opportunity_report_menu_lead": (3, 2), "crm.crm_activity_report_menu": (3, 2),
    "purchase.purchase_report": (4, 3), "tecbase.menu_purchase_vendor_performance": (0, 1), "stock.stock_move_menu": (3, 2),
    "point_of_sale.menu_report_pos_order_all": (3, 3), "tecbase.menu_pos_register": (4, 2),
    "account.menu_action_account_invoice_report_all": (4, 3), "account.menu_action_account_cashflow_analysis": (0, 1), "account.menu_action_analytic_reporting": (0, 1),
    "hr_expense.menu_hr_expense_all_expenses": (3, 2),
    "stock.menu_product_stock": (0, 1), "stock.menu_valuation": (0, 1), "stock.stock_move_line_menu": (0, 1),  # run 8b D8: the stock page
    "point_of_sale.menu_report_daily_details": (0, 1),  # run 8b D7: the Session Report
}

# Run 8b D9: the menus whose list has the Effect column (facts-8b.md 1.7 and 2.4).
EFFECT = ("sale_crm.sale_order_menu_quotations_crm", "sale.menu_sale_quotations", "sale.menu_sale_order", "purchase.menu_purchase_form_action", "stock.in_picking", "stock.out_picking",
          "account.menu_action_move_out_invoice_type", "account.menu_action_move_out_refund_type", "account.menu_action_move_in_invoice_type")

# Run 8b D6: the menus whose list ends with "+ Add a line", as the prototype's (facts-8b.md 1.1: 49; 2.2: 17; and the Product Variants of Purchase,
# Point of Sale and Inventory, which are the prototype's sales/variants and Odoo's same action as in Sales).
ADD_LINE = (
    "crm.crm_team_menu_config_activity_types", "crm.mail_activity_plan_menu_config_lead", "crm.crm_recurring_plan_menu_config", "crm.menu_crm_lead_stage_act",
    "crm.menu_crm_lead_categ",
    "sale.menu_product_template_action", "sale.menu_product_attribute_action", "tecbase.menu_sale_product_variants", "delivery.sale_menu_action_delivery_carrier_form",
    "sale_management.sale_order_template_menu", "sale_pdf_quote_builder.sale_menu_quotation_document_action", "tecbase.menu_sale_order_tags", "tecbase.menu_sale_payment_terms",
    "tecbase.menu_sale_product_categories", "tecbase.menu_sale_product_tags", "tecbase.menu_sale_uom",
    "tecbase.menu_purchase_product_variants", "tecbase.menu_pos_product_variants", "tecbase.menu_stock_product_variants",
    "purchase.menu_procurement_partner_contact_form", "purchase.menu_product_attribute_action", "purchase.menu_product_category_config_purchase", "purchase.menu_purchase_uom_form_action",
    "point_of_sale.menu_product_combo", "point_of_sale.menu_pos_payment_method", "point_of_sale.menu_pos_preset", "point_of_sale.menu_pos_printers", "point_of_sale.menu_pos_bill",
    "pos_restaurant.menu_restaurant_floor_all", "point_of_sale.menu_pos_note_model", "point_of_sale.menu_products_pos_category", "point_of_sale.pos_menu_products_attribute_action",
    "point_of_sale.pos_menu_products_tag_action", "pos_restaurant.menu_pos_course", "point_of_sale.menu_action_tax_form_open",
    "stock.menu_package", "stock.menu_action_warehouse_form", "stock.menu_pickingtype", "stock.menu_action_location_form", "stock.menu_routes_config", "stock.menu_action_rules_form",
    "stock.menu_storage_categoty_config", "stock.menu_putaway", "stock.menu_product_category_config_stock", "stock.menu_attribute_action", "stock.menu_stock_uom_form_action",
    "stock.menu_wms_barcode_nomenclature_all", "tecbase.menu_stock_reordering_rules", "stock_delivery.menu_action_delivery_carrier_form", "stock.menu_packaging_types",
    "stock_delivery.menu_delivery_zip_prefix", "stock_delivery.manage_printers_action",
    "account.product_product_menu_sellable", "account.product_product_menu_purchasable", "account.menu_action_account_form", "account.menu_action_tax_form",
    "account.menu_action_account_journal_form", "account.menu_action_currency_form", "account.menu_action_account_fiscal_position_form", "account.menu_action_account_journal_group_list",
    "account.menu_action_tax_group", "account.menu_action_rounding_form_view", "account.menu_action_payment_term_form", "account.menu_action_incoterm_open",
    "account.menu_product_product_categories", "account.menu_analytic__distribution_model", "account.account_analytic_def_account", "account.account_analytic_plan_menu",
    "hr_expense.menu_hr_product",
)


class ScreenTour:
    """The screen tour of one app (run 6, D4): every menu under app_root, in Light and in Dark (the color_scheme cookie).

    A subclass with HttpCase names the app and the browser size; the tour is tours/screens_tour.js.
    """

    app_root = None
    records = ()  # (name, record) pairs whose full-page form the tour checks too, set in setUp; a third item: a selector that must show first (run 9 T-5)
    dialogs = ()  # (name, record, button): a dialog that the button of the record's form opens, set in setUp
    stops = ()  # (menu, click, chosen): a choice on the menu's screen that has its own look, on a wide screen
    reports = ()  # (name, client action, record): a record's report that is no view (stock's forecast), set in setUp; a fourth item as in records
    only = ()  # menus: the tour opens these alone, and no record, set by a class that checks widths at one more size
    forms = {}  # model: the form of its menu, where Odoo's default form is a short one
    debug = False  # developer mode, for menus and fields that Odoo shows only there
    measures = ()  # menus: the Measures menu of their pivot is opened, at each size (run 8 F47)
    edited = ()  # names in records: a line of it with the widest quantity, 400,000.00, is opened for edit (run 8a F45)
    allow_inherited_tests_method = True  # Odoo's loader runs only a class's own test methods without it

    def screen_menus(self):
        """The menus under the app's root that open a screen, as admin sees them: [{"id", "name": "CRM / Leads"}]."""
        menus = self.env["ir.ui.menu"].with_user(self.env.ref("base.user_admin")).load_menus(False)
        found = []

        def walk(menu_id, path):
            menu = menus[menu_id]
            path = [*path, menu["name"]]
            if menu["action_id"] and menu_id != root:
                found.append({"id": menu_id, "name": " / ".join(path)})
            for child in menu["children"]:
                walk(child, path)

        root = self.env.ref(self.app_root).id
        walk(root, [])
        if self.only:
            found = [menu for menu in found if menu["id"] in [self.env.ref(xmlid).id for xmlid in self.only]]
        buttons = {self.env.ref(xmlid).id: text for xmlid, text in NEW_BUTTONS.items()}
        without = [self.env.ref(xmlid).id for xmlid in NO_NEW_BUTTON + (NO_NEW_BUTTON_390 if self.browser_size == "390x844" else ())]
        measures = [self.env.ref(xmlid).id for xmlid in self.measures]
        add_lines = [self.env.ref(xmlid).id for xmlid in ADD_LINE]
        effects = [self.env.ref(xmlid).id for xmlid in EFFECT]
        dashboards = {self.env.ref(xmlid).id: {"cards": cards, "panels": panels} for xmlid, (cards, panels) in DASHBOARDS.items()}
        for menu in found:
            menu["measures"] = menu["id"] in measures
            menu["addLine"] = menu["id"] in add_lines
            menu["effect"] = menu["id"] in effects
            menu["dashboard"] = dashboards.get(menu["id"])
            menu["button"] = None if menu["id"] in without else buttons.get(menu["id"], "New")
            if menu["id"] == self.env.ref("tecbase.menu_pos_register").id:
                menu["title"] = "Dashboard"  # with more than one till
        if self.browser_size == "1440x900":  # the phone has no side panel and no tick boxes
            for xmlid, click, chosen in self.stops:
                next(menu for menu in found if menu["id"] == self.env.ref(xmlid).id).update(click=click, chosen=chosen)
        return found

    def screen_tax(self, name, use):
        """A 10 % tax with its own tax group, so that a test names its tax group and does not depend on the chart's."""
        group = self.env["account.tax.group"].create({"name": "Screen Taxes"})
        return self.env["account.tax"].create({"name": name, "amount": 10, "type_tax_use": use, "tax_group_id": group.id})

    def screen_tour(self, mode):
        menus = self.screen_menus()
        self.assertTrue(menus)
        records = [{"name": name, "model": record._name, "id": record.id, "edit": name in self.edited, "view": self.env.ref(self.forms[record._name]).id if record._name in self.forms else False,
                    "shows": shows[0] if shows else None} for name, record, *shows in self.records if not self.only]
        dialogs = [{"name": name, "model": record._name, "id": record.id, "button": button} for name, record, button in self.dialogs]
        reports = [{"name": name, "action": self.env.ref(action).id, "model": record._name, "id": record.id, "shows": shows[0] if shows else None} for name, action, record, *shows in self.reports]
        self.start_screens({"mode": mode, "menus": menus, "records": records, "dialogs": dialogs, "reports": reports})

    def start_screens(self, screen):
        mode = screen["mode"]
        with appearance(mode):
            self.start_tour("/odoo?debug=1" if self.debug else "/odoo", "tecbase_screens", login="admin", cookies={"color_scheme": mode}, timeout=60 + 15 * sum(len(part) for part in screen.values() if isinstance(part, list)),
                            code=f"window.tecbaseScreen = {json.dumps(screen)}; odoo.startTour('tecbase_screens', {{stepDelay: 0, debug: false}})")

    def test_light(self):
        self.screen_tour("light")

    def test_dark(self):
        self.screen_tour("dark")


class ListWidths:
    """The measurement of every list of one app (run 8 T-2), with the records of its screen tour: TestXLists(ListWidths, XScreens, HttpCase).
    Its menus are the app's own, so a new menu is measured by itself; a list with no row fails, so its records come with it."""

    test_light = test_dark = None  # the widths are the same in Dark
    whole = False  # run 8b T-13 (D10): no list passes the screen's side at 1440 (CRM, Sales, Purchase, Point of Sale, Inventory)

    def more_companies(self):
        """The company column is on, as for a user with more than one company, with a long name."""
        self.env.company.name = "Screen Company (Kuala Lumpur)"
        self.env.ref("base.user_admin").company_ids += self.env["res.company"].create({"name": "Screen Company"})

    def long_customer(self):
        """Customers with long names and types, as the demo's (run 8b review F5, fix round 4 F28): the customers lists of CRM and Sales show them whole."""
        Tag = self.env["res.partner.category"]
        tags = Tag.create({"name": "Desk Manufacturers", "parent_id": Tag.create({"name": "Vendor"}).id}) + Tag.create([{"name": "Office Supplies"}, {"name": "Prospects"}])
        acme = self.env["res.partner"].create({"name": "Acme Corporation", "is_company": True, "customer_rank": 1, "category_id": tags.ids})  # "Vendor / Desk Manufacturers"
        self.env["res.partner"].create({"name": "Douglas Fletcher", "parent_id": acme.id, "customer_rank": 1})
        desk = self.env["product.product"].create({"name": "Screen Desk"})  # Sales this year above a million, "RM 1,250,000.50": whole in Odoo's width (fix round 7, F32)
        self.env["sale.order"].create({"partner_id": acme.id, "order_line": [(0, 0, {"product_id": desk.id, "price_unit": 1250000.5, "tax_ids": False})]}).action_confirm()
        company = self.env["res.partner"].create({"name": "My Company (San Francisco)", "is_company": True, "customer_rank": 1, "category_id": [(0, 0, {"name": "Consulting Services"})]})
        salesperson = self.env["res.users"].create({"name": "Mitchell Admin", "login": "screen_salesperson"})  # the demo's longest salesperson (fix round 5, F29)
        self.env["res.partner"].create({"name": "Dwayne Newman", "parent_id": company.id, "customer_rank": 1, "user_id": salesperson.id})

    def measure_lists(self, size):
        self.browser_size = size
        edited = [{"name": name, "model": record._name, "id": record.id, "edit": True} for name, record, *_shows in self.records if name in self.edited]
        self.start_screens({"mode": "light", "lists": self.screen_menus(), "records": edited, "whole": self.whole and size == "1440x900"})

    def test_1440(self):
        self.measure_lists("1440x900")

    def test_1366(self):
        self.measure_lists("1366x768")


class CrmScreens(ScreenTour):
    app_root = "crm.crm_menu_root"

    def setUp(self):
        super().setUp()
        # The tours make their own records: a lead, and an opportunity with a tag, stars, revenue and a late activity.
        admin = self.env.ref("base.user_admin")
        # The Leads and Recurring Plans menus show only with their settings on (Odoo's menu groups).
        admin.group_ids += self.env.ref("crm.group_use_lead") + self.env.ref("crm.group_use_recurring_revenues")
        customer = self.env["res.partner"].create({"name": "Screen Customer", "email": "screen@example.com"})
        Lead = self.env["crm.lead"]
        Lead.create({"name": "Screen Lead", "type": "lead", "partner_id": customer.id, "user_id": admin.id})
        opportunity = Lead.create({
            "name": "Screen Opportunity", "type": "opportunity", "partner_id": customer.id, "user_id": admin.id,
            "priority": "2", "expected_revenue": 12500, "tag_ids": [(0, 0, {"name": "Screen Tag"})],
        })
        self.records = [("CRM / an opportunity", opportunity)]
        self.dialogs = [("CRM / Mark Lost", opportunity, f"[name='{self.env.ref('crm.crm_lead_lost_action').id}']")]
        opportunity.activity_schedule("mail.mail_activity_data_todo", date_deadline=date.today() - timedelta(days=2), user_id=admin.id)


@tagged("post_install", "-at_install")
class TestCrmScreens1440(CrmScreens, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestCrmLists(ListWidths, CrmScreens, HttpCase):
    whole = True

    def setUp(self):
        super().setUp()
        self.long_customer()
        opportunity = self.records[0][1]
        opportunity.expected_revenue = 1250000.5
        opportunity.message_post(body="Screen Call", mail_activity_type_id=self.env.ref("mail.mail_activity_data_call").id)  # a done activity
        self.env["sale.order"].create({"partner_id": opportunity.partner_id.id, "opportunity_id": opportunity.id, "user_id": opportunity.user_id.id})
        self.env["mail.activity.plan"].create({"name": "Screen Plan", "res_model": "crm.lead"})


@tagged("post_install", "-at_install")
class TestCrmScreens390(CrmScreens, HttpCase):
    browser_size = "390x844"


class SalesScreens(ScreenTour):
    app_root = "sale.sale_menu_root"

    def setUp(self):
        super().setUp()
        admin = self.env.ref("base.user_admin")
        # Menus that show only with their Sales settings on: Product Variants (T-5), Pricelists, Units of Measure,
        # Services & Material.
        admin.group_ids += (self.env.ref("product.group_product_variant") + self.env.ref("product.group_product_pricelist")
                            + self.env.ref("uom.group_uom") + self.env.ref("sale.group_services_and_material"))
        customer = self.env["res.partner"].create({"name": "Screen Customer", "email": "screen@example.com"})
        tax = self.screen_tax("Screen Tax 10%", "sale")
        product = self.env["product.product"].create({"name": "Screen Desk", "list_price": 250, "taxes_id": [(6, 0, tax.ids)], "is_storable": True})  # an order's line shows the forecast's mark
        many = self.env["product.product"].create({"name": "Screen Bolts", "type": "service", "taxes_id": [(6, 0, tax.ids)]})  # a service: no forecast in the lists
        quotation = self.env["sale.order"].create({
            "partner_id": customer.id, "user_id": admin.id,
            "order_line": [(0, 0, {"product_id": product.id, "product_uom_qty": 2}),
                           (0, 0, {"product_id": product.id, "name": "Screen Desk with a long description, such as the sizes of its top and the colour of its legs"}),
                           (0, 0, {"product_id": product.id, "product_uom_qty": 10, "price_unit": 125000}),  # run 8a F40
                           (0, 0, {"product_id": many.id, "product_uom_qty": 400000, "price_unit": 0.5})],  # N20: the widest quantity
        })
        order = quotation.copy()
        self.env.cr.precommit.run()  # Odoo writes a tracked change at the commit: the history shows "Quotation → Sales Order"
        order.action_confirm()
        self.env.cr.precommit.run()
        contact = self.env["res.partner"].create({"name": "Screen Contact", "city": "San Francisco", "state_id": self.env.ref("base.state_us_5").id, "country_id": self.env.ref("base.us").id})
        invoice = self.env["account.move"].create({"move_type": "out_invoice", "partner_id": customer.id, "invoice_line_ids": [(0, 0, {"product_id": product.id, "quantity": 2}), (0, 0, {"product_id": product.id, "quantity": 10, "price_unit": 125000}),
                                                                                                                                   (0, 0, {"product_id": many.id, "quantity": 400000, "price_unit": 0.5})]})
        self.records = [("Sales / a quotation", quotation), ("Sales / a sales order", order), ("Sales / a product", product.product_tmpl_id), ("Sales / a customer", contact),
                        ("Sales / an invoice", invoice)]
        self.dialogs = [("Sales / Cancel Order", order, "[name=action_cancel]")]
        self.edited = ("Sales / a quotation", "Sales / a sales order", "Sales / an invoice")
        # Run 8a F46: the widest barcodes of the demo's products (13 and 14 digits) in Product Variants.
        product.barcode, many.barcode = "2300001000008", "30164785566333"


@tagged("post_install", "-at_install")
class TestSalesScreens1440(SalesScreens, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestSalesLists(ListWidths, SalesScreens, HttpCase):
    whole = True

    def setUp(self):
        super().setUp()
        self.long_customer()
        order = self.records[1][1]
        service = order.order_line.product_id.filtered(lambda product: product.type == "service")
        service.reinvoice_policy = "cost"
        self.env["account.analytic.line"].create({"name": "Screen Hours", "product_id": service.id, "order_id": order.id, "amount": -1250000.5, "unit_amount": 400000, "user_id": order.user_id.id})
        self.env.ref("base.group_user")._apply_group(self.env.ref("product.group_product_pricelist"))  # the setting, or the Settings page warns that it archives the pricelist
        self.env["product.pricelist"].create({"name": "Screen Pricelist"})
        self.env["loyalty.program"].create({"name": "Screen Points", "program_type": "loyalty"})
        self.env["sale.order.template"].create({"name": "Screen Template"})
        with file_open("sale_pdf_quote_builder/tests/files/test_plain.pdf", "rb") as page:
            self.env["quotation.document"].create({"name": "Screen Header.pdf", "document_type": "header", "raw": page.read()})
        self.env["crm.tag"].create({"name": "Screen Tag"})
        self.env["product.tag"].create({"name": "Screen Tag"})


@tagged("post_install", "-at_install")
class TestSalesScreens390(SalesScreens, HttpCase):
    browser_size = "390x844"


class PurchaseScreens(ScreenTour):
    app_root = "purchase.menu_purchase_root"
    stops = (("purchase.menu_purchase_rfq", "thead .o_list_record_selector input", ".o_data_row.table-info"),)  # every row

    def setUp(self):
        super().setUp()
        admin = self.env.ref("base.user_admin")
        # Menus that show only with their settings on: Product Variants (T-5), Units & Packagings.
        # The lists have their company column too, as in a Business with two companies (run 8a F35): the least room for a date.
        admin.group_ids += self.env.ref("product.group_product_variant") + self.env.ref("uom.group_uom") + self.env.ref("base.group_multi_company")
        vendor = self.env["res.partner"].create({"name": "Screen Vendor", "email": "vendor@example.com"})
        tax = self.screen_tax("Screen Purchase Tax 10%", "purchase")
        product = self.env["product.product"].create({"name": "Screen Chair", "standard_price": 80, "supplier_taxes_id": [(6, 0, tax.ids)]})
        many = self.env["product.product"].create({"name": "Screen Bolts", "is_storable": True, "supplier_taxes_id": [(6, 0, tax.ids)]})
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.env.company.id)], limit=1)
        self.env["stock.quant"]._update_available_quantity(many, warehouse.lot_stock_id, -400000)  # N21: oversold, the widest quantity of Product Variants
        rfq = self.env["purchase.order"].create({
            "partner_id": vendor.id, "user_id": admin.id,
            "order_line": [(0, 0, {"product_id": product.id, "product_qty": 3, "price_unit": 80}),
                           (0, 0, {"product_id": product.id, "product_qty": 10, "price_unit": 125000}),  # run 8a F40: an amount of a million
                           (0, 0, {"product_id": many.id, "product_qty": 400000, "price_unit": 0.5})],  # N20: the widest quantity
        })
        # The list's dates: the first is today's, this one is late; both have an activity.
        late = rfq.copy({"user_id": admin.id, "date_order": datetime.now() - timedelta(days=2)})
        for request, days in ((rfq, 0), (late, 2)):
            request.activity_schedule("mail.mail_activity_data_todo", date_deadline=date.today() - timedelta(days=days), user_id=admin.id)
        order = rfq.copy()
        order.button_confirm()
        # Run 8a F35: a date of last year shows its year too; the widest values must not be cut.
        admin.tz = "UTC"
        last_year = datetime(date.today().year - 1, 12, 28, 22, 45)
        admin.company_id.name = "Screen Company (San Francisco)"  # long texts beside the dates, as in a real list
        old = rfq.copy({"user_id": admin.id, "partner_id": self.env["res.partner"].create({"name": "Screen Vendor of Chairs and Tables"}).id, "origin": "Screen Source of last year"})
        old.button_confirm()
        old.write({"date_approve": last_year, "date_planned": last_year})
        self.env["product.product"].create({"name": "Screen Press", "list_price": 1250000.5, "standard_price": 1250000.5, "barcode": "2300001000008"})
        # Run 8a F43: the totals of Product Variants read 1,200,000.00 (-400,000 and 1,600,000 on hand).
        self.env["stock.quant"]._update_available_quantity(self.env["product.product"].create({"name": "Screen Pallets", "is_storable": True, "barcode": "30164785566333"}), warehouse.lot_stock_id, 1600000)
        self.records = [("Purchase / a request for quotation", rfq), ("Purchase / a purchase order", order)]
        self.edited = ("Purchase / a request for quotation", "Purchase / a purchase order")


@tagged("post_install", "-at_install")
class TestPurchaseScreens1440(PurchaseScreens, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestPurchaseLists(ListWidths, PurchaseScreens, HttpCase):
    whole = True

    def setUp(self):
        super().setUp()
        rfq = self.records[0][1]
        self.env["purchase.requisition"].create({"vendor_id": rfq.partner_id.id, "user_id": rfq.user_id.id, "date_end": date.today() + timedelta(days=400)})
        self.env["product.supplierinfo"].create({"partner_id": rfq.partner_id.id, "product_tmpl_id": rfq.order_line[0].product_id.product_tmpl_id.id, "min_qty": 400000, "price": 1250000.5,
                                                 "date_start": date.today(), "date_end": date.today() + timedelta(days=400)})


@tagged("post_install", "-at_install")
class TestPurchaseScreens390(PurchaseScreens, HttpCase):
    browser_size = "390x844"


class PosScreens(ScreenTour):
    """The Point of Sale back office (run 7, T-1): tills in each state of the dashboard's badges, a paid order, a session."""

    app_root = "point_of_sale.menu_point_root"

    def screen_till(self, name, days_open=0, **values):
        """An open till of admin; days_open 0 leaves it at the opening control."""
        Config = self.env["pos.config"]
        # Its own cash method: Odoo lets one till use a cash method.
        journal, methods = Config._create_journal_and_payment_methods(cash_journal_vals={"name": f"{name} Cash", "show_on_dashboard": False})
        config = Config.create({"name": name, "journal_id": journal.id, "payment_method_ids": methods, **values})
        config.with_user(self.env.ref("base.user_admin")).open_ui()
        session = config.current_session_id
        if days_open:
            session.set_opening_control(100, "")
            session.start_at = datetime.now() - timedelta(days=days_open)
        return session

    def setUp(self):
        super().setUp()
        admin = self.env.ref("base.user_admin")
        # Menus that show only with their settings on: Product Variants, Pricelists, Presets.
        admin.group_ids += (self.env.ref("product.group_product_variant") + self.env.ref("product.group_product_pricelist")
                            + self.env.ref("point_of_sale.group_pos_preset"))
        session = self.screen_till("Screen Shop", days_open=2)  # "To Close" in amber
        self.screen_till("Screen Van", days_open=5)  # "To Close" in red
        self.screen_till("Screen Kiosk")  # "Opening Control"
        # Run 8a F42, F44: a closed session shows "Closed & Posted" (the widest status); the till and the session have the names of the demo,
        # so that the columns have as little room as there.
        closed = self.screen_till("Restaurant")
        closed.write({"name": "Restaurant/00001OpenSession/0003", "state": "closed", "stop_at": datetime.now()})
        # Run 8b D7: a session closed the day before, the Session Report's other choice.
        closed.config_id.with_user(admin).open_ui()
        closed.config_id.current_session_id.write({"state": "closed", "stop_at": datetime.now() - timedelta(days=1)})
        product = self.env["product.product"].create({"name": "Screen Kopi", "list_price": 5, "available_in_pos": True, "taxes_id": False})
        order = self.env["pos.order"].create({
            "session_id": session.id, "company_id": session.company_id.id, "user_id": admin.id,
            "amount_total": 10, "amount_paid": 0, "amount_tax": 0, "amount_return": 0,
            "lines": [(0, 0, {"product_id": product.id, "qty": 2, "price_unit": 5, "price_subtotal": 10, "price_subtotal_incl": 10})],
        })
        payment = {"active_ids": order.ids, "active_id": order.id}
        cash = session.payment_method_ids.filtered(lambda method: method.type == "cash")
        self.env["pos.make.payment"].with_context(**payment).create({"payment_method_id": cash.id, "amount": 10}).check()
        self.assertEqual(order.state, "paid")
        # Run 9 T-5 (run 7 D10): a tracked change in the paid order's history. No field of a till order is tracked in these modules, so the
        # change is logged by Odoo's manual tracking (mail.track.mixin._track_add), as a module that tracks the order's customer would.
        order._track_add({order.id: {"partner_id": order.partner_id}})
        order.partner_id = self.env["res.partner"].create({"name": "Screen Walk-in"})
        self.env.cr.precommit.run()  # Odoo writes the tracking at the commit
        self.assertEqual([str(body) for body in order.message_ids.filtered(lambda message: message.message_type == "tracking").mapped("body")],
                         ["<div>None → <b>Screen Walk-in</b> <i>(Customer)</i>\n</div>"])
        self.records = [("Point of Sale / a paid order", order, ".o-mail-Chatter .o-mail-Message:contains(Screen Walk-in)"), ("Point of Sale / a session", session)]


@tagged("post_install", "-at_install")
class TestPosScreens1440(PosScreens, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestPosLists(ListWidths, PosScreens, HttpCase):
    whole = True

    def setUp(self):
        super().setUp()
        order, session = self.records[0][1], self.records[1][1]
        product = order.lines.product_id
        order.write({"amount_total": 1250000.5, "amount_paid": 1250000.5})
        order.payment_ids.amount = 1250000.5
        self.env["myinvois.document"].create({"company_id": session.company_id.id, "currency_id": session.currency_id.id, "journal_id": session.config_id.journal_id.id,
                                              "move_type": "out_invoice", "pos_config_id": session.config_id.id, "pos_order_ids": [(6, 0, order.ids)]})
        self.env["product.combo"].create({"name": "Screen Drinks", "combo_item_ids": [(0, 0, {"product_id": product.id, "extra_price": 1250000.5})]})
        self.env.ref("base.group_user")._apply_group(self.env.ref("product.group_product_pricelist"))  # the setting, or the Settings page warns that it archives the pricelist
        self.env["product.pricelist"].create({"name": "Screen Pricelist"})
        self.env["loyalty.program"].create({"name": "Screen Points", "program_type": "loyalty"})
        self.env["pos.printer"].create({"name": "Screen Printer", "printer_ip": "192.168.0.10"})
        self.env["restaurant.floor"].create({"name": "Screen Floor", "pos_config_ids": [(6, 0, session.config_id.ids)]})
        self.env["pos.category"].create({"name": "Screen Drinks"})
        self.env["product.tag"].create({"name": "Screen Tag"})
        self.env["pos.course"].create({"name": "Screen Starters"})


@tagged("post_install", "-at_install")
class TestPosScreens390(PosScreens, HttpCase):
    browser_size = "390x844"


@tagged("post_install", "-at_install")
class TestPosScreens1366(PosScreens, HttpCase):
    """The Sessions at the width where "Restaurant" had no room (run 8a F44)."""

    browser_size = "1366x768"
    only = ("point_of_sale.menu_pos_session_all",)
    test_dark = None  # the widths are the same in Dark


class KitchenScreens(KitchenSync, ScreenTour):
    """The Kitchen Display's own menus (v1.0.1 T-8): the list of tickets, in each state, and the stations."""

    app_root = "tecbase_kitchen.menu_root"

    def setUp(self):
        super().setUp()
        tables = self.env["restaurant.floor"].create({"name": "Main Floor (Second Storey)", "table_ids": [(0, 0, {"table_number": number}) for number in (104, 105, 106)]}).table_ids
        self.till = PosScreens.screen_till(self, "Restaurant & Terrace", module_pos_restaurant=True, floor_ids=[(6, 0, tables.floor_id.ids)]).config_id
        categories = self.env["pos.category"].create([{"name": name} for name in ("Soft Drinks and Juices", "Breads and Pastries", "Noodles")])
        station = self.env["tecbase.kitchen.station"].create({
            "name": "Kitchen of the Second Storey", "sequence": 5, "late_minutes": 1000, "category_ids": [(6, 0, categories.ids)],
            "config_ids": [(6, 0, (self.till + PosScreens.screen_till(self, "Screen Terrace", module_pos_restaurant=True).config_id).ids)]})
        dish = self.env["product.product"].create({"name": "Screen Kopi", "available_in_pos": True, "taxes_id": False, "pos_categ_ids": [(6, 0, categories.ids)]})
        for number, steps in enumerate(((), ("ready",), ("ready", "served"))):
            order = self.sync(self.payload([(dish, 1000, {})], key=f"screen-{number}", table_id=tables[number].id))
            ticket = self.env["tecbase.kitchen.ticket"].sudo().search([("order_id", "=", order.id)])
            self.assertEqual(ticket.station_id, station)
            ticket.sent_at -= timedelta(minutes=1000)
            for step in steps:
                ticket.set_state(step)
        self.records = [("Kitchen Display / a station", station)]


@tagged("post_install", "-at_install")
class TestKitchenScreens1440(KitchenScreens, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestKitchenScreens390(KitchenScreens, HttpCase):
    browser_size = "390x844"


@tagged("post_install", "-at_install")
class TestKitchenLists(ListWidths, KitchenScreens, HttpCase):
    whole = True


class InventoryScreens(ScreenTour):
    """Inventory (run 7, T-2) with its four settings on and two warehouses."""

    app_root = "stock.menu_stock_root"
    stops = (
        ("stock.menu_product_stock", ".o_search_panel_warehouse .o_search_panel_filter_value div", ".o_search_panel_warehouse .bg-info-subtle"),  # the first warehouse
        ("stock.menu_pickingtype", ".o_data_row .o_list_record_selector input", ".o_data_row.table-info"),
        ("stock.menu_action_production_lot_form", ".o_searchview_dropdown_toggler", ".o_search_bar_menu"),
    )

    def screen_transfer(self, operation, product, qty, days, **vals):
        """A confirmed transfer of the product, planned in so many days."""
        planned = datetime.now() + timedelta(days=days)
        places = {"location_id": operation.default_location_src_id.id, "location_dest_id": operation.default_location_dest_id.id}
        picking = self.env["stock.picking"].create({
            "picking_type_id": operation.id, "partner_id": self.partner.id, "scheduled_date": planned, **places, **vals,
            "move_ids": [(0, 0, {"product_id": product.id, "product_uom_qty": qty, "date": planned, **places})],
        })
        picking.action_confirm()
        return picking

    def setUp(self):
        super().setUp()
        admin = self.env.ref("base.user_admin")
        # The four settings: Storage Locations, Multi-Step Routes, Packages, Batch, Wave & Cluster Transfers; and variants, units, lots.
        for group in ("stock.group_stock_multi_locations", "stock.group_adv_location", "stock.group_tracking_lot", "stock.group_stock_picking_batch",
                      "product.group_product_variant", "uom.group_uom", "stock.group_production_lot"):
            admin.group_ids += self.env.ref(group)
        self.env["stock.warehouse"].create({"name": "Screen Van", "code": "SVAN"})
        self.partner = self.env["res.partner"].create({"name": "Screen Partner"})
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.env.company.id)], limit=1)
        receipts, deliveries = warehouse.in_type_id, warehouse.out_type_id
        Product = self.env["product.product"]
        category = self.env["product.category"].create({"name": "Screen Goods"})  # the Stock report closes its panel without one
        sensor = Product.create({"name": "Screen Sensor", "is_storable": True, "categ_id": category.id})
        late = self.screen_transfer(receipts, sensor, 8, -2)
        self.screen_transfer(receipts, sensor, 3, 1, backorder_id=late.id)
        self.screen_transfer(deliveries, sensor, 2, 1)  # waits for stock
        # The forecast's rows: from stock, late (it leaves before the receipt comes), and not available.
        door = Product.create({"name": "Screen Door", "is_storable": True})
        package, _empty = self.env["stock.package"].create([{"name": "Screen Box"}, {"name": "Screen Empty Box"}])  # in no location: "None"
        self.env["stock.quant"]._update_available_quantity(door, warehouse.lot_stock_id, 4, package_id=package)
        receipt = self.screen_transfer(receipts, door, 5, 3)
        delivery = self.screen_transfer(deliveries, door, 4, -1)
        self.screen_transfer(deliveries, door, 5, 1)
        self.screen_transfer(deliveries, door, 2, 5)
        done = self.screen_transfer(receipts, Product.create({"name": "Screen Track", "is_storable": True}), 6, 0)
        done.move_ids.quantity = 6
        done.move_ids.picked = True
        done.button_validate()
        self.assertEqual(done.state, "done")
        self.env["stock.picking.batch"].create([
            {"picking_type_id": receipts.id, "picking_ids": [(6, 0, late.ids)]}, {"picking_type_id": deliveries.id, "is_wave": True},
        ])
        self.env["stock.warehouse.orderpoint"].create({"product_id": sensor.id, "product_min_qty": 5, "product_max_qty": 10, "trigger": "manual"})
        self.records = [("Inventory / a receipt", receipt), ("Inventory / a delivery", delivery)]
        self.reports = [
            # Run 9 T-5 (run 7 D10): its coloured rows show before the contrast check: late (table-warning) and not available (table-danger).
            ("Inventory / the forecast report", "stock.stock_forecasted_product_product_action", door, ".o_forecasted_details_table:has(tr.table-warning):has(td.table-danger)"),
            ("Inventory / the traceability report", "stock.action_stock_report", done),
            ("Inventory / the allocation report", "stock.allocation_report_action", receipt),
        ]


@tagged("post_install", "-at_install")
class TestInventoryScreens1440(InventoryScreens, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestInventoryLists(ListWidths, InventoryScreens, HttpCase):
    whole = True

    def setUp(self):
        super().setUp()
        receipt = self.records[0][1]
        product, stock = receipt.move_ids.product_id, receipt.location_dest_id
        self.env["stock.move"].create({"product_id": product.id, "product_uom_qty": 400000, "is_scrap": True, "location_id": stock.id, "location_dest_id": stock.id})
        self.env["stock.landed.cost"].create({"picking_ids": [(6, 0, receipt.ids)], "cost_lines": [(0, 0, {"product_id": product.id, "price_unit": 1250000.5, "split_method": "equal"})]})
        press, bolts = self.env["product.product"].create([{"name": "Screen Press", "is_storable": True, "standard_price": 1250000.5}, {"name": "Screen Bolts", "is_storable": True, "standard_price": 0.5}])
        self.env["stock.quant"]._update_available_quantity(press, stock, 1)
        self.env["stock.quant"]._update_available_quantity(bolts, stock, 400000)
        # Run 8 N1: 100,000.00 in each quantity column of Replenishment (Min, Max and To Order of the first rule; On Hand and Forecast of the second).
        nails, screws = self.env["product.product"].create([{"name": "Screen Nails", "is_storable": True}, {"name": "Screen Screws", "is_storable": True}])
        self.env["stock.quant"]._update_available_quantity(screws, stock, 100000)
        self.env["stock.warehouse.orderpoint"].create([
            {"product_id": nails.id, "product_min_qty": 100000, "product_max_qty": 100000, "trigger": "manual"},
            {"product_id": screws.id, "product_min_qty": 200000, "product_max_qty": 200000, "trigger": "manual"},
        ])
        self.env["stock.reference"].create({"name": "Screen Reference"})
        self.env["stock.lot"].create({"name": "Screen Lot 0001", "product_id": self.env["product.product"].create({"name": "Screen Serial", "is_storable": True, "tracking": "lot"}).id})
        receipt.copy({"return_id": receipt.id})
        self.env["stock.storage.category"].create({"name": "Screen Shelf", "max_weight": 400000})
        self.env["stock.putaway.rule"].create({"location_in_id": stock.id, "location_out_id": stock.id, "product_id": product.id})
        self.env["stock.package.type"].create({"name": "Screen Pallet", "barcode": "30164785566333"})
        self.env["delivery.zip.prefix"].create({"name": "94"})
        self.env["printer.printer"].create({"name": "Screen Printer", "type": "zpl"})


@tagged("post_install", "-at_install")
class TestInventoryScreens390(InventoryScreens, HttpCase):
    browser_size = "390x844"


@tagged("post_install", "-at_install")
class TestOverviewStar(HttpCase):
    """Run 7 D7: the favourite star on an Inventory Overview card."""

    def test_star(self):
        admin = self.env.ref("base.user_admin")
        receipts = self.env["stock.warehouse"].search([("company_id", "=", admin.company_id.id)], limit=1).in_type_id
        receipts.name = "Screen Receipts"
        self.start_tour("/odoo", "tecbase_overview_star", login="admin")
        self.assertNotIn(admin, receipts.favorite_user_ids)


class InvoicingScreens(ScreenTour):
    """Invoicing (run 8 T-3), with the fields that the administrator's full accounting rights add (D7)."""

    app_root = "account.menu_finance"
    stops = [("account.menu_action_move_out_invoice_type", ".o_searchview_dropdown_toggler", ".o_search_bar_menu .selected")]
    measures = ("account.menu_action_account_invoice_report_all",)

    def setUp(self):
        super().setUp()
        admin = self.env.ref("base.user_admin")
        # Menus that show only with their settings on: the analytic ones and Rounding Methods.
        admin.group_ids += self.env.ref("analytic.group_analytic_accounting") + self.env.ref("account.group_cash_rounding")
        customer, vendor = self.env["res.partner"].create([{"name": "Screen Customer", "email": "screen@example.com", "customer_rank": 1}, {"name": "Screen Vendor", "supplier_rank": 1}])
        sale, purchase = self.screen_tax("Screen Tax 10%", "sale"), self.screen_tax("Screen Purchase Tax 10%", "purchase")
        self.desk, bolts = self.env["product.product"].create([
            {"name": name, "type": "service", "list_price": 1250000.5, "standard_price": 1250000.5, "can_be_expensed": True, "taxes_id": [(6, 0, sale.ids)], "supplier_taxes_id": [(6, 0, purchase.ids)]}
            for name in ("Screen Desk", "Screen Bolts")])
        plan = self.env["account.analytic.plan"].create({"name": "Screen Plan"})
        self.analytic = self.env["account.analytic.account"].create({"name": "Screen Project", "plan_id": plan.id})
        today, last_year = date.today(), date(date.today().year - 1, 12, 28)

        def document(move_type, partner, day=today):
            """A document of 1,250,000.50, with the widest quantity in a line of its own."""
            return self.env["account.move"].create({
                "move_type": move_type, "partner_id": partner.id, "invoice_date": day, "date": day, "invoice_date_due": day, "invoice_user_id": admin.id,
                "invoice_line_ids": [(0, 0, {"product_id": self.desk.id, "quantity": 1, "price_unit": 1250000.5, "analytic_distribution": {str(self.analytic.id): 100}}),
                                     (0, 0, {"product_id": bolts.id, "quantity": 400000, "price_unit": 0.5})],
            })

        # A draft of each, and a posted one of last year: the dates show their year, and the posted one is late.
        invoice, credit, bill, refund = (document(*args) for args in (("out_invoice", customer), ("out_refund", customer), ("in_invoice", vendor), ("in_refund", vendor)))
        self.posted = document("out_invoice", customer, last_year) + document("in_invoice", vendor, last_year)
        self.posted.action_post()
        payments = self.env["account.payment"].create([
            {"payment_type": direction, "partner_type": kind, "partner_id": partner.id, "amount": 1250000.5, "date": day}
            for direction, kind, partner, day in (("inbound", "customer", customer, today), ("outbound", "supplier", vendor, last_year))])
        payments.action_post()
        income, expense = (self.env["account.account"].search([*self.env["account.account"]._check_company_domain(self.env.company), ("account_type", "=", kind)], limit=1) for kind in ("income", "expense"))
        entry = self.env["account.move"].create({"move_type": "entry", "ref": "Screen Entry", "line_ids": [
            (0, 0, {"name": "Screen Debit", "account_id": expense.id, "debit": 1250000.5, "analytic_distribution": {str(self.analytic.id): 100}}),
            (0, 0, {"name": "Screen Credit", "account_id": income.id, "credit": 1250000.5}),
        ]})
        # The Analytic Report (run 8b T-6): this month's revenue and cost of the widest amount, on profit and loss accounts (its default filter).
        self.env["account.analytic.line"].create([
            {"name": "Screen Analytic", "date": today, "amount": amount, "general_account_id": account.id, plan._column_name(): self.analytic.id}
            for amount, account in ((1250000.5, income), (-1250000.5, expense))])
        employee = admin.employee_id or self.env["hr.employee"].create({"name": "Screen Employee", "user_id": admin.id})
        self.env["hr.expense"].create({"name": "Screen Hotel", "employee_id": employee.id, "product_id": self.desk.id, "total_amount_currency": 1250000.5}).approval_state = "approved"
        self.env["res.partner.bank"].create({"account_number": "5142 0000 3810 0012", "partner_id": vendor.id})
        self.records = [("Invoicing / an invoice", invoice), ("Invoicing / a credit note", credit), ("Invoicing / a bill", bill), ("Invoicing / a refund", refund),
                        ("Invoicing / a posted invoice", self.posted[0]), ("Invoicing / a payment", payments[0]), ("Invoicing / a journal entry", entry)]
        self.edited = ("Invoicing / an invoice", "Invoicing / a credit note", "Invoicing / a bill")


@tagged("post_install", "-at_install")
class TestInvoicingScreens1440(InvoicingScreens, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestInvoicingLists(ListWidths, InvoicingScreens, HttpCase):
    def setUp(self):
        super().setUp()
        self.more_companies()
        # The widest numbers of Odoo's own journals (run 8 F2).
        entry, year = self.records[-1][1], date.today().year - 1
        for number in (f"POSC/{year}/00006", f"RBILL/{year}/12/0001"):
            wide = entry.copy({"name": number, "date": date(year, 12, 28), "ref": "Screen Entry with a long reference", "partner_id": self.posted[0].partner_id.id})
            wide.line_ids.analytic_distribution = False  # no more than 1,250,000.50 in the analytic lists
            wide.action_post()
        self.env["account.journal.group"].create({"name": "Screen Ledger"})
        key = self.env["certificate.key"].sudo()._generate_rsa_private_key(self.env.company)
        self.env["account_edi_proxy_client.user"].create({"id_client": "screen-client", "edi_identification": "C20830570210", "private_key_id": key.id, "proxy_type": "l10n_my_edi", "edi_mode": "demo"})
        self.env["account.fiscal.position"].create({"name": "Screen Position"})
        self.env["account.cash.rounding"].create({"name": "Screen Rounding", "rounding": 0.05, "strategy": "biggest_tax"})
        self.env["account.analytic.distribution.model"].create({"partner_id": self.posted[0].partner_id.id, "analytic_distribution": {str(self.analytic.id): 100}})


@tagged("post_install", "-at_install")
class TestInvoicingScreens390(InvoicingScreens, HttpCase):
    browser_size = "390x844"


class ExpenseScreens(ScreenTour):
    """Expenses (run 8 T-6): an expense of 1,250,000.50 at each step, so that each list of the managers has one."""

    app_root = "hr_expense.menu_hr_expense_root"

    def setUp(self):
        super().setUp()
        admin = self.env.ref("base.user_admin")
        employee = admin.employee_id or self.env["hr.employee"].create({"name": "Screen Employee", "user_id": admin.id})
        travel = self.env["product.product"].create({"name": "Travel & Accommodation", "default_code": "TRANS & ACC", "type": "service", "can_be_expensed": True, "standard_price": 0})
        mileage = self.env["product.product"].create({"name": "Screen Mileage", "type": "service", "can_be_expensed": True, "standard_price": 1250000.5})
        last_year = date(date.today().year - 1, 12, 28)
        draft, submitted, approved, posted, _mileage, _lunch = self.env["hr.expense"].create([
            {"name": name, "employee_id": employee.id, "product_id": product.id, "total_amount_currency": 1250000.5, "date": day}
            for name, product, day in (("Screen Taxi", travel, date.today()), ("Screen Hotel", travel, last_year), ("Screen Flight", travel, last_year), ("Screen Dinner", travel, last_year), ("Screen Drive", mileage, last_year),
                                       ("Lunch with Customer", travel, last_year))  # a long description, as the demo's (run 8b review F1)
        ])
        submitted.approval_state = "submitted"  # as action_submit, no approval step
        for expense in (approved, posted):
            expense.action_submit()  # no approver: approved at once
        posted.account_move_id.action_post()
        self.records = [("Expenses / an expense", draft), ("Expenses / an expense to approve", submitted), ("Expenses / an expense to pay", posted)]


@tagged("post_install", "-at_install")
class TestExpenseScreens1440(ExpenseScreens, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestExpenseLists(ListWidths, ExpenseScreens, HttpCase):
    def setUp(self):
        super().setUp()
        self.more_companies()
        self.records[1][1].payment_mode = "company_account"  # "Company Card" in To Approve (run 8 F6)


@tagged("post_install", "-at_install")
class TestExpenseScreens390(ExpenseScreens, HttpCase):
    browser_size = "390x844"


class SettingsScreens(ScreenTour):
    """Settings (run 8 T-7, T-8): its menus, a user, a company, and the Settings page that each app's Configuration opens."""

    app_root = "base.menu_administration"
    forms = {"res.users": "base.view_users_form"}

    def setUp(self):
        super().setUp()
        self.env["pos.config"].create({"name": "Screen Till"})  # the till's sections show for a till
        user = new_test_user(self.env, login="screen@example.com", name="Screen User", groups="base.group_user")
        self.records = [("Settings / a user", user), ("Settings / a company", self.env.company)]
        # Run 8b T-15: a long account's name on the Invoicing page (its Default Accounts show with more than one currency), whole on a phone too.
        self.env.ref("base.user_admin").group_ids += self.env.ref("account.group_account_user")
        self.env.ref("base.group_user")._apply_group(self.env.ref("base.group_multi_currency"))  # the setting, as on with a second currency
        self.env.company.income_currency_exchange_account_id.name = "Gain on Foreign Exchange (Realised)"  # "520400 Gain on ...", the longest default account

    def settings_pages(self):
        """The menus that open a Settings page, as admin sees them, each with the app that it opens."""
        env = self.env(user=self.env.ref("base.user_admin"))
        apps = {app.get("name"): app.get("string") for app in etree.fromstring(env["res.config.settings"].get_view()["arch"]).xpath("//app")}
        menus = [menu for key, menu in env["ir.ui.menu"].load_menus(False).items() if key != "root"]
        actions = {action.id: safe_eval(action.context)["module"] for action in self.env["ir.actions.act_window"].search([("res_model", "=", "res.config.settings"), ("context", "like", "module")])}
        pages = [{"id": menu["id"], "name": f"Settings / {apps[actions[menu['action_id']]]}", "app": apps[actions[menu["action_id"]]]}
                 for menu in menus if menu["action_model"] == "ir.actions.act_window" and menu["action_id"] in actions and menu["id"] != menu["app_id"]]
        self.assertGreaterEqual({page["app"] for page in pages}, {"General Settings", "CRM", "Sales", "Purchase", "Inventory", "Invoicing", "Expenses", "Employees", "Point of Sale"})
        return pages

    def start_screens(self, screen):
        super().start_screens({**screen, "settings": self.settings_pages(), "brand": True})


@tagged("post_install", "-at_install")
class TestSettingsScreens1440(SettingsScreens, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestSettingsScreens390(SettingsScreens, HttpCase):
    browser_size = "390x844"


class ContactsScreens(ScreenTour):
    """Contacts (run 8 T-9): a company with each column filled, two ticked rows, and a record for each list of Configuration."""

    app_root = "contacts.menu_contacts"
    stops = (("contacts.res_partner_menu_contacts", ".o_data_row .o_list_record_selector input", ".o_selection_box"),)

    def setUp(self):
        super().setUp()
        admin = self.env.ref("base.user_admin")
        malaysia = self.env.ref("base.my")
        state = self.env["res.country.state"].search([("country_id", "=", malaysia.id)], limit=1)
        self.env["res.city"].create({"name": "Screen City", "country_id": malaysia.id, "state_id": state.id})
        industry = self.env["res.partner.industry"].create({"name": "Screen Industry"})
        company = self.env["res.partner"].create({
            "name": "A Screen Company (Kuala Lumpur)", "is_company": True, "email": "accounts@screen-company.example.com", "phone": "+60 12-345 6789",
            "user_id": admin.id, "industry_id": industry.id, "country_id": malaysia.id, "state_id": state.id, "city": "Screen City",
            "category_id": [(0, 0, {"name": "Screen Wholesale", "color": 0}), (0, 0, {"name": "Screen Partner", "color": 3})],
        })
        self.env["res.partner"].create({"name": "A Screen Person", "parent_id": company.id, "email": "person@example.com"})
        self.records = [("Contacts / a company", company)]

    def start_screens(self, screen):
        super().start_screens({**screen, "brand": True})


@tagged("post_install", "-at_install")
class TestContactsScreens1440(ContactsScreens, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestContactsLists(ListWidths, ContactsScreens, HttpCase):
    def setUp(self):
        super().setUp()
        self.more_companies()


@tagged("post_install", "-at_install")
class TestContactsScreens390(ContactsScreens, HttpCase):
    browser_size = "390x844"


class EmployeesScreens(ScreenTour):
    """Employees (run 8 T-11): the shared look alone, as the prototype has no such app. An employee with a contract, skills and a certification,
    and a record for each list of Configuration."""

    app_root = "hr.menu_hr_root"

    def setUp(self):
        super().setUp()
        self.env.ref("base.user_admin").group_ids += self.env.ref("hr.group_hr_manager")
        today = date.today()
        department = self.env["hr.department"].create({"name": "Screen Department (Kuala Lumpur)"})
        job = self.env["hr.job"].create({"name": "Screen Warehouse Supervisor", "department_id": department.id})
        place = self.env["hr.work.location"].create({"name": "Screen Warehouse", "address_id": self.env.company.partner_id.id, "location_type": "office"})
        manager, employee = self.env["hr.employee"].create([{
            "name": name, "department_id": department.id, "job_id": job.id, "work_email": f"{name.split()[0].lower()}@screen-company.example.com", "work_phone": "+60 12-345 6789",
            "work_location_id": place.id, "category_ids": [(0, 0, {"name": f"Tag of {name}", "color": color})],
            "contract_date_start": today - timedelta(days=400), "contract_date_end": today + timedelta(days=400),
        } for name, color in (("Aminah Screen binti Abdullah", 0), ("Screen Employee", 3))])
        department.manager_id = employee.parent_id = manager
        for name, certification in (("Screen Languages", False), ("Screen Licences", True)):
            skill_type = self.env["hr.skill.type"].create({
                "name": name, "is_certification": certification, "skill_ids": [(0, 0, {"name": f"{name} 1"})],
                "skill_level_ids": [(0, 0, {"name": "Beginner", "level_progress": 10}), (0, 0, {"name": "Expert", "level_progress": 100, "default_level": True})],
            })
            self.env["hr.employee.skill"].create({
                "employee_id": employee.id, "skill_type_id": skill_type.id, "skill_id": skill_type.skill_ids.id, "skill_level_id": skill_type.skill_level_ids[-1].id,
                "valid_from": today, "valid_to": today + timedelta(days=365) if certification else False,
            })
        course = self.env["hr.resume.line.type"].create({"name": "Screen Training", "is_course": True})
        self.env["hr.resume.line"].create({"employee_id": employee.id, "name": "Screen Forklift Course", "line_type_id": course.id, "date_start": today, "date_end": today + timedelta(days=2)})
        self.env["hr.version"].create({"name": "Screen Contract Template", "job_id": job.id, "department_id": department.id})
        self.records = [("Employees / an employee", employee), ("Employees / a department", department)]

    def start_screens(self, screen):
        super().start_screens({**screen, "brand": True})


@tagged("post_install", "-at_install")
class TestEmployeesScreens1440(EmployeesScreens, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestEmployeesLists(ListWidths, EmployeesScreens, HttpCase):
    def setUp(self):
        super().setUp()
        self.more_companies()


@tagged("post_install", "-at_install")
class TestEmployeesScreens390(EmployeesScreens, HttpCase):
    browser_size = "390x844"


class SettingsDebugScreens(ScreenTour):
    """The screens under Settings in developer mode (run 8 T-8): also Groups, Languages and the translations, and the bot's fields."""

    MENUS = ("base.menu_action_res_users", "base.menu_action_res_groups", "base.menu_action_res_company_form", "base.menu_res_lang_act_window",
             "base.menu_view_base_import_language", "base.menu_wizard_lang_export", "base_setup.menu_config")
    forms = SettingsScreens.forms
    debug = True

    def setUp(self):
        super().setUp()
        self.records = [("Settings / a user", self.env.ref("base.user_admin")), ("Settings / the bot", self.env.ref("base.user_root")),
                        ("Settings / a company", self.env.company), ("Settings / a group", self.env.ref("base.group_portal"))]

    def screen_menus(self):
        # "addLine" (review N2): the tour checks the row on every list, so a menu outside ADD_LINE says it has none.
        return [{"id": self.env.ref(xmlid).id, "name": self.env.ref(xmlid).complete_name, "button": NEW_BUTTONS.get(xmlid, "New"), "addLine": xmlid in ADD_LINE}
                for xmlid in self.MENUS]

    def start_screens(self, screen):
        super().start_screens({**screen, "brand": True})


@tagged("post_install", "-at_install")
class TestSettingsDebugScreens1440(SettingsDebugScreens, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestSettingsDebugScreens390(SettingsDebugScreens, HttpCase):
    browser_size = "390x844"


class CrossAppScreens(ScreenTour):
    """Dark screens outside CRM, Sales and Purchase that the final review found under the bar (review round 1, F3-F5)."""

    MENUS = {
        "stock.menu_reordering_rules_replenish": "Inventory / Operations / Procurement / Replenishment",
        "account.menu_action_tax_form": "Invoicing / Configuration / Accounting / Taxes",
        "account.menu_action_currency_form": "Invoicing / Configuration / Accounting / Currencies",
        "hr_expense.menu_hr_expense_my_expenses_all": "Expenses / My Expenses / My Expenses",
        "tecbase.menu_expenses_all": "Expenses / Expenses to Process / All Expenses",
    }

    def screen_menus(self):
        return [{"id": self.env.ref(xmlid).id, "name": name, "button": None if xmlid in NO_NEW_BUTTON else NEW_BUTTONS.get(xmlid, "New"), "addLine": xmlid in ADD_LINE}
                for xmlid, name in self.MENUS.items()]

    def setUp(self):
        super().setUp()
        # A draft and a submitted expense (F3: the blue amounts of My Expenses; F5: the search panel counters).
        admin = self.env.ref("base.user_admin")
        employee = admin.employee_id or self.env["hr.employee"].create({"name": "Screen Employee", "user_id": admin.id})
        Expense = self.env["hr.expense"]
        travel = self.env["product.product"].create({"name": "Screen Travel", "can_be_expensed": True})
        Expense.create({"name": "Screen Taxi", "employee_id": employee.id, "product_id": travel.id, "total_amount_currency": 42})
        Expense.create({"name": "Screen Hotel", "employee_id": employee.id, "product_id": travel.id, "total_amount_currency": 180}).approval_state = "submitted"  # as action_submit, no approval step
        # A manual reordering rule, so Replenishment shows a card (F4: its badges on the phone).
        product = self.env["product.product"].create({"name": "Screen Paper", "is_storable": True})
        self.env["stock.warehouse.orderpoint"].create({"product_id": product.id, "product_min_qty": 5, "product_max_qty": 10, "trigger": "manual"})
        # A contract that ends: its two dates with their years, and the link "New Contract" (run 8a F34).
        admin.group_ids += self.env.ref("hr.group_hr_manager")
        today = date.today()
        contract = self.env["hr.employee"].create({"name": "Screen Contract", "contract_date_start": today - timedelta(days=400), "contract_date_end": today + timedelta(days=400)})
        self.records = [("Employees / an employee", contract)]


@tagged("post_install", "-at_install")
class TestCrossAppScreens1440(CrossAppScreens, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestCrossAppScreens390(CrossAppScreens, HttpCase):
    browser_size = "390x844"


@tagged("post_install", "-at_install")
class TestPrototypeValues(HttpCase):
    """Run 8a, D8: the parts of the running client have the prototype's values (static/tests/prototype_values.js)."""

    browser_size = "1440x900"

    def values_tour(self, mode, screens=None):
        admin = self.env.ref("base.user_admin")
        customer, company = self.env["res.partner"].create([{"name": "Value Customer"}, {"name": "Value Company", "vat": "US12345673"}])
        product = self.env["product.product"].create({"name": "Value Desk", "list_price": 250})
        quotation = self.env["sale.order"].create({"partner_id": customer.id, "user_id": admin.id, "order_line": [(0, 0, {"product_id": product.id})]})
        order = quotation.copy()
        order.action_confirm()
        lead = self.env["crm.lead"].create({"name": "Value Lead", "type": "opportunity", "user_id": admin.id,
                                           "tag_ids": [(0, 0, {"name": "Value Plain", "color": 0}), (0, 0, {"name": "Value Red", "color": 1})]})
        lead.activity_schedule("mail.mail_activity_data_todo", date_deadline=date.today() - timedelta(days=2), user_id=admin.id)
        lead.message_post(body="Value Note")
        self.env["pos.config"].create({"name": "Value Till"})
        admin.group_ids += self.env.ref("base.group_multi_currency")
        invoice = self.env["account.move"].create({"move_type": "out_invoice", "partner_id": customer.id, "invoice_line_ids": [(0, 0, {"product_id": product.id})]})
        invoice.action_post()
        invoice.journal_id.color = 4  # the stripe of its card
        employee = admin.employee_id or self.env["hr.employee"].create({"name": "Value Employee", "user_id": admin.id})
        self.env["hr.expense"].create({"name": "Value Taxi", "employee_id": employee.id, "product_id": self.env["product.product"].create({"name": "Value Travel", "can_be_expensed": True}).id, "total_amount_currency": 42})
        self.env["product.tag"].create({"name": "Value Tag"})  # a row above "Add a line"
        invoice.copy()  # the two lines of the To do strip: a draft, and an invoice that is late
        invoice.copy({"invoice_date": "2026-01-01", "invoice_date_due": "2026-01-01", "invoice_payment_term_id": False}).action_post()
        menus = {key: self.env.ref(xmlid).id for key, xmlid in (
            ("quotations", "sale.menu_sale_quotations"), ("orders", "sale.menu_sale_order"), ("pipeline", "crm.menu_crm_opportunities"),
            ("dashboard", "account.menu_board_journal_1"), ("tills", "point_of_sale.menu_pos_dashboard"), ("operations", "stock.stock_picking_type_menu"),
            ("invoices", "account.menu_action_move_out_invoice_type"), ("entries", "account.menu_action_move_journal_line_form"), ("expenses", "hr_expense.menu_hr_expense_my_expenses_all"),
            ("settings", "account.menu_account_config"), ("contacts", "contacts.res_partner_menu_contacts"), ("salesReport", "sale.menu_reporting_sales"),
            ("productTags", "tecbase.menu_sale_product_tags"),
        )}
        values = json.dumps({"mode": mode, "screens": screens, "menus": menus, "quotation": quotation.id, "order": order.id, "lead": lead.id, "company": company.id, "contact": customer.id, "invoice": invoice.id})
        with appearance(mode):
            self.start_tour("/odoo", "tecbase_prototype_values", login="admin", cookies={"color_scheme": mode}, timeout=180,
                            code=f"window.tecbaseValues = {values}; odoo.startTour('tecbase_prototype_values', {{stepDelay: 0, debug: false}})")

    def test_light(self):
        self.values_tour("light")

    def test_dark(self):
        self.values_tour("dark")

    def popup_values(self, mode):
        if self.env["ir.module.module"]._get("tecbase_form_dialog").state != "installed":
            self.skipTest("the Pop-up's module is not in this database; dev/test.sh --all has it")
        self.env["crm.lead"].search([]).active = False  # the tour opens the first card
        self.values_tour(mode, ["popup", "orderPopup"])

    def test_popup_light(self):
        self.popup_values("light")

    def test_popup_dark(self):
        self.popup_values("dark")


@tagged("post_install", "-at_install")
class TestChatterRow(HttpCase):
    # Run 4 D19: the pop-up's side chatter (Odoo puts the chatter at the side from about 1400 px).
    browser_size = "1440x900"

    def test_followers_on_the_button_row(self):
        self.env["crm.lead"].create({"name": "Row Lead", "type": "opportunity", "user_id": self.env.ref("base.user_admin").id})
        self.start_tour("/odoo/crm", "tecbase_chatter_row", login="admin")


def _popup_lead(case):
    case.env["crm.lead"].create({"name": "Phone Lead", "type": "opportunity", "user_id": case.env.ref("base.user_admin").id})


@tagged("post_install", "-at_install")
class TestPhoneScreens(HttpCase):
    browser_size = "390x844"

    def test_menu_sheet(self):
        self.start_tour("/odoo/crm", "tecbase_menu_sheet", login="admin")

    def test_popup_fills_the_screen(self):
        _popup_lead(self)
        self.start_tour("/odoo/crm", "tecbase_phone_popup", login="admin")

    def test_line_icons(self):
        _popup_lead(self)
        self.start_tour("/odoo/crm", "tecbase_phone_line_icons", login="admin")


@tagged("post_install", "-at_install")
class TestTabletScreens(HttpCase):
    """The same tours at 600x900, between the phone and the desktop (run 6 D19). Odoo runs no inherited test, so they are written out."""

    browser_size = "600x900"

    def test_menu_sheet(self):
        self.start_tour("/odoo/crm", "tecbase_menu_sheet", login="admin")

    def test_popup_fills_the_screen(self):
        _popup_lead(self)
        self.start_tour("/odoo/crm", "tecbase_phone_popup", login="admin")
