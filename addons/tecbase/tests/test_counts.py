from datetime import datetime, time, timedelta

from lxml import etree

from odoo import Command, fields
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged

# Run 8b T-8: the count columns of the set-up lists (F8B 1.3 and 2.3), by the action of each list.
COLUMNS = {
    "crm.crm_recurring_plan_action": ["tecbase_opportunity_count"],
    "sales_team.sales_team_crm_tag_action": ["tecbase_lead_count", "tecbase_order_count"],
    "tecbase.action_sale_order_tags": ["tecbase_lead_count", "tecbase_order_count"],
    "crm.crm_lost_reason_action": ["leads_count"],
    "product.product_pricelist_action2": ["tecbase_rule_count"],
    "sale_management.sale_order_template_action": ["tecbase_line_count", "tecbase_order_count"],
    "account.action_payment_term_form": ["tecbase_partner_count"],
    "pos_restaurant.action_restaurant_floor_form": ["tecbase_table_count", "tecbase_seat_count"],
    "stock.action_warehouse_form": ["tecbase_location_count"],
    "stock.action_location_form": ["tecbase_product_count"],
    "stock.action_routes_form": ["tecbase_applies_to", "tecbase_steps"],
    "barcodes.action_barcode_nomenclature_form": ["tecbase_rule_count", "upc_ean_conv"],
    "account.action_account_journal_group_list": ["tecbase_journal_count"],
    "account.action_tax_group": ["tecbase_tax_count"],
    "analytic.account_analytic_plan_action": ["account_count"],
    "product.product_category_action_form": ["tecbase_product_count"],
    "point_of_sale.product_pos_category_action": ["tecbase_product_count"],
}
# The counts that TecBase computes (Odoo's leads_count and account_count are its own).
COUNTS = [
    ("crm.recurring.plan", "tecbase_opportunity_count"), ("crm.tag", "tecbase_lead_count"), ("crm.tag", "tecbase_order_count"),
    ("product.pricelist", "tecbase_rule_count"), ("sale.order.template", "tecbase_line_count"), ("sale.order.template", "tecbase_order_count"),
    ("account.payment.term", "tecbase_partner_count"), ("restaurant.floor", "tecbase_table_count"), ("restaurant.floor", "tecbase_seat_count"),
    ("stock.warehouse", "tecbase_location_count"), ("stock.location", "tecbase_product_count"), ("stock.route", "tecbase_steps"), ("barcode.nomenclature", "tecbase_rule_count"),
    ("account.journal.group", "tecbase_journal_count"), ("account.tax.group", "tecbase_tax_count"), ("product.category", "tecbase_product_count"),
    ("pos.category", "tecbase_product_count"),
]


