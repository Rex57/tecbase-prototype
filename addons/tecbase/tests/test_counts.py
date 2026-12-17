from lxml import etree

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
    "barcodes.action_barcode_nomenclature_form": ["tecbase_rule_count", "upc_ean_conv"],
    "account.action_account_journal_group_list": ["tecbase_journal_count"],
    "account.action_tax_group": ["tecbase_tax_count"],
    "analytic.account_analytic_plan_action": ["account_count"],
    "product.product_category_action_form": ["tecbase_product_count"],
}
# The counts that TecBase computes (Odoo's leads_count and account_count are its own).
COUNTS = [
    ("crm.recurring.plan", "tecbase_opportunity_count"), ("crm.tag", "tecbase_lead_count"), ("crm.tag", "tecbase_order_count"),
    ("product.pricelist", "tecbase_rule_count"), ("sale.order.template", "tecbase_line_count"), ("sale.order.template", "tecbase_order_count"),
    ("account.payment.term", "tecbase_partner_count"), ("restaurant.floor", "tecbase_table_count"), ("restaurant.floor", "tecbase_seat_count"),
    ("stock.warehouse", "tecbase_location_count"), ("stock.location", "tecbase_product_count"), ("barcode.nomenclature", "tecbase_rule_count"),
    ("account.journal.group", "tecbase_journal_count"), ("account.tax.group", "tecbase_tax_count"), ("product.category", "tecbase_product_count"),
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
        cls.category = env["product.category"].create({"name": "Count Category"})
        cls.subcategory = env["product.category"].create({"name": "Count Sub", "parent_id": cls.category.id})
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

    def test_invoicing(self):
        # The ledger's journals, the group's taxes, the plan's analytic accounts (none archived); the category's products, with its
        # subcategory's, as the Products button of a category (categ_id child_of).
        self.assertEqual(self.ledger.tecbase_journal_count, 2)
        self.assertEqual(self.tax_group.tecbase_tax_count, 2)
        self.assertEqual(self.analytic.account_count, 2)
        self.assertEqual((self.category.tecbase_product_count, self.subcategory.tecbase_product_count), (3, 2))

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
