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
        for method, args in (("tecbase_panels", (self.domain, "sales")), ("tecbase_figures", (self.domain,))):
            with self.subTest(method), self.assertRaises(AccessError):
                getattr(self.Report.with_user(clerk), method)(*args)
        menu = self.env.ref("sale.menu_reporting_sales").id
        self.assertIn(menu, self.env["ir.ui.menu"].with_user(self.env.ref("base.user_admin")).load_menus(False))
        self.assertNotIn(menu, self.env["ir.ui.menu"].with_user(clerk).load_menus(False))

    def test_views(self):
        action = self.env.ref("sale.action_order_report_all")
        self.assertEqual([mode for _view, mode in action.views], ["dashboard", "graph", "pivot", "list", "form"])
        self.assertEqual(self.env["ir.ui.view"].get_view_info()["dashboard"]["display_name"], "Dashboard")