@tagged("post_install", "-at_install")
class TestCountColumns(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        cls.seller = new_test_user(env, "count.seller", groups="sales_team.group_sale_salesman")  # his own documents only
        cls.customer = env["res.partner"].create({"name": "Count Customer"})
        cls.plan = env["crm.recurring.plan"].create({"name": "Count Plan", "number_of_months": 12})
        cls.tag = env["crm.tag"].create({"name": "Count Tag"})
        Lead = env["crm.lead"]
        lead = dict(partner_id=cls.customer.id, recurring_plan=cls.plan.id, tag_ids=[cls.tag.id])
        Lead.create([
            {"name": "Count Opportunity 1", "type": "opportunity", **lead},
            {"name": "Count Opportunity 2", "type": "opportunity", "user_id": cls.seller.id, **lead},
            {"name": "Count Archived", "type": "opportunity", "active": False, **lead},
            {"name": "Count Lead", "type": "lead", **lead},
        ])
        cls.reason = env["crm.lost.reason"].create({"name": "Count Reason"})
        lost = Lead.create([{"name": f"Count Lost {n}", "type": "opportunity"} for n in (1, 2)])
        lost.action_set_lost(lost_reason_id=cls.reason.id)
        desk, chair = env["product.product"].create([{"name": "Count Desk"}, {"name": "Count Chair"}])
        cls.template = env["sale.order.template"].create({"name": "Count Template", "sale_order_template_line_ids": [
            (0, 0, {"display_type": "line_section", "name": "Count Section"}),
            (0, 0, {"product_id": desk.id, "product_uom_qty": 1}),
            (0, 0, {"product_id": chair.id, "product_uom_qty": 2}),
            (0, 0, {"display_type": "line_note", "name": "Count Note"}),
        ]})
        Order = env["sale.order"]
        order = dict(partner_id=cls.customer.id, tag_ids=[cls.tag.id], sale_order_template_id=cls.template.id)
        Order.create([order, order, {**order, "user_id": cls.seller.id}])[0].action_cancel()  # a cancelled order is on Odoo's list too
        cls.pricelist = env["product.pricelist"].create({"name": "Count Pricelist", "item_ids": [
            (0, 0, {"compute_price": "fixed", "fixed_price": price}) for price in (10, 20, 30)
        ]})
        cls.term = env["account.payment.term"].create({"name": "Count Term"})
        Partner = env["res.partner"]
        Partner.create([
            {"name": "Count Buyer", "property_payment_term_id": cls.term.id},
            {"name": "Count Vendor", "property_supplier_payment_term_id": cls.term.id},
            {"name": "Count Both", "property_payment_term_id": cls.term.id, "property_supplier_payment_term_id": cls.term.id},
            {"name": "Count Gone", "property_payment_term_id": cls.term.id, "active": False},
        ])
        cls.floor = env["restaurant.floor"].create({"name": "Count Floor", "table_ids": [
            (0, 0, {"table_number": number, "seats": seats, "active": active})
            for number, seats, active in ((901, 2, True), (902, 4, True), (903, 6, True), (904, 8, False))
        ]})
        cls.warehouse = env["stock.warehouse"].create({"name": "Count Warehouse", "code": "CNTW"})
        Location = env["stock.location"]
        cls.shelf, cls.empty, _gone = Location.create([
            {"name": name, "location_id": cls.warehouse.lot_stock_id.id, "active": active}
            for name, active in (("Shelf 1", True), ("Shelf 2", True), ("Shelf 3", False))
        ])
        Quant, Product = env["stock.quant"], env["product.product"]
        for name, quantity in (("Count Bolt", 5), ("Count Nut", 2), ("Count Gone", 0)):
            product = Product.create({"name": name, "is_storable": True})
            Quant._update_available_quantity(product, cls.shelf, 3)
            Quant._update_available_quantity(product, cls.shelf, quantity - 3)  # "Count Gone" is back at 0: no stock
        cls.nomenclature = env["barcode.nomenclature"].create({"name": "Count Nomenclature", "rule_ids": [
            (0, 0, {"name": name, "pattern": pattern}) for name, pattern in (("Count Rule 1", "21"), ("Count Rule 2", "22"))
        ]})
        cls.ledger = env["account.journal.group"].create({"name": "Count Ledger"})
        env["account.journal"].create([
            {"name": f"Count Journal {code}", "code": code, "type": "general", "journal_group_id": cls.ledger.id, "active": code != "CNT3"}
            for code in ("CNT1", "CNT2", "CNT3")
        ])
        cls.tax_group = env["account.tax.group"].create({"name": "Count Taxes"})
        env["account.tax"].create([
            {"name": f"Count Tax {rate}%", "amount": rate, "tax_group_id": cls.tax_group.id, "active": rate != 3}
            for rate in (1, 2, 3)
        ])
        cls.analytic = env["account.analytic.plan"].create({"name": "Count Plan"})
        env["account.analytic.account"].create([
            {"name": f"Count Account {n}", "plan_id": cls.analytic.id, "active": n != 3} for n in (1, 2, 3)
        ])
        wh, Rule = cls.warehouse, env["stock.rule"]
        cls.ship, cls.buy, cls.bare = env["stock.route"].create([
            {"name": "Count Ship", "product_selectable": False, "warehouse_selectable": True},
            {"name": "Count Buy", "product_categ_selectable": True, "package_type_selectable": True},
            {"name": "Count Bare", "product_selectable": False},
        ])
        Rule.create([
            {"name": "Count Ship 2", "route_id": cls.ship.id, "sequence": 20, "location_src_id": cls.shelf.id, "picking_type_id": wh.out_type_id.id,
             "location_dest_id": env.ref("stock.stock_location_customers").id},
            {"name": "Count Ship 1", "route_id": cls.ship.id, "sequence": 10, "location_src_id": wh.lot_stock_id.id, "picking_type_id": wh.int_type_id.id,
             "location_dest_id": cls.shelf.id},
            {"name": "Count Ship Archived", "route_id": cls.ship.id, "sequence": 30, "location_src_id": cls.empty.id, "picking_type_id": wh.int_type_id.id,
             "location_dest_id": wh.lot_stock_id.id, "active": False},
            {"name": "Count Buy 1", "route_id": cls.buy.id, "sequence": 10, "action": "pull", "picking_type_id": wh.in_type_id.id, "location_dest_id": wh.lot_stock_id.id},
            {"name": "Count Buy 2", "route_id": cls.buy.id, "sequence": 20, "action": "pull", "picking_type_id": wh.in_type_id.id, "location_dest_id": cls.empty.id},
        ])
        Location, Product = env["stock.location"], env["product.product"]
        cls.parent = Location.create({"name": "Count Parent", "usage": "view"})
        left, right = Location.create([{"name": name, "location_id": cls.parent.id} for name in ("Count Left", "Count Right")])
        cls.left, cls.right = left, right
        bolt, nut = Product.create([{"name": name, "is_storable": True} for name in ("Count Left Bolt", "Count Left Nut")])
        for product, location, quantity in ((bolt, left, 1), (bolt, right, 4), (nut, right, 2)):
            Quant._update_available_quantity(product, location, quantity)
        cls.category = env["product.category"].create({"name": "Count Category"})
        cls.subcategory = env["product.category"].create({"name": "Count Sub", "parent_id": cls.category.id})
        cls.till = env["pos.category"].create({"name": "Count Till"})
        cls.till_sub = env["pos.category"].create({"name": "Count Till Sub", "parent_id": cls.till.id})
        other_company = env["res.company"].create({"name": "Count Other Company"})
        env["product.template"].create([
            {"name": "Count Till Top", "pos_categ_ids": [cls.till.id]},
            {"name": "Count Till Both", "pos_categ_ids": [cls.till.id, cls.till_sub.id]},
            {"name": "Count Till Sub", "pos_categ_ids": [cls.till_sub.id]},
            {"name": "Count Till Archived", "pos_categ_ids": [cls.till.id], "active": False},
            {"name": "Count Till Other", "pos_categ_ids": [cls.till_sub.id], "company_id": other_company.id},
        ])
        env["product.template"].create([
            {"name": "Count Top", "categ_id": cls.category.id},
            {"name": "Count Sub 1", "categ_id": cls.subcategory.id},
            {"name": "Count Sub 2", "categ_id": cls.subcategory.id},
            {"name": "Count Sub Archived", "categ_id": cls.subcategory.id, "active": False},
        ])

    def test_crm(self):
        # The Pipeline's list (opportunities, not archived) of the plan; the leads and opportunities of the tag; the lost leads of
        # the reason (archived: Odoo's list of a reason's lost leads shows them, its button searches active and archived).
        self.assertEqual(self.plan.tecbase_opportunity_count, 2)
        self.assertEqual(self.tag.tecbase_lead_count, 3)
        self.assertEqual(self.reason.leads_count, 2)

    def test_sales(self):
        # The quotations and orders of the tag and of the template (a cancelled one too, as Odoo's Quotations list); the template's
        # product lines (not its section and note); the pricelist's rules; the contacts with the term as customer or vendor term,
        # each once, not the archived one.
        self.assertEqual(self.tag.tecbase_order_count, 3)
        self.assertEqual((self.template.tecbase_line_count, self.template.tecbase_order_count), (2, 3))
        self.assertEqual(self.pricelist.tecbase_rule_count, 3)
        self.assertEqual(self.term.tecbase_partner_count, 3)

    def test_point_of_sale_and_inventory(self):
        # The floor's tables and their seats (not the archived table); the warehouse's internal locations, as the Locations list with its
        # "Internal" filter (Stock and two shelves, not the archived one); the products in stock at a location; the nomenclature's rules.
        self.assertEqual((self.floor.tecbase_table_count, self.floor.tecbase_seat_count), (3, 12))
        self.assertEqual(self.warehouse.tecbase_location_count, 3)
        self.assertEqual((self.shelf.tecbase_product_count, self.empty.tecbase_product_count), (2, 0))
        self.assertEqual(self.nomenclature.tecbase_rule_count, 2)

    def test_routes(self):
        # The prototype's "Applies to" (where the route may be chosen) and "Steps" (its active rules in their order, one chain of locations; a rule
        # with no source starts at its operation's: the vendors of a receipt; a rule that does not go on from the last one starts a new chain).
        self.assertEqual((self.ship.tecbase_applies_to, self.ship.tecbase_steps), ("Warehouses", "CNTW/Stock → CNTW/Stock/Shelf 1 → Customers"))
        self.assertEqual((self.buy.tecbase_applies_to, self.buy.tecbase_steps),
                         ("Products, Product categories, Package types", "Vendors → CNTW/Stock, Vendors → CNTW/Stock/Shelf 2"))
        self.assertEqual((self.bare.tecbase_applies_to, self.bare.tecbase_steps), (False, False))

    def test_location_products(self):
        # A location counts the products in stock at it and its sublocations, as Odoo's stock of a location (child_of): the parent of two
        # shelves counts the bolt in both once and the nut; the warehouse's Stock counts its shelf's two products.
        self.assertEqual((self.parent.tecbase_product_count, self.left.tecbase_product_count, self.right.tecbase_product_count), (2, 1, 2))
        self.assertEqual(self.warehouse.lot_stock_id.tecbase_product_count, 2)

    def test_invoicing(self):
        # The ledger's journals, the group's taxes, the plan's analytic accounts (none archived); the category's products, with its
        # subcategory's, as the Products button of a category (categ_id child_of).
        self.assertEqual(self.ledger.tecbase_journal_count, 2)
        self.assertEqual(self.tax_group.tecbase_tax_count, 2)
        self.assertEqual(self.analytic.account_count, 2)
        self.assertEqual((self.category.tecbase_product_count, self.subcategory.tecbase_product_count), (3, 2))

    def test_pos_categories(self):
        # A till category counts its products and its subcategory's, each once (as Odoo's Products button), not the archived one; read with
        # the user's rights: a till user of the main company does not count the other company's product.
        self.assertEqual((self.till.tecbase_product_count, self.till_sub.tecbase_product_count), (4, 3))
        cashier = new_test_user(self.env, "count.cashier", groups="point_of_sale.group_pos_user")
        till, till_sub = (self.till + self.till_sub).with_user(cashier)
        self.assertEqual((till.tecbase_product_count, till_sub.tecbase_product_count), (3, 2))

    def test_rights(self):
        # A salesman with his own documents counts his own orders and leads; a user who may not read orders or leads counts none, no error.
        tag = self.tag.with_user(self.seller)
        self.assertEqual((tag.tecbase_order_count, tag.tecbase_lead_count), (1, 1))
        employee = new_test_user(self.env, "count.employee", groups="base.group_user")
        tag = self.tag.with_user(employee)
        self.assertEqual((tag.tecbase_order_count, tag.tecbase_lead_count), (0, 0))
        self.assertEqual(self.plan.with_user(employee).tecbase_opportunity_count, 0)

    def test_queries(self):
        # One grouped read per count column for a page of 80 rows, not one per row.
        self.env["crm.tag"].create([{"name": f"Count Page {n}"} for n in range(80)])
        pages = {  # the lists that have one row of this test only get a second
            "product.pricelist": self.pricelist + self.pricelist.copy(),
            "sale.order.template": self.template + self.template.copy(),
            "restaurant.floor": self.floor + self.env["restaurant.floor"].create({"name": "Count Floor 2", "table_ids": [(0, 0, {"table_number": 905})]}),
            "account.journal.group": self.ledger + self.env["account.journal.group"].create({"name": "Count Ledger 2"}),
        }
        for model, fname in COUNTS:
            with self.subTest(model=model, column=fname):
                records = pages.get(model) or self.env[model].search([], limit=80)
                self.assertGreater(len(records), 1)
                records.mapped(fname)  # the rights and the page's own columns, read once
                records.invalidate_recordset([fname])
                with self.assertQueryCount(1):
                    records.mapped(fname)
        self.assertEqual(len(self.env["crm.tag"].search([], limit=80)), 80)

    def test_lists(self):
        # Each list shows its count columns; the tags' list shows the leads in CRM and the orders in Sales (its action's context).
        for xmlid, names in COLUMNS.items():
            with self.subTest(xmlid):
                action = self.env.ref(xmlid)
                view = next((view_id for view_id, view_type in action.views if view_type == "list"), False)
                arch = etree.fromstring(self.env[action.res_model].get_views([(view, "list")])["views"]["list"]["arch"])
                for name in names:
                    field, = arch.xpath(f"//field[@name='{name}']")
                    self.assertNotIn(field.get("optional"), ("hide",))
        crm, sales = self.env.ref("sales_team.sales_team_crm_tag_action"), self.env.ref("tecbase.action_sale_order_tags")
        self.assertNotIn("tecbase_order_tags", crm.context or "")
        self.assertEqual((sales.context, sales.view_id), ("{'tecbase_order_tags': True}", crm.view_id))
        arch = etree.fromstring(self.env["crm.tag"].get_views([(crm.view_id.id, "list")])["views"]["list"]["arch"])
        self.assertEqual(arch.xpath("//field[@name='tecbase_lead_count']/@column_invisible"), ["context.get('tecbase_order_tags')"])
        self.assertEqual(arch.xpath("//field[@name='tecbase_order_count']/@column_invisible"), ["not context.get('tecbase_order_tags')"])


def visible(env, xmlid, user):
    """The columns of an action's list as the user gets them: not hidden in the menu of columns."""
    action = env.ref(xmlid)
    view_id = next(view for view, kind in action.views if kind == "list")
    arch = etree.fromstring(env[action.res_model].with_user(user).get_views([(view_id, "list")])["views"]["list"]["arch"])
    return [field.get("name") for field in arch.iterchildren("field")
            if field.get("optional") != "hide" and field.get("column_invisible") not in ("1", "True") and field.get("name") != "company_id" and field.get("widget") != "handle"]


@tagged("post_install", "-at_install")
class TestCustomerAndTeamFigures(TransactionCase):
    """Run 8b T-9 (SP11, D11): the figures of the customers lists of CRM and Sales and of the teams lists."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        cls.admin = env.ref("base.user_admin")
        cls.seller = new_test_user(env, "figure.seller", groups="sales_team.group_sale_salesman,base.group_allow_export")  # his own documents only
        cls.today = fields.Date.context_today(cls.admin.with_user(cls.admin))  # the admin's day (Kuala Lumpur), not the system user's
        cls.customer = env["res.partner"].create({"name": "Figure Customer", "is_company": True})
        cls.person = env["res.partner"].create({"name": "Figure Person", "parent_id": cls.customer.id})
        product = env["product.product"].create({"name": "Figure Product", "taxes_id": False, "type": "service"})
        Order = env["sale.order"]

        def order(partner, amount, **values):
            return Order.create({"partner_id": partner.id, "order_line": [(0, 0, {"product_id": product.id, "price_unit": amount, "tax_ids": False})], **values})

        mine, theirs, last_year = order(cls.customer, 1000, user_id=cls.seller.id), order(cls.person, 500), order(cls.customer, 300)
        (mine + theirs + last_year).action_confirm()
        last_year.date_order = datetime.combine(cls.today.replace(month=1, day=1) - timedelta(days=1), time(12))
        cls.last = theirs.date_order = datetime.combine(cls.today, time(3))  # early in the day: the user's day in Kuala Lumpur too
        order(cls.customer, 200)  # a quotation
        order(cls.person, 100).state = "sent"  # a quotation sent: its company's
        order(cls.customer, 900).action_cancel()  # neither an order nor an open quote

        cls.leader = new_test_user(env, "figure.leader", groups="sales_team.group_sale_manager")
        cls.team = env["crm.team"].create({"name": "Figure Team", "user_id": cls.leader.id})
        Member = env["crm.team.member"]
        for login, active in (("figure.one", True), ("figure.two", True), ("figure.gone", False)):
            Member.create({"crm_team_id": cls.team.id, "user_id": new_test_user(env, login, groups="sales_team.group_sale_salesman").id, "active": active})
        Lead = env["crm.lead"]
        lead = dict(type="opportunity", team_id=cls.team.id, partner_id=cls.customer.id)
        Lead.create([{"name": "Figure Open 1", "expected_revenue": 1000, **lead}, {"name": "Figure Open 2", "expected_revenue": 2000, **lead}])
        won = env["crm.stage"].search([("is_won", "=", True)], limit=1) or env["crm.stage"].create({"name": "Figure Won", "is_won": True})
        Lead.create({"name": "Figure Won", "expected_revenue": 4000, "stage_id": won.id, **lead})
        Lead.create({"name": "Figure Lost", "expected_revenue": 8000, **lead}).action_set_lost()
        Lead.create({"name": "Figure Lead", "type": "lead", "expected_revenue": 16000, "team_id": cls.team.id})

        Move = env["account.move"]

        def invoice(amount, day, move_type="out_invoice", post=True):
            move = Move.create({"move_type": move_type, "partner_id": cls.customer.id, "team_id": cls.team.id, "invoice_date": day,
                                "invoice_line_ids": [(0, 0, {"name": "Figure line", "quantity": 1, "price_unit": amount, "tax_ids": False})]})
            if post:
                move.action_post()

        month = cls.today.replace(day=1)
        invoice(700, cls.today)
        invoice(100, cls.today, "out_refund")
        invoice(50, month - timedelta(days=1))  # last month
        invoice(999, cls.today, post=False)  # a draft

    def test_customers(self):
        # The company's confirmed orders (its contact person's too, as Odoo's sales report), its open quotations (draft and sent),
        # the day of its last confirmed order, this year's confirmed sales before tax, and what it owes (Odoo's credit: 700 - 100 + 50).
        customer = self.customer.with_user(self.admin)
        self.assertEqual((customer.tecbase_order_count, customer.tecbase_quote_count, customer.tecbase_last_order), (3, 2, self.today))
        self.assertEqual((customer.tecbase_sales_year, customer.credit), (1500, 650))
        person = self.person.with_user(self.admin)
        self.assertEqual((person.tecbase_order_count, person.tecbase_quote_count, person.tecbase_last_order, person.tecbase_sales_year), (0, 0, False, 0))

    def test_teams(self):
        # The active members; the open opportunities (not won, not lost, not leads) and their expected revenue; this month's posted
        # customer invoices of the team before tax, less its credit notes (not last month's, not a draft).
        team = self.team.with_user(self.admin)
        self.assertEqual((team.tecbase_member_count, team.tecbase_open_count, team.tecbase_pipeline, team.tecbase_invoiced), (2, 2, 3000, 600))

    def test_rights(self):
        # A salesman with his own documents counts his own orders; without Invoicing rights there is no Owed: not in the list, and a read
        # or an export of it is refused; without read rights on invoices, no Invoiced this month (0, and not in the list).
        customer = self.customer.with_user(self.seller)
        self.assertEqual((customer.tecbase_order_count, customer.tecbase_quote_count, customer.tecbase_sales_year), (1, 0, 1000))
        for xmlid in ("base.action_partner_form", "account.res_partner_action_customer"):
            self.assertNotIn("credit", visible(self.env, xmlid, self.seller))
            self.assertIn("credit", visible(self.env, xmlid, self.admin))
        with self.assertRaises(AccessError):
            customer.read(["credit"])
        with self.assertRaises(AccessError):
            customer.export_data(["credit"])
        employee = new_test_user(self.env, "figure.employee", groups="base.group_user")
        self.assertFalse(self.env["account.move"].with_user(employee).has_access("read"))
        self.assertEqual(self.team.with_user(employee).tecbase_invoiced, 0)
        self.assertNotIn("tecbase_invoiced", visible(self.env, "sales_team.crm_team_action_config", employee))
        self.assertIn("tecbase_invoiced", visible(self.env, "sales_team.crm_team_action_config", self.seller))

    def test_queries(self):
        # One grouped read per figure column for a page of 80 customers and for the teams, not one per row.
        customers = self.customer + self.env["res.partner"].create([{"name": f"Figure Page {n}"} for n in range(79)])
        teams = self.team + self.env["crm.team"].create({"name": "Figure Team 2"})
        for records, fname in ((customers, "tecbase_order_count"), (customers, "tecbase_sales_year"), (customers, "credit"),
                               (teams, "tecbase_member_count"), (teams, "tecbase_open_count"), (teams, "tecbase_invoiced")):
            with self.subTest(fname):
                records.mapped(fname)
                records.invalidate_recordset([fname])
                with self.assertQueryCount(1):
                    records.mapped(fname)

    def test_lists(self):
        # The prototype's columns, in its order (Odoo's activity mark last, as every list of contacts); CRM's Teams open the list first.
        customers = ["complete_name", "category_id", "user_id", "tecbase_order_count", "tecbase_quote_count", "tecbase_last_order", "tecbase_sales_year", "credit", "activity_ids"]
        for xmlid in ("base.action_partner_form", "account.res_partner_action_customer"):
            with self.subTest(xmlid):
                self.assertEqual(visible(self.env, xmlid, self.admin), customers)
                self.assertEqual(self.env.ref(xmlid).views[0][1], "list")
        teams = ["name", "user_id", "tecbase_member_count", "tecbase_open_count", "tecbase_pipeline", "tecbase_invoiced"]
        for xmlid in ("sales_team.crm_team_action_pipeline", "sales_team.crm_team_action_config"):
            with self.subTest(xmlid):
                self.assertEqual(visible(self.env, xmlid, self.admin), teams)
                self.assertEqual([kind for _view, kind in self.env.ref(xmlid).views], ["list", "kanban", "form"])
        self.assertEqual(visible(self.env, "contacts.action_contacts", self.admin), ["complete_name", "email", "phone", "category_id", "user_id"])  # the Contacts app keeps its own


@tagged("post_install", "-at_install")
class TestTeamCurrencies(AccountTestInvoicingCommon):
    """Review F2 (F16): a team with no company sums the pipeline and the invoices of two companies of two currencies in the active company's."""

    def test_two_currencies(self):
        # A second company whose currency is worth half of the first one's: its 100 of pipeline are 50, its 300 invoiced 150.
        fig = self.env["res.currency"].create({"name": "FIG", "symbol": "F", "rounding": 0.01})
        self.env["res.currency.rate"].create({"name": "2020-01-01", "rate": 2, "currency_id": fig.id, "company_id": self.env.company.id})
        other = self.setup_other_company(name="Figure Second", currency_id=fig.id)["company"]
        team = self.env["crm.team"].sudo().create({"name": "Figure Both", "company_id": False})  # the test's accountant may not make teams
        today = fields.Date.context_today(self.env.user)
        for company, amount in ((self.env.company, 1000), (other, 100)):
            self.env["crm.lead"].sudo().create({"name": f"Figure {company.name}", "type": "opportunity", "team_id": team.id, "company_id": company.id, "expected_revenue": amount})
            self.env["account.move"].with_company(company).create({
                "move_type": "out_invoice", "partner_id": self.partner_a.id, "team_id": team.id, "invoice_date": today,
                "invoice_line_ids": [Command.create({"name": "Figure line", "quantity": 1, "price_unit": amount * 3, "tax_ids": False})],
            }).action_post()
        both = team.with_context(allowed_company_ids=(self.env.company + other).ids)
        self.assertEqual((both.tecbase_pipeline, both.tecbase_invoiced), (1050, 3150))
        self.assertEqual(both.tecbase_currency_id, self.env.company.currency_id)
