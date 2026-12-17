from freezegun import freeze_time

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


def rows(panels):
    """{panel: [(label, value)]} of the Dashboard view's panels."""
    return {panel["key"]: [(row["label"], row["value"]) for row in panel["rows"]] for panel in panels}


@tagged("post_install", "-at_install")
class TestSalesDashboard(TransactionCase):
    """Sales / Reporting / Sales (run 8b T-1): the panels of the Dashboard view (sale.report, tecbase_panels) and its cards."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Report = cls.env["sale.report"]
        door, sensors = cls.env["product.category"].create([{"name": "Dash Doors"}, {"name": "Dash Sensors"}])
        cls.door = cls.env["product.product"].create({"name": "Dash Door", "categ_id": door.id, "list_price": 1000, "taxes_id": False})
        cls.sensor = cls.env["product.product"].create({"name": "Dash Sensor", "categ_id": sensors.id, "list_price": 100, "taxes_id": False})
        cls.commercial, cls.residential = cls.env["crm.team"].create([{"name": "Dash Commercial"}, {"name": "Dash Residential"}])
        cls.customer = cls.env["res.partner"].create({"name": "Dash Customer"})
        cls.domain = [("product_id", "in", (cls.door + cls.sensor).ids), ("state", "=", "sale")]

    def order(self, day, team, lines, confirm=True, **values):
        order = self.env["sale.order"].create({
            "partner_id": self.customer.id, "team_id": team.id,
            "order_line": [Command.create({"product_id": product.id, "product_uom_qty": qty}) for product, qty in lines], **values,
        })
        if confirm:
            order.action_confirm()
        order.date_order = day  # the confirmation sets it to now
        self.env.flush_all()
        return order

    def orders(self):
        self.order("2026-10-05 10:00:00", self.commercial, [(self.door, 2)])
        self.order("2026-11-03 10:00:00", self.residential, [(self.sensor, 3), (self.door, 1)])
        self.order("2026-11-10 10:00:00", self.commercial, [(self.door, 1)], confirm=False)  # a quotation
        self.order("2025-10-20 10:00:00", self.commercial, [(self.door, 5)])  # more than 12 months ago

    def odoo_rows(self, domain, groupby):
        """Odoo's own grouped read of the same domain, the biggest first: the pivot's numbers."""
        found = self.Report._read_group(domain, [groupby], ["price_subtotal:sum"])
        return sorted(((group.display_name, amount) for group, amount in found), key=lambda row: -row[1])

    @freeze_time("2026-11-20 12:00:00")
    def test_panels(self):
        self.orders()
        found = rows(self.Report.tecbase_panels(self.domain, "sales"))
        # A worked example: Oct 2025 5 doors, Oct 2 doors, Nov 1 door and 3 sensors; the quotation is out of the domain. The search has no date:
        # the months are the last 12 (the order of 2025 is out of them), the bars hold every order of the search.
        self.assertEqual(found, {
            "month": [("Oct", 2000), ("Nov", 1300)],
            "category": [("Dash Doors", 8000), ("Dash Sensors", 300)],
            "team": [("Dash Commercial", 7000), ("Dash Residential", 1300)],
        })
        self.assertEqual(found["category"], self.odoo_rows(self.domain, "categ_id"))
        self.assertEqual(found["team"], self.odoo_rows(self.domain, "team_id"))
        last_year = [*self.domain, ("date", ">=", "2025-11-20")]
        self.assertEqual([amount for _month, amount in found["month"]], [amount for _month, amount in self.Report._read_group(last_year, ["date:month"], ["price_subtotal:sum"])])
        # A filter in the domain changes every panel.
        residential = [*self.domain, ("team_id", "=", self.residential.id)]
        self.assertEqual(rows(self.Report.tecbase_panels(residential, "sales")), {
            "month": [("Nov", 1300)], "category": [("Dash Doors", 1000), ("Dash Sensors", 300)], "team": [("Dash Residential", 1300)],
        })
        # A date in the search: its months, also those of another year.
        dated = [*self.domain, ("date", ">=", "2025-01-01")]
        self.assertEqual(rows(self.Report.tecbase_panels(dated, "sales"))["month"], [("Oct 2025", 5000), ("Oct 2026", 2000), ("Nov 2026", 1300)])

    @freeze_time("2026-11-20 12:00:00")
    def test_panel_kinds(self):
        self.orders()
        panels = self.Report.tecbase_panels(self.domain, "sales")
        self.assertEqual([(panel["key"], panel["kind"], panel["title"], panel["wide"]) for panel in panels], [
            ("month", "columns", "Revenue by month", True), ("category", "bars", "By category", False), ("team", "bars", "By sales team", False),
        ])
        money = self.env.company.currency_id.format
        self.assertEqual([row["text"] for row in panels[1]["rows"]], [money(8000), money(300)])
        self.assertEqual(rows(self.Report.tecbase_panels([("id", "=", 0)], "sales")), {"month": [], "category": [], "team": []})  # the empty state

    def test_bars_rows(self):
        # A bars panel has the prototype's 4 rows, the biggest; Odoo's grouped read has all 5.
        products = self.env["product.product"].create([
            {"name": f"Dash Part {n}", "list_price": 10 * n, "taxes_id": False, "categ_id": self.env["product.category"].create({"name": f"Dash Part {n}"}).id} for n in range(1, 6)
        ])
        self.order("2026-11-03 10:00:00", self.commercial, [(product, 1) for product in products])
        domain = [("product_id", "in", products.ids)]
        found = rows(self.Report.tecbase_panels(domain, "sales"))["category"]
        self.assertEqual(found, [("Dash Part 5", 50), ("Dash Part 4", 40), ("Dash Part 3", 30), ("Dash Part 2", 20)])
        self.assertEqual(found, self.odoo_rows(domain, "categ_id")[:4])

    @freeze_time("2026-11-20 12:00:00")
    def test_cards(self):
        self.orders()
        money = self.env.company.currency_id.format
        cards = {card["key"]: (card["value"], card["note"]) for card in self.Report.tecbase_figures(self.domain)}
        # November: 1,300; the domain has no date, so its 3 confirmed orders (8,300) are those of the search.
        self.assertEqual(cards, {
            "revenue": (money(1300), "November"), "orders": ("3", ""), "average": (money(8300 / 3), ""),
            "won": ("67%", "Last 90 days"),  # 2 of the 3 orders made since August 22 are confirmed
        })

    def test_rights(self):
        # Failure path: a salesman with his own documents gets the sums of his own orders; a user without sales rights gets an access error and no menu.
        seller = new_test_user(self.env, login="dash_seller", groups="base.group_user,sales_team.group_sale_salesman")
        clerk = new_test_user(self.env, login="dash_clerk", groups="base.group_user")
        with freeze_time("2026-11-20 12:00:00"):
            self.order("2026-11-03 10:00:00", self.residential, [(self.sensor, 3)], user_id=seller.id)
            self.order("2026-11-04 10:00:00", self.commercial, [(self.door, 1)], user_id=self.env.ref("base.user_admin").id)
            found = rows(self.Report.with_user(seller).tecbase_panels(self.domain, "sales"))
        self.assertEqual(found["category"], [("Dash Sensors", 300)])
        self.assertEqual(found["team"], [("Dash Residential", 300)])
        for method, args in (("tecbase_panels", (self.domain, "sales")), ("tecbase_figures", (self.domain,)), *(("tecbase_panels", (self.domain, page)) for page in ("salespersons", "products", "customers"))):
            with self.subTest(method, args=args), self.assertRaises(AccessError):
                getattr(self.Report.with_user(clerk), method)(*args)
        menu = self.env.ref("sale.menu_reporting_sales").id
        self.assertIn(menu, self.env["ir.ui.menu"].with_user(self.env.ref("base.user_admin")).load_menus(False))
        self.assertNotIn(menu, self.env["ir.ui.menu"].with_user(clerk).load_menus(False))

    def people(self):
        """Run 8b T-2: two salespeople and two customers; Ann's customer 1 has an order of 2025, a quotation, and an order of October."""
        ann, bob = (new_test_user(self.env, login=login, name=name, groups="base.group_user,sales_team.group_sale_salesman") for login, name in (("dash_ann", "Dash Ann"), ("dash_bob", "Dash Bob")))
        one, two = self.env["res.partner"].create([{"name": "Dash One"}, {"name": "Dash Two"}])
        self.order("2026-10-05 10:00:00", self.commercial, [(self.door, 2)], user_id=ann.id, partner_id=one.id)
        self.order("2026-11-03 10:00:00", self.residential, [(self.sensor, 3), (self.door, 1)], user_id=bob.id, partner_id=two.id)
        self.order("2026-11-10 10:00:00", self.commercial, [(self.door, 1)], confirm=False, user_id=ann.id, partner_id=one.id)
        self.order("2025-10-20 10:00:00", self.commercial, [(self.door, 5)], user_id=ann.id, partner_id=one.id)
        return ann, bob

    @freeze_time("2026-11-20 12:00:00")
    def test_salespersons(self):
        ann, _bob = self.people()
        domain = [("product_id", "in", (self.door + self.sensor).ids)]  # the menu's search has no state: quotations too
        panels = self.Report.tecbase_panels(domain, "salespersons")
        self.assertEqual([(panel["key"], panel["kind"], panel["title"]) for panel in panels], [("revenue", "bars", "Revenue by salesperson"), ("orders", "table", "Quotations and orders")])
        self.assertEqual(rows(panels[:1]), {"revenue": [("Dash Ann", 8000), ("Dash Bob", 1300)]})
        self.assertEqual(rows(panels[:1])["revenue"], self.odoo_rows(domain, "user_id"))
        self.assertEqual([column["label"] for column in panels[1]["columns"]], ["Salesperson", "Quotes", "Orders", "Won"])
        # Ann: 3 quotations, 2 of them confirmed; Bob: 1 of 1.
        self.assertEqual(panels[1]["rows"], [["Dash Ann", "3", "2", "67%"], ["Dash Bob", "1", "1", "100%"]])
        # Failure path: a salesman with his own documents sees his own.
        own = self.Report.with_user(ann).tecbase_panels(domain, "salespersons")
        self.assertEqual((rows(own[:1])["revenue"], own[1]["rows"]), ([("Dash Ann", 8000)], [["Dash Ann", "3", "2", "67%"]]))

    @freeze_time("2026-11-20 12:00:00")
    def test_products(self):
        _ann, bob = self.people()
        panels = self.Report.tecbase_panels(self.domain, "products")
        self.assertEqual([(panel["key"], panel["kind"], panel["title"]) for panel in panels], [("revenue", "bars", "Top products by revenue"), ("quantity", "bars", "Top products by quantity")])
        # Confirmed orders: 8 doors (8,000) and 3 sensors (300).
        self.assertEqual(rows(panels), {"revenue": [("Dash Door", 8000), ("Dash Sensor", 300)], "quantity": [("Dash Door", 8), ("Dash Sensor", 3)]})
        self.assertEqual(rows(panels)["revenue"], self.odoo_rows(self.domain, "product_id"))
        quantities = self.Report._read_group(self.domain, ["product_id"], ["product_uom_qty:sum"])
        self.assertEqual(rows(panels)["quantity"], sorted(((product.display_name, qty) for product, qty in quantities), key=lambda row: -row[1]))
        self.assertEqual([row["text"] for row in panels[1]["rows"]], ["8", "3"])
        own = self.Report.with_user(bob).tecbase_panels(self.domain, "products")
        self.assertEqual(rows(own), {"revenue": [("Dash Door", 1000), ("Dash Sensor", 300)], "quantity": [("Dash Sensor", 3), ("Dash Door", 1)]})

    @freeze_time("2026-11-20 12:00:00")
    def test_customers(self):
        ann, _bob = self.people()
        domain = [("product_id", "in", (self.door + self.sensor).ids)]
        panels = self.Report.tecbase_panels(domain, "customers")
        self.assertEqual([(panel["key"], panel["kind"], panel["title"]) for panel in panels], [("revenue", "bars", "Top customers by revenue"), ("customers", "lines", "New and returning")])
        self.assertEqual(rows(panels[:1]), {"revenue": [("Dash One", 8000), ("Dash Two", 1300)]})
        self.assertEqual(rows(panels[:1])["revenue"], self.odoo_rows(domain, "partner_id"))
        # Two first's first order is of November: new; One's is of 2025: returning. One has 2 confirmed orders of 2: a 50 % repeat rate.
        self.assertEqual([(row["label"], row["text"]) for row in panels[1]["rows"]], [("New customers this month", "1"), ("Returning customers", "1"), ("Repeat rate", "50%")])
        own = self.Report.with_user(ann).tecbase_panels(domain, "customers")
        self.assertEqual(rows(own[:1])["revenue"], [("Dash One", 8000)])
        self.assertEqual([row["text"] for row in own[1]["rows"]], ["0", "1", "100%"])

    def test_views(self):
        action = self.env.ref("sale.action_order_report_all")
        self.assertEqual([mode for _view, mode in action.views], ["dashboard", "graph", "pivot", "list", "form"])
        for xmlid in ("sale.action_order_report_salesperson", "sale.action_order_report_products", "sale.action_order_report_customers"):
            with self.subTest(xmlid):
                self.assertEqual([mode for _view, mode in self.env.ref(xmlid).views], ["dashboard", "graph", "pivot"])
        self.assertEqual(self.env.ref("sale.action_order_report_products").views[1], [self.env.ref("sale.sale_report_graph_pie").id, "graph"])  # Odoo's own graph
        self.assertEqual(self.env["ir.ui.view"].get_view_info()["dashboard"]["display_name"], "Dashboard")
