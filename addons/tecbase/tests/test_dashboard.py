from datetime import timedelta

from freezegun import freeze_time

from odoo import Command, fields
from odoo.addons.hr_expense.tests.common import TestExpenseCommon
from odoo.addons.point_of_sale.tests.common import CommonPosTest
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


KL = "Asia/Kuala_Lumpur"  # UTC+8


# Review F7: a columns panel has each month of its range, 0 where no record is; the last 12 months of 2026-11-20.
LAST_12 = ("Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov")


def year_of(**values):
    """The columns of the last 12 months of 2026-11-20, with these values and 0 in the others."""
    return [(month, values.get(month, 0)) for month in LAST_12]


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
            "month": year_of(Oct=2000, Nov=1300),
            "category": [("Dash Doors", 8000), ("Dash Sensors", 300)],
            "team": [("Dash Commercial", 7000), ("Dash Residential", 1300)],
        })
        self.assertEqual(found["category"], self.odoo_rows(self.domain, "categ_id"))
        self.assertEqual(found["team"], self.odoo_rows(self.domain, "team_id"))
        last_year = [*self.domain, ("date", ">=", "2025-11-20")]
        self.assertEqual([amount for _month, amount in found["month"] if amount], [amount for _month, amount in self.Report._read_group(last_year, ["date:month"], ["price_subtotal:sum"])])
        # A filter in the domain changes every panel.
        residential = [*self.domain, ("team_id", "=", self.residential.id)]
        self.assertEqual(rows(self.Report.tecbase_panels(residential, "sales")), {
            "month": year_of(Nov=1300), "category": [("Dash Doors", 1000), ("Dash Sensors", 300)], "team": [("Dash Residential", 1300)],
        })
        # A date in the search: its months, also those of another year.
        dated = [*self.domain, ("date", ">=", "2025-01-01")]
        dated = rows(self.Report.tecbase_panels(dated, "sales"))["month"]  # January 2025 to November 2026: 23 months
        self.assertEqual((len(dated), dated[0], dated[-1]), (23, ("Jan 2025", 0), ("Nov 2026", 1300)))
        self.assertEqual([month for month in dated if month[1]], [("Oct 2025", 5000), ("Oct 2026", 2000), ("Nov 2026", 1300)])

    @freeze_time("2026-11-20 12:00:00")
    def test_relative_dates(self):
        # Review F14: Odoo's default searches have relative dates (Sales Analysis "-365d", Purchase "today -365d", Cashflow "today -12m"): their
        # months are those of the range too, Nov 2025 to Nov 2026, with 0 where no record is (the order of Oct 2025 is before the range).
        self.orders()
        for since in ("-365d", "today -12m"):
            with self.subTest(since):
                found = rows(self.Report.tecbase_panels([*self.domain, ("date", ">=", since)], "sales"))["month"]
                self.assertEqual((len(found), found[0], found[-1]), (13, ("Nov 2025", 0), ("Nov 2026", 1300)))
                self.assertEqual([month for month in found if month[1]], [("Oct 2026", 2000), ("Nov 2026", 1300)])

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

    def till_order(self, day, user=None, partner=None):
        """A till order not paid yet, of a door: pos_sale puts the till's orders into sale.report too (review F2 to F4)."""
        till = self.env["pos.config"].create({"name": "Dash Till"})
        session = self.env["pos.session"].create({"config_id": till.id, "user_id": self.env.uid})
        order = self.env["pos.order"].create({
            "session_id": session.id, "user_id": (user or self.env.user).id, "partner_id": partner and partner.id, "date_order": day,
            "lines": [Command.create({"product_id": self.door.id, "qty": 1, "price_unit": 1000, "price_subtotal": 1000, "price_subtotal_incl": 1000})],
            "amount_tax": 0, "amount_total": 1000, "amount_paid": 0, "amount_return": 0,
        })
        self.env.flush_all()
        return order

    @freeze_time("2026-11-20 12:00:00")
    def test_cards_without_till_orders(self):
        # Review F2: a till order is no quotation; "Quotations won" stays 2 of the 3 orders.
        self.orders()
        self.till_order("2026-11-12 10:00:00")
        cards = {card["key"]: card["value"] for card in self.Report.tecbase_figures(self.domain)}
        self.assertEqual(cards["won"], "67%")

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
    def test_salespersons_without_till_orders(self):
        # Review F3: Ann's till order is no quotation of hers.
        ann, _bob = self.people()
        self.till_order("2026-11-12 10:00:00", ann)
        panels = self.Report.tecbase_panels([("product_id", "in", (self.door + self.sensor).ids)], "salespersons")
        self.assertEqual(panels[1]["rows"], [["Dash Ann", "3", "2", "67%"], ["Dash Bob", "1", "1", "100%"]])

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

    @freeze_time("2026-11-20 12:00:00")
    def test_customers_without_walk_ins(self):
        # Review F4: a till order without a customer is no customer: One and Two, as in test_customers.
        self.people()
        self.till_order("2026-11-12 10:00:00")
        panels = self.Report.tecbase_panels([("product_id", "in", (self.door + self.sensor).ids)], "customers")
        self.assertEqual([(row["label"], row["text"]) for row in panels[1]["rows"]], [("New customers this month", "1"), ("Returning customers", "1"), ("Repeat rate", "50%")])

    def test_views(self):
        action = self.env.ref("sale.action_order_report_all")
        self.assertEqual([mode for _view, mode in action.views], ["dashboard", "graph", "pivot", "list", "form"])
        for xmlid in ("sale.action_order_report_salesperson", "sale.action_order_report_products", "sale.action_order_report_customers"):
            with self.subTest(xmlid):
                self.assertEqual([mode for _view, mode in self.env.ref(xmlid).views], ["dashboard", "graph", "pivot"])
        self.assertEqual(self.env.ref("sale.action_order_report_products").views[1], [self.env.ref("sale.sale_report_graph_pie").id, "graph"])  # Odoo's own graph
        self.assertEqual(self.env["ir.ui.view"].get_view_info()["dashboard"]["display_name"], "Dashboard")


@tagged("post_install", "-at_install")
class TestCrmDashboard(TransactionCase):
    """CRM / Reporting / Pipeline, Leads and Activities (run 8b T-3): the panels and cards of crm.lead (by page) and crm.activity.report."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Lead = cls.env["crm.lead"]
        cls.new, cls.proposal, cls.won = cls.env["crm.stage"].create([
            {"name": "Dash New", "sequence": 1}, {"name": "Dash Proposal", "sequence": 2}, {"name": "Dash Won", "sequence": 3, "is_won": True},
        ])
        cls.whatsapp, cls.web = cls.env["utm.source"].create([{"name": "Dash WhatsApp"}, {"name": "Dash Web"}])
        cls.price, cls.timing = cls.env["crm.lost.reason"].create([{"name": "Dash Price"}, {"name": "Dash Timing"}])
        cls.seller = new_test_user(cls.env, login="dash_crm_seller", groups="base.group_user,sales_team.group_sale_salesman")
        cls.clerk = new_test_user(cls.env, login="dash_crm_clerk", groups="base.group_user")

    def lead(self, name, created, **values):
        lead = self.Lead.create({"name": name, **values})
        self.env.cr.execute("UPDATE crm_lead SET create_date = %s WHERE id = %s", [created, lead.id])  # Odoo stamps the database's time
        lead.invalidate_recordset(["create_date"])
        return lead

    def won_on(self, lead, day):
        with freeze_time(day):
            lead.stage_id = self.won
        self.env.flush_all()

    def pipeline(self):
        opportunity = {"type": "opportunity", "user_id": self.env.ref("base.user_admin").id}
        self.lead("Pipe A", "2026-11-02 10:00:00", stage_id=self.new.id, expected_revenue=1000, source_id=self.whatsapp.id, **opportunity)
        self.lead("Pipe B", "2026-11-03 10:00:00", stage_id=self.proposal.id, expected_revenue=3000, source_id=self.whatsapp.id, **{**opportunity, "user_id": self.seller.id})
        self.won_on(self.lead("Pipe C", "2026-10-01 10:00:00", stage_id=self.proposal.id, expected_revenue=5000, source_id=self.web.id, **opportunity), "2026-10-11 10:00:00")
        self.won_on(self.lead("Pipe F", "2026-11-01 10:00:00", stage_id=self.new.id, expected_revenue=2000, source_id=self.web.id, **opportunity), "2026-11-05 10:00:00")
        self.won_on(self.lead("Pipe E", "2026-01-01 10:00:00", stage_id=self.new.id, expected_revenue=6000, source_id=self.whatsapp.id, **opportunity), "2026-03-01 10:00:00")
        lost = self.lead("Pipe D", "2026-10-01 10:00:00", stage_id=self.new.id, expected_revenue=4000, source_id=self.web.id, **opportunity)
        with freeze_time("2026-11-01 10:00:00"):
            lost.action_set_lost()
        self.env.flush_all()

    @freeze_time("2026-11-20 12:00:00")
    def test_pipeline(self):
        self.pipeline()
        domain = [("type", "=", "opportunity"), ("name", "like", "Pipe ")]  # the menu's search; D is lost, so archived, and out of it
        money = self.env.company.currency_id.format
        cards = {card["key"]: (card["value"], card["note"]) for card in self.Lead.tecbase_figures(domain, "pipeline")}
        # A, B, C, F, E: 17,000 in 5. Closed in the last 90 days (since Aug 22): C in 10 days, F in 4, D (lost) in 31; E (won in March) is out.
        self.assertEqual(cards, {
            "opportunities": ("5", ""), "expected": (money(17000), ""), "average": (money(3400), ""), "days": ("10", "Median, last 90 days"),
        })
        [[days]] = self.Lead.with_context(active_test=False)._read_group([*domain, ("date_closed", ">=", "2026-08-22"), ("won_status", "in", ("won", "lost"))], [], ["day_close:array_agg"])
        self.assertEqual(sorted(days), [4, 10, 31])
        panels = self.Lead.tecbase_panels(domain, "pipeline")
        self.assertEqual([(panel["key"], panel["kind"], panel["title"]) for panel in panels], [
            ("stage", "bars", "Expected revenue by stage"), ("source", "bars", "Opportunities by source"), ("won", "columns", "Won revenue by month"),
        ])
        # The stages in their order, as the prototype; the months of the last 12 (E in March, C in October, F in November).
        self.assertEqual(rows(panels), {
            "stage": [("Dash New", 1000), ("Dash Proposal", 3000), ("Dash Won", 13000)],
            "source": [("Dash WhatsApp", 3), ("Dash Web", 2)],
            "won": year_of(Mar=6000, Oct=5000, Nov=2000),
        })
        self.assertEqual(rows(panels)["stage"], [(stage.display_name, amount) for stage, amount in self.Lead._read_group(domain, ["stage_id"], ["expected_revenue:sum_currency"])])
        self.assertEqual(rows(panels)["source"], [(source.display_name, n) for source, n in self.Lead._read_group(domain, ["source_id"], ["__count"], order="__count desc")])
        self.assertEqual([row["text"] for row in panels[0]["rows"]], [money(1000), money(3000), money(13000)])
        # A filter changes them; a salesman with his own documents gets his own (B).
        whatsapp = [*domain, ("source_id", "=", self.whatsapp.id)]
        self.assertEqual(rows(self.Lead.tecbase_panels(whatsapp, "pipeline"))["source"], [("Dash WhatsApp", 3)])
        own = self.Lead.with_user(self.seller)
        self.assertEqual(rows(own.tecbase_panels(domain, "pipeline")), {"stage": [("Dash Proposal", 3000)], "source": [("Dash WhatsApp", 1)], "won": []})
        self.assertEqual({card["key"]: card["value"] for card in own.tecbase_figures(domain, "pipeline")}, {"opportunities": "1", "expected": money(3000), "average": money(3000), "days": "—"})

    @freeze_time("2026-11-20 12:00:00")
    def test_leads(self):
        self.lead("Lead 1", "2026-11-03 10:00:00", source_id=self.whatsapp.id, type="opportunity", date_conversion="2026-11-04 10:00:00")
        self.lead("Lead 2", "2026-11-05 10:00:00", source_id=self.whatsapp.id)
        self.lead("Lead 3", "2026-10-10 10:00:00", source_id=self.web.id, type="opportunity", date_conversion="2026-10-12 10:00:00")
        self.lead("Lead 4", "2026-10-15 10:00:00", source_id=self.web.id).action_set_lost(lost_reason_id=self.price.id)
        self.lead("Lead 5", "2026-09-01 10:00:00").action_set_lost(lost_reason_id=self.price.id)
        self.lead("Lead 6", "2026-11-10 10:00:00", source_id=self.whatsapp.id).action_set_lost(lost_reason_id=self.timing.id)
        self.env.flush_all()
        domain = ["|", ("active", "=", True), ("active", "=", False), ("name", "like", "Lead ")]  # the menu's filters Active and Inactive
        cards = {card["key"]: (card["value"], card["note"]) for card in self.Lead.tecbase_figures(domain, "leads")}
        # November: 1, 2 and 6; 1 and 3 converted, 2 of 6; 4, 5 and 6 lost, twice for the price.
        self.assertEqual(cards, {"new": ("3", "November"), "converted": ("33%", "To opportunity"), "lost": ("3", "Mostly Dash Price")})
        panels = self.Lead.tecbase_panels(domain, "leads")
        self.assertEqual([(panel["key"], panel["kind"], panel["title"]) for panel in panels], [("month", "columns", "Leads by month"), ("source", "bars", "Conversion by source")])
        # Web: 1 of 2 converted; WhatsApp: 1 of 3; no source: 0 of 1.
        self.assertEqual(rows(panels), {"month": year_of(Sep=1, Oct=2, Nov=3), "source": [("Dash Web", 1 / 2), ("Dash WhatsApp", 1 / 3), ("None", 0)]})
        self.assertEqual([row["text"] for row in panels[0]["rows"]][-4:], ["0", "1", "2", "3"])
        self.assertEqual([row["text"] for row in panels[1]["rows"]], ["50%", "33%", "0%"])
        odoo = {source.display_name if source else "None": (converted, n) for source, n, converted in self.Lead._read_group(domain, ["source_id"], ["__count", "date_conversion:count"])}
        self.assertEqual(odoo, {"Dash Web": (1, 2), "Dash WhatsApp": (1, 3), "None": (0, 1)})
        self.assertEqual([n for _month, n in self.Lead._read_group(domain, ["create_date:month"], ["__count"])], [1, 2, 3])
        # A filter changes them.
        web = [*domain, ("source_id", "=", self.web.id)]
        self.assertEqual({card["key"]: card["value"] for card in self.Lead.tecbase_figures(web, "leads")}, {"new": "0", "converted": "50%", "lost": "1"})

    def activities(self):
        """Two leads, one of the seller; activities done by Ann and Bob, and two still to do."""
        ann, bob = self.env["res.partner"].create([{"name": "Dash Ann"}, {"name": "Dash Bob"}])
        mine = self.lead("Act Admin", "2026-10-01 10:00:00", user_id=self.env.ref("base.user_admin").id)
        his = self.lead("Act Seller", "2026-10-01 10:00:00", user_id=self.seller.id)
        call, email, todo = (self.env.ref(f"mail.mail_activity_data_{kind}") for kind in ("call", "email", "todo"))
        self.env["mail.message"].create([
            {"model": "crm.lead", "res_id": lead.id, "message_type": "notification", "mail_activity_type_id": kind.id, "author_id": author.id, "date": day}
            for lead, kind, author, day in (
                (mine, call, ann, "2026-11-05 10:00:00"), (mine, call, ann, "2026-11-10 10:00:00"), (mine, call, ann, "2026-10-20 10:00:00"),
                (his, todo, bob, "2026-11-12 10:00:00"), (his, todo, bob, "2026-11-13 10:00:00"), (his, email, ann, "2026-11-14 10:00:00"),
            )
        ])
        mine.activity_schedule("mail.mail_activity_data_call", date_deadline="2026-11-01", user_id=self.env.ref("base.user_admin").id)  # overdue
        mine.activity_schedule("mail.mail_activity_data_call", date_deadline="2026-11-25", user_id=self.env.ref("base.user_admin").id)
        his.activity_schedule("mail.mail_activity_data_todo", date_deadline="2026-11-20", user_id=self.seller.id)  # today: planned
        self.env.flush_all()
        return [("lead_id", "in", (mine + his).ids)]

    @freeze_time("2026-11-20 12:00:00")
    def test_activities(self):
        domain = self.activities()
        Report = self.env["crm.activity.report"]
        cards = {card["key"]: (card["value"], card["tone"]) for card in Report.tecbase_figures(domain)}
        self.assertEqual(cards, {"done": ("5", False), "overdue": ("1", "bad"), "planned": ("2", False)})
        panels = Report.tecbase_panels(domain, "activities")
        self.assertEqual([(panel["key"], panel["kind"], panel["title"]) for panel in panels], [("person", "bars", "Done by person"), ("type", "bars", "By type")])
        self.assertEqual(rows(panels), {"person": [("Dash Ann", 4), ("Dash Bob", 2)], "type": [("Call", 3), ("To-Do", 2), ("Email", 1)]})
        self.assertEqual(rows(panels)["person"], [(author.display_name, n) for author, n in Report._read_group(domain, ["author_id"], ["__count"], order="__count desc")])
        self.assertEqual(rows(panels)["type"], [(kind.display_name, n) for kind, n in Report._read_group(domain, ["mail_activity_type_id"], ["__count"], order="__count desc")])
        # A filter changes them.
        self.assertEqual(rows(Report.tecbase_panels([*domain, ("author_id.name", "=", "Dash Bob")], "activities"))["type"], [("To-Do", 2)])

    @freeze_time("2026-11-20 12:00:00")
    def test_rights(self):
        # Failure path: a salesman with his own documents gets only his own leads and activities; a user without CRM rights gets an access error.
        domain = self.activities()
        Report = self.env["crm.activity.report"].with_user(self.seller)
        self.assertEqual(rows(Report.tecbase_panels(domain, "activities")), {"person": [("Dash Bob", 2), ("Dash Ann", 1)], "type": [("To-Do", 2), ("Email", 1)]})
        self.assertEqual({card["key"]: card["value"] for card in Report.tecbase_figures(domain)}, {"done": "3", "overdue": "0", "planned": "1"})
        leads = [("name", "like", "Act ")]
        self.assertEqual(rows(self.Lead.with_user(self.seller).tecbase_panels(leads, "leads"))["month"], year_of(Oct=1))
        for model, method, args in (
            ("crm.lead", "tecbase_figures", (leads, "pipeline")), ("crm.lead", "tecbase_figures", (leads, "leads")),
            ("crm.lead", "tecbase_panels", (leads, "pipeline")), ("crm.lead", "tecbase_panels", (leads, "leads")),
            ("crm.activity.report", "tecbase_figures", (domain,)), ("crm.activity.report", "tecbase_panels", (domain, "activities")),
        ):
            with self.subTest(model, method=method, args=args), self.assertRaises(AccessError):
                getattr(self.env[model].with_user(self.clerk), method)(*args)

    def test_views(self):
        for xmlid in ("crm.crm_opportunity_report_action", "crm.crm_opportunity_report_action_lead", "crm.crm_activity_report_action"):
            with self.subTest(xmlid):
                self.assertEqual([mode for _view, mode in self.env.ref(xmlid).views][:3], ["dashboard", "graph", "pivot"])
        # Odoo's own graph and pivot stay.
        self.assertEqual(self.env.ref("crm.crm_opportunity_report_action").views[1:3], [
            [self.env.ref("crm.crm_opportunity_report_view_graph").id, "graph"], [self.env.ref("crm.crm_opportunity_report_view_pivot").id, "pivot"],
        ])


@tagged("post_install", "-at_install")
class TestSupplyDashboard(TransactionCase):
    """Purchase / Reporting / Purchase and Vendor Performance, Inventory / Reporting / Moves Analysis (run 8b T-4)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        operators, glass = cls.env["product.category"].create([{"name": "Dash Operators"}, {"name": "Dash Glass"}])
        Product = cls.env["product.product"]
        cls.operator = Product.create({"name": "Dash Operator", "categ_id": operators.id, "is_storable": True, "supplier_taxes_id": False})
        cls.glass = Product.create({"name": "Dash Pane", "categ_id": glass.id, "is_storable": True, "supplier_taxes_id": False})
        cls.gilgen, cls.klang = cls.env["res.partner"].create([{"name": "Dash Gilgen"}, {"name": "Dash Klang"}])
        cls.clerk = new_test_user(cls.env, login="dash_supply_clerk", groups="base.group_user")

    def order(self, vendor, day, lines, confirm=True):
        """A purchase order of the day; each line (product, quantity, price, days to its planned date)."""
        order = self.env["purchase.order"].create({"partner_id": vendor.id, "order_line": [
            Command.create({"product_id": product.id, "product_qty": qty, "price_unit": price}) for product, qty, price, _days in lines
        ]})
        if confirm:
            order.button_confirm()
        order.date_order = day
        for line, (_product, _qty, _price, days) in zip(order.order_line, lines):
            line.date_planned = fields.Datetime.from_string(day) + timedelta(days=days)
        self.env.flush_all()
        return order

    @freeze_time("2026-11-20 12:00:00")
    def test_purchase(self):
        self.order(self.gilgen, "2026-11-05 10:00:00", [(self.operator, 2, 1000, 4)])
        self.order(self.klang, "2026-11-10 10:00:00", [(self.glass, 3, 100, 2)])
        self.order(self.gilgen, "2026-10-05 10:00:00", [(self.operator, 1, 1000, 6), (self.glass, 1, 100, 6)])
        self.order(self.klang, "2026-11-11 10:00:00", [(self.operator, 1, 1000, 1)], confirm=False)  # a request: out of the menu's filter
        Report = self.env["purchase.report"]
        domain = [("product_id", "in", (self.operator + self.glass).ids), ("state", "not in", ("draft", "sent", "cancel"))]
        money = self.env.company.currency_id.format
        cards = {card["key"]: (card["value"], card["note"]) for card in Report.tecbase_figures(domain)}
        # November: 2,000 and 300; 3 orders for 3,400; days to receive of the 4 lines: 4, 2, 6, 6.
        self.assertEqual(cards, {"spend": (money(2300), "November"), "orders": ("3", ""), "average": (money(3400 / 3), ""), "days": ("4.5", "")})
        [[days]] = Report._read_group(domain, [], ["delay_pass:avg"])
        self.assertEqual(days, 4.5)
        panels = Report.tecbase_panels(domain, "purchase")
        self.assertEqual([(panel["key"], panel["kind"], panel["title"], panel["wide"]) for panel in panels], [
            ("month", "columns", "Spend by month", True), ("vendor", "bars", "By vendor", False), ("category", "bars", "By category", False),
        ])
        self.assertEqual(rows(panels), {
            "month": year_of(Oct=1100, Nov=2300), "vendor": [("Dash Gilgen", 3100), ("Dash Klang", 300)], "category": [("Dash Operators", 3000), ("Dash Glass", 400)],
        })
        for key, groupby in (("vendor", "partner_id"), ("category", "category_id")):
            found = Report._read_group(domain, [groupby], ["price_total:sum"], order="price_total:sum desc")
            self.assertEqual(rows(panels)[key], [(group.display_name, amount) for group, amount in found])
        # A filter changes them.
        klang = [*domain, ("partner_id", "=", self.klang.id)]
        self.assertEqual(rows(Report.tecbase_panels(klang, "purchase")), {"month": year_of(Nov=300), "vendor": [("Dash Klang", 300)], "category": [("Dash Glass", 300)]})

    def receive(self, order, day, promised):
        order.order_line.date_promised = promised
        with freeze_time(day):
            picking = order.picking_ids
            for move in picking.move_ids:
                move.quantity = move.product_uom_qty
            picking.move_ids.picked = True
            picking.button_validate()
        self.assertEqual(picking.state, "done")

    @freeze_time("2026-11-20 12:00:00")
    def test_vendors(self):
        self.receive(self.order(self.gilgen, "2026-11-01 10:00:00", [(self.operator, 10, 100, 9)]), "2026-11-08 10:00:00", "2026-11-10 10:00:00")  # on time
        self.receive(self.order(self.gilgen, "2026-11-01 10:00:00", [(self.operator, 10, 100, 4)]), "2026-11-08 10:00:00", "2026-11-05 10:00:00")  # late
        self.receive(self.order(self.klang, "2026-11-01 10:00:00", [(self.glass, 4, 100, 14)]), "2026-11-12 10:00:00", "2026-11-15 10:00:00")
        # A vendor whose only line went down to 0 after its confirmation: Odoo's rate leaves it out (no quantity), and so does the scorecard.
        zero = self.env["res.partner"].create({"name": "Dash Zero"})
        self.order(zero, "2026-11-01 10:00:00", [(self.glass, 5, 100, 3)]).order_line.product_qty = 0
        self.env.flush_all()
        Report = self.env["vendor.delay.report"]
        self.assertEqual(Report.search_count([("partner_id", "=", zero.id)]), 1)
        self.assertEqual(Report._read_group([("partner_id", "=", zero.id)], ["partner_id"], ["on_time_rate:sum"]), [])
        domain = [("partner_id", "in", (self.gilgen + self.klang + zero).ids)]
        [table] = Report.tecbase_panels(domain, "vendors")
        self.assertEqual((table["key"], table["kind"], table["title"]), ("vendors", "table", "Vendor scorecard"))
        self.assertEqual([column["label"] for column in table["columns"]], ["Vendor", "On time", "Orders"])
        # Gilgen: 10 of 20 on time, 2 orders; Klang: 4 of 4, 1 order. The most orders first.
        self.assertEqual(table["rows"], [["Dash Gilgen", "50%", "2"], ["Dash Klang", "100%", "1"]])
        self.assertEqual({vendor.display_name: rate for vendor, rate in Report._read_group(domain, ["partner_id"], ["on_time_rate:sum"])}, {"Dash Gilgen": 50, "Dash Klang": 100})
        self.assertEqual(Report.tecbase_panels([*domain, ("partner_id", "=", self.klang.id)], "vendors")[0]["rows"], [["Dash Klang", "100%", "1"]])

    def transfer(self, operation, qty, day):
        places = {"location_id": operation.default_location_src_id.id, "location_dest_id": operation.default_location_dest_id.id}
        with freeze_time(day):
            picking = self.env["stock.picking"].create({"picking_type_id": operation.id, **places, "move_ids": [
                Command.create({"product_id": self.operator.id, "product_uom_qty": qty, **places}),
            ]})
            picking.action_confirm()
            picking.move_ids.quantity = qty
            picking.move_ids.picked = True
            picking.button_validate()
        self.assertEqual(picking.state, "done")

    @freeze_time("2026-11-20 12:00:00")
    def test_moves(self):
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.env.company.id)], limit=1)
        receipts, deliveries = warehouse.in_type_id, warehouse.out_type_id
        self.transfer(receipts, 5, "2026-10-15 10:00:00")
        self.transfer(receipts, 10, "2026-11-03 10:00:00")
        self.transfer(deliveries, 4, "2026-11-10 10:00:00")
        self.transfer(deliveries, 2, "2026-11-12 10:00:00")
        Move = self.env["stock.move"]
        domain = [("product_id", "=", self.operator.id), ("state", "=", "done")]  # the menu's filter Done
        cards = {card["key"]: (card["value"], card["note"]) for card in Move.tecbase_figures(domain)}
        self.assertEqual(cards, {"moves": ("3", ""), "delivered": ("6", "November so far"), "received": ("10", "")})
        panels = Move.tecbase_panels(domain, "moves")
        self.assertEqual([(panel["key"], panel["kind"], panel["title"]) for panel in panels], [("type", "bars", "Moves this month by type"), ("month", "columns", "Units moved by month")])
        self.assertEqual(rows(panels), {"type": [(deliveries.display_name, 2), (receipts.display_name, 1)], "month": year_of(Oct=5, Nov=16)})
        self.assertEqual([row["text"] for row in panels[1]["rows"]][-3:], ["0", "5", "16"])
        self.assertEqual([qty for _month, qty in Move._read_group(domain, ["date:month"], ["product_qty:sum"])], [5, 16])
        self.assertEqual(Move._read_group([*domain, ("date", ">=", "2026-11-01")], ["picking_type_id"], ["__count"], order="__count desc"), [(deliveries, 2), (receipts, 1)])
        # A filter changes them.
        self.assertEqual(rows(Move.tecbase_panels([*domain, ("picking_type_id", "=", receipts.id)], "moves")), {"type": [(receipts.display_name, 1)], "month": year_of(Oct=5, Nov=10)})

    def test_rights(self):
        # Failure path: a user without purchase rights, and one without stock rights, gets an access error.
        for model, method, args in (
            ("purchase.report", "tecbase_figures", ([],)), ("purchase.report", "tecbase_panels", ([], "purchase")),
            ("vendor.delay.report", "tecbase_panels", ([], "vendors")),
            ("stock.move", "tecbase_figures", ([],)), ("stock.move", "tecbase_panels", ([], "moves")),
        ):
            with self.subTest(model, method=method), self.assertRaises(AccessError):
                getattr(self.env[model].with_user(self.clerk), method)(*args)
        buyer = new_test_user(self.env, login="dash_buyer", groups="base.group_user,purchase.group_purchase_user")
        self.assertEqual(self.env["purchase.report"].with_user(buyer).tecbase_panels([("id", "=", 0)], "purchase")[1]["rows"], [])  # with the rights: no error

    def test_views(self):
        for xmlid, modes in (
            ("purchase.action_purchase_order_report_all", ["dashboard", "graph", "pivot"]),
            ("purchase_stock.action_purchase_vendor_delay_report", ["dashboard", "graph"]),
            ("stock.stock_move_action", ["dashboard", "pivot", "list"]),
        ):
            with self.subTest(xmlid):
                self.assertEqual([mode for _view, mode in self.env.ref(xmlid).views][:len(modes)], modes)
        self.assertEqual(self.env.ref("stock.stock_move_action").mobile_view_mode, "dashboard")  # it has a kanban, which a phone opens first


@tagged("post_install", "-at_install")
class TestPosDashboard(CommonPosTest):
    """Point of Sale / Reporting / Orders and the tills' board (run 8b T-5)."""

    def setUp(self):
        super().setUp()
        drinks, food = self.env["product.category"].create([{"name": "Dash Drinks"}, {"name": "Dash Food"}])
        Product = self.env["product.product"]
        self.kopi = Product.create({"name": "Dash Kopi", "list_price": 10, "categ_id": drinks.id, "available_in_pos": True, "taxes_id": []})
        self.roti = Product.create({"name": "Dash Roti", "list_price": 4, "categ_id": food.id, "available_in_pos": True, "taxes_id": []})
        self.till = self.pos_config_usd
        self.money = self.env.company.currency_id.format

    def sell(self, now, *lines):
        with freeze_time(now):
            order, _refund = self.create_backend_pos_order({
                "pos_config": self.till, "line_data": [{"product_id": product.id, "qty": qty} for product, qty in lines],
                "payment_data": [{"payment_method_id": self.cash_payment_method.id}],
            })
        return order

    def sales(self):
        self.sell("2026-02-27 03:00:00", (self.kopi, 1))  # last month
        self.sell("2026-03-08 03:00:00", (self.kopi, 2))
        self.sell("2026-03-09 03:00:00", (self.roti, 1))
        self.sell("2026-03-10 03:00:00", (self.kopi, 1), (self.roti, 2))  # 11:00 of the user (Kuala Lumpur)
        self.sell("2026-03-10 06:30:00", (self.kopi, 3))  # 14:30
        self.env.flush_all()

    @freeze_time("2026-03-10 08:00:00")
    def test_orders_analysis(self):
        self.sales()
        Report = self.env["report.pos.order"].with_context(tz=KL)
        domain = [("product_id", "in", (self.kopi + self.roti).ids), ("state", "!=", "cancel")]  # the menu's filter Not Cancelled
        cards = {card["key"]: (card["value"], card["note"]) for card in Report.tecbase_figures(domain)}
        # March: 20, 4, 18 and 30 in 4 orders.
        self.assertEqual(cards, {"month": (self.money(72), "March"), "orders": ("4", ""), "basket": (self.money(18), "")})
        panels = Report.tecbase_panels(domain, "orders")
        self.assertEqual([(panel["key"], panel["kind"], panel["title"], panel["wide"]) for panel in panels], [
            ("day", "columns", "Sales by day", True), ("category", "bars", "By category", False), ("cashier", "bars", "By cashier", False),
        ])
        # The days: the last 7 (no date in the search); the bars: every order of the search, February's too.
        self.assertEqual(rows(panels), {
            "day": [("4 Mar", 0), ("5 Mar", 0), ("6 Mar", 0), ("7 Mar", 0), ("8 Mar", 20), ("9 Mar", 4), ("10 Mar", 48)],  # the last 7 days, 0 without a sale (review F7)
            "category": [("Dash Drinks", 70), ("Dash Food", 12)],
            "cashier": [(self.env.user.display_name, 82)],
        })
        self.assertEqual([amount for _day, amount in Report._read_group([*domain, ("date", ">=", "2026-03-03 16:00:00")], ["date:day"], ["price_total:sum"])], [20, 4, 48])
        self.assertEqual(rows(panels)["category"], [(category.display_name, amount) for category, amount in Report._read_group(domain, ["product_categ_id"], ["price_total:sum"], order="price_total:sum desc")])
        # A date in the search: its days; a filter changes every panel.
        food = [*domain, ("product_id", "=", self.roti.id), ("date", ">=", "2026-02-01")]
        food = rows(Report.tecbase_panels(food, "orders"))
        self.assertEqual({key: value for key, value in food.items() if key != "day"}, {"category": [("Dash Food", 12)], "cashier": [(self.env.user.display_name, 12)]})
        # 1 February to 10 March: 38 days.
        self.assertEqual((len(food["day"]), food["day"][0], food["day"][-1]), (38, ("1 Feb", 0), ("10 Mar", 8)))
        self.assertEqual([day for day in food["day"] if day[1]], [("9 Mar", 4), ("10 Mar", 8)])

    @freeze_time("2026-03-10 08:00:00")
    def test_today(self):
        self.sales()
        with freeze_time("2026-03-10 07:00:00"):  # 15:00: an order not paid yet stays out
            self.create_backend_pos_order({"pos_config": self.till, "line_data": [{"product_id": self.roti.id, "qty": 9}]})
        # Review F11: the user's day, not UTC's: 07:00 of today in Kuala Lumpur is in, 01:00 of tomorrow is out.
        self.sell("2026-03-09 23:00:00", (self.roti, 1))
        self.sell("2026-03-10 17:00:00", (self.roti, 5))
        self.env.flush_all()
        Till = self.env["pos.config"].with_context(tz=KL)
        panels = Till.tecbase_panels([], "today")
        self.assertEqual([(panel["key"], panel["kind"], panel["title"]) for panel in panels], [("hour", "columns", "Sales today by hour"), ("products", "bars", "Top products today")])
        # Today's paid orders: 4 at 07:00, 18 at 11:00 and 30 at 14:30; 4 kopi and 3 roti.
        self.assertEqual(rows(panels), {"hour": [("7", 4), ("11", 18), ("2", 30)], "products": [("Dash Kopi", 4), ("Dash Roti", 3)]})
        self.assertEqual([row["text"] for row in panels[0]["rows"]], [self.money(4), self.money(18), self.money(30)])
        paid = [("state", "in", ("paid", "done")), ("date_order", ">=", "2026-03-09 16:00:00"), ("date_order", "<", "2026-03-10 16:00:00")]
        self.assertEqual([amount for _hour, amount in self.env["pos.order"].with_context(tz=KL)._read_group(paid, ["date_order:hour"], ["amount_total:sum"])], [4, 18, 30])
        self.assertEqual(self.env["pos.order.line"]._read_group([("order_id.state", "in", ("paid", "done")), ("order_id.date_order", ">=", "2026-03-09 16:00:00"), ("order_id.date_order", "<", "2026-03-10 16:00:00")],
                                                                 ["product_id"], ["qty:sum"], order="qty:sum desc"), [(self.kopi, 4), (self.roti, 3)])
        # Another till's search leaves these out.
        self.assertEqual(rows(Till.tecbase_panels([("id", "=", self.pos_config_eur.id)], "today")), {"hour": [], "products": []})

    @freeze_time("2026-03-10 08:00:00")
    def test_rights(self):
        # Failure path: a user without Point of Sale rights gets an access error; a till user of one company does not get another company's orders.
        self.sales()
        other = self.sell("2026-03-10 05:00:00", (self.kopi, 5))  # 13:00, moved to another company below
        branch = self.env["res.company"].create({"name": "Dash Branch"})
        self.env.flush_all()
        for table in ("pos_order", "pos_order_line"):
            self.env.cr.execute(f"UPDATE {table} SET company_id = %s WHERE {'id' if table == 'pos_order' else 'order_id'} = %s", [branch.id, other.id])
        self.env.invalidate_all()
        cashier = new_test_user(self.env, login="dash_cashier", groups="base.group_user,point_of_sale.group_pos_user", company_id=self.env.company.id, company_ids=[Command.set(self.env.company.ids)])
        mine = rows(self.env["pos.config"].with_user(cashier).with_context(tz=KL).tecbase_panels([], "today"))
        self.assertEqual(mine, {"hour": [("11", 18), ("2", 30)], "products": [("Dash Kopi", 4), ("Dash Roti", 2)]})
        report = rows(self.env["report.pos.order"].with_user(cashier).with_context(tz=KL).tecbase_panels([("product_id", "in", (self.kopi + self.roti).ids)], "orders"))
        self.assertEqual(report["category"], [("Dash Drinks", 70), ("Dash Food", 12)])
        self.assertEqual(rows(self.env["pos.config"].with_context(tz=KL).tecbase_panels([], "today"))["hour"], [("11", 18), ("1", 50), ("2", 30)])  # all companies: 13:00 too
        clerk = new_test_user(self.env, login="dash_pos_clerk", groups="base.group_user")
        for model, method, args in (("pos.config", "tecbase_panels", ([], "today")), ("report.pos.order", "tecbase_figures", ([],)), ("report.pos.order", "tecbase_panels", ([], "orders"))):
            with self.subTest(model, method=method), self.assertRaises(AccessError):
                getattr(self.env[model].with_user(clerk), method)(*args)

    def test_views(self):
        self.assertEqual([mode for _view, mode in self.env.ref("point_of_sale.action_report_pos_order_all").views], ["dashboard", "graph", "pivot"])


@tagged("post_install", "-at_install")
class TestFinanceDashboard(TransactionCase):
    """Invoicing / Reporting: Invoice Analysis, Cashflow Analysis and the Analytic Report (run 8b T-6)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        doors, sensors = cls.env["product.category"].create([{"name": "Dash Doors"}, {"name": "Dash Sensors"}])
        Product = cls.env["product.product"]
        cls.door = Product.create({"name": "Dash Door", "categ_id": doors.id, "taxes_id": False})
        cls.sensor = Product.create({"name": "Dash Sensor", "categ_id": sensors.id, "taxes_id": False})
        cls.counter, cls.online = cls.env["crm.team"].create([{"name": "Dash Counter"}, {"name": "Dash Online"}])
        cls.customer = cls.env["res.partner"].create({"name": "Dash Customer"})
        cls.clerk = new_test_user(cls.env, login="dash_finance_clerk", groups="base.group_user")

    def invoice(self, day, team, lines, move_type="out_invoice", post=True):
        move = self.env["account.move"].create({
            "move_type": move_type, "partner_id": self.customer.id, "invoice_date": day, "team_id": team.id,
            "invoice_line_ids": [Command.create({"product_id": product.id, "price_unit": price, "tax_ids": False}) for product, price in lines],
        })
        if post:
            move.action_post()
        return move

    @freeze_time("2026-11-20 12:00:00")
    def test_invoice_analysis(self):
        self.invoice("2026-11-03", self.counter, [(self.door, 1000)])
        self.invoice("2026-11-10", self.online, [(self.sensor, 300), (self.door, 1000)])
        self.invoice("2026-10-05", self.counter, [(self.door, 2000)])
        self.invoice("2026-11-12", self.online, [(self.sensor, 100)], move_type="out_refund")
        self.invoice("2026-11-15", self.counter, [(self.door, 5000)], post=False)  # a draft: out of the menu's filter Invoiced
        self.env.flush_all()
        Report = self.env["account.invoice.report"]
        domain = [("product_id", "in", (self.door + self.sensor).ids), ("state", "not in", ("draft", "cancel")), ("move_type", "in", ("out_invoice", "out_refund"))]
        money = self.env.company.currency_id.format
        cards = {card["key"]: (card["label"], card["value"], card["note"], card["tone"]) for card in Report.tecbase_figures(domain)}
        # November: 1,000 + 1,300 - 100 = 2,200 in 2 invoices and 1 credit note of 100; October 2,000: 10 % more.
        self.assertEqual(cards, {
            "invoiced": ("Invoiced, November", money(2200), "10% on October", "good"), "invoices": ("Invoices", "2", "", False),
            "average": ("Average invoice", money(1150), "", False), "refunds": ("Credit notes", money(100), "1 note", False),  # the 2 invoices' own 2,300 (review F8)
        })
        panels = Report.tecbase_panels(domain, "invoices")
        self.assertEqual([(panel["key"], panel["kind"], panel["title"], panel["wide"]) for panel in panels], [
            ("month", "columns", "Invoiced by month", True), ("category", "bars", "By product category", False), ("team", "bars", "By sales team", False),
        ])
        self.assertEqual(rows(panels), {
            "month": year_of(Oct=2000, Nov=2200), "category": [("Dash Doors", 4000), ("Dash Sensors", 200)], "team": [("Dash Counter", 3000), ("Dash Online", 1200)],
        })
        self.assertEqual(rows(panels)["category"], [(category.display_name, amount) for category, amount in Report._read_group(domain, ["product_categ_id"], ["price_subtotal:sum"], order="price_subtotal:sum desc")])
        self.assertEqual(rows(panels)["team"], [(team.display_name, amount) for team, amount in Report._read_group(domain, ["move_id.team_id"], ["price_subtotal:sum"], order="price_subtotal:sum desc")])
        # A filter changes them.
        counter = [*domain, ("move_id.team_id", "=", self.counter.id)]
        self.assertEqual(rows(Report.tecbase_panels(counter, "invoices")), {"month": year_of(Oct=2000, Nov=1000), "category": [("Dash Doors", 3000)], "team": [("Dash Counter", 3000)]})

    @freeze_time("2026-11-20 12:00:00")
    def test_change_after_a_negative_month(self):
        # Review F5: October's credit note is bigger than its invoice; no change on a month below 0.
        self.invoice("2026-10-05", self.counter, [(self.door, 1000)])
        self.invoice("2026-10-06", self.counter, [(self.door, 3000)], move_type="out_refund")
        self.invoice("2026-11-03", self.counter, [(self.door, 1000)])
        self.env.flush_all()
        domain = [("product_id", "in", (self.door + self.sensor).ids), ("state", "not in", ("draft", "cancel"))]
        [invoiced] = [card for card in self.env["account.invoice.report"].tecbase_figures(domain) if card["key"] == "invoiced"]
        self.assertEqual((invoiced["value"], invoiced["note"], invoiced["tone"]), (self.env.company.currency_id.format(1000), "", False))

    @freeze_time("2026-11-20 12:00:00")
    def test_cashflow(self):
        bank = self.env["account.journal"].search([("type", "=", "bank"), ("company_id", "=", self.env.company.id)], limit=1)
        self.env["account.bank.statement.line"].create([
            {"journal_id": bank.id, "date": day, "amount": amount, "payment_ref": "Dash"} for day, amount in (
                ("2026-10-05", 500), ("2026-10-20", -200), ("2026-11-03", 1000), ("2026-11-10", -300),
            )
        ])
        Line = self.env["account.bank.statement.line"]
        domain = [("payment_ref", "=", "Dash"), ("journal_id.type", "in", ("bank", "cash", "credit"))]
        [panel] = Line.tecbase_panels(domain, "cashflow")
        self.assertEqual((panel["key"], panel["kind"], panel["title"]), ("month", "columns", "Cash in and out"))
        # What came in less what went out, each month.
        self.assertEqual(rows([panel]), {"month": year_of(Oct=300, Nov=700)})
        self.assertEqual([amount for _month, amount in Line._read_group(domain, ["date:month"], ["amount:sum"])], [300, 700])
        self.assertEqual(rows(Line.tecbase_panels([*domain, ("amount", ">", 0)], "cashflow")), {"month": year_of(Oct=500, Nov=1000)})

    @freeze_time("2026-11-20 12:00:00")
    def test_analytic(self):
        Plan = self.env["account.analytic.plan"]
        channel, product_line = Plan.create([{"name": "Dash Channel"}, {"name": "Dash Product line"}])
        counter, online, doors = self.env["account.analytic.account"].create([
            {"name": "Dash Counter", "plan_id": channel.id}, {"name": "Dash Online", "plan_id": channel.id}, {"name": "Dash Doors", "plan_id": product_line.id},
        ])
        self.env["account.analytic.line"].create([
            {"name": "Dash", "date": day, "amount": amount, account.plan_id._column_name(): account.id} for account, day, amount in (
                (counter, "2026-11-03", 1000), (counter, "2026-11-04", -400), (counter, "2026-10-04", 500), (online, "2026-11-05", 300),
                (doors, "2026-11-06", 800), (doors, "2026-11-07", -200),
            )
        ])
        Line = self.env["account.analytic.line"]
        money = self.env.company.currency_id.format
        panels = Line.tecbase_panels([("name", "=", "Dash")], "analytic")
        # This month, then the month before; a table per plan, each margin the revenue plus the cost, and a total.
        self.assertEqual([(panel["kind"], panel["title"]) for panel in panels], [
            ("table", "Dash Channel, November 2026"), ("table", "Dash Product line, November 2026"), ("table", "Dash Channel, October 2026"),
        ])
        self.assertEqual([column["label"] for column in panels[0]["columns"]], ["Analytic account", "Revenue", "Cost", "Margin"])
        # Review F9: the cost as the prototype's, a positive amount, and the margin the revenue less the cost; the last row is the total.
        self.assertEqual(panels[0]["rows"], [
            ["Dash Counter", money(1000), money(400), money(600)], ["Dash Online", money(300), money(0), money(300)], ["Total", money(1300), money(400), money(900)],
        ])
        self.assertEqual(panels[1]["rows"], [["Dash Doors", money(800), money(200), money(600)], ["Total", money(800), money(200), money(600)]])
        self.assertEqual(panels[2]["rows"], [["Dash Counter", money(500), money(0), money(500)], ["Total", money(500), money(0), money(500)]])
        self.assertEqual([panel["total"] for panel in panels], [True, True, True])
        november = [("name", "=", "Dash"), ("date", ">=", "2026-11-01"), (channel._column_name(), "!=", False)]
        self.assertEqual(dict(Line._read_group([*november, ("amount", ">", 0)], [channel._column_name()], ["amount:sum"])), {counter: 1000, online: 300})
        self.assertEqual(dict(Line._read_group([*november, ("amount", "<", 0)], [channel._column_name()], ["amount:sum"])), {counter: -400})

    @freeze_time("2026-11-20 12:00:00")
    def test_analytic_without_the_analytic_setting(self):
        # Review F1: an Invoicing administrator without Analytic Accounting may not read the plans; the page still shows the lines he may read.
        plan = self.env["account.analytic.plan"].create({"name": "Dash Channel"})
        counter = self.env["account.analytic.account"].create({"name": "Dash Counter", "plan_id": plan.id})
        self.env["account.analytic.line"].create([{"name": "Dash", "date": "2026-11-03", "amount": amount, plan._column_name(): counter.id} for amount in (1000, -400)])
        manager = new_test_user(self.env, login="dash_finance_manager", groups="base.group_user,account.group_account_manager",
                                company_id=self.env.company.id, company_ids=[Command.set(self.env.company.ids)])
        self.assertFalse(manager.has_group("analytic.group_analytic_accounting"))
        money = self.env.company.currency_id.format
        panels = self.env["account.analytic.line"].with_user(manager).tecbase_panels([("name", "=", "Dash")], "analytic")
        self.assertEqual([(panel["title"], panel["rows"]) for panel in panels], [
            ("Dash Channel, November 2026", [["Dash Counter", money(1000), money(400), money(600)], ["Total", money(1000), money(400), money(600)]]),
        ])

    def test_rights(self):
        for model, method, args in (
            ("account.invoice.report", "tecbase_figures", ([],)), ("account.invoice.report", "tecbase_panels", ([], "invoices")),
            ("account.bank.statement.line", "tecbase_panels", ([], "cashflow")), ("account.analytic.line", "tecbase_panels", ([], "analytic")),
        ):
            with self.subTest(model, method=method), self.assertRaises(AccessError):
                getattr(self.env[model].with_user(self.clerk), method)(*args)

    def test_views(self):
        for xmlid, modes in (
            ("account.action_account_invoice_report_all", ["dashboard", "graph", "pivot"]),
            ("account.action_account_cashflow_analysis", ["dashboard", "graph", "pivot"]),
            ("account.action_analytic_reporting", ["dashboard", "list"]),
            ("hr_expense.hr_expense_actions_all", ["dashboard", "graph", "pivot", "list"]),
        ):
            with self.subTest(xmlid):
                self.assertEqual([mode for _view, mode in self.env.ref(xmlid).views][:len(modes)], modes)


@tagged("post_install", "-at_install")
class TestExpenseDashboard(TestExpenseCommon):
    """Expenses / Reporting / Expenses Analysis (run 8b T-6): its cards and panels, with each user's rights."""

    def setUp(self):
        super().setUp()
        Product = self.env["product.product"]
        self.fuel, self.repairs = Product.create([{"name": "Dash Fuel", "can_be_expensed": True}, {"name": "Dash Repairs", "can_be_expensed": True}])
        other = self.env["hr.employee"].sudo().create({"name": "Dash Other", "expense_manager_id": self.expense_user_manager.id})  # without one, Odoo approves at once
        for employee, product, amount, day, submit in (
            (self.expense_employee, self.fuel, 100, "2026-11-05", True), (self.expense_employee, self.repairs, 50, "2026-11-10", False),
            (other, self.fuel, 30, "2026-11-12", True), (self.expense_employee, self.fuel, 20, "2026-10-02", False),
        ):
            expense = self.env["hr.expense"].create({"name": "Dash", "employee_id": employee.id, "product_id": product.id, "total_amount_currency": amount, "tax_ids": False, "date": day})
            if submit:
                expense.action_submit()
        self.env.flush_all()
        self.domain = [("product_id", "in", (self.fuel + self.repairs).ids)]

    def figures(self, user=None):
        Expense = self.env["hr.expense"].with_user(user or self.expense_user_manager)  # a manager sees everyone's
        cards = {card["key"]: (card["label"], card["value"], card["note"], card["tone"]) for card in Expense.tecbase_figures(self.domain, "analysis")}
        return cards, rows(Expense.tecbase_panels(self.domain, "analysis"))

    @freeze_time("2026-11-20 12:00:00")
    def test_analysis(self):
        money = self.env.company.currency_id.format
        cards, panels = self.figures()
        # November: 100, 50 and 30; submitted: 100 and 30; 200 in 4 expenses.
        self.assertEqual(cards, {
            "month": ("November", money(180), "", False), "waiting": ("Waiting approval", money(130), "2 expenses", "warn"), "average": ("Average claim", money(50), "", False),
        })
        self.assertEqual(panels, {"category": [("Dash Fuel", 150), ("Dash Repairs", 50)], "employee": [(self.expense_employee.name, 170), ("Dash Other", 30)]})
        Expense = self.env["hr.expense"].with_user(self.expense_user_manager)
        self.assertEqual(panels["category"], [(product.display_name, amount) for product, amount in Expense._read_group(self.domain, ["product_id"], ["total_amount:sum"], order="total_amount:sum desc")])
        self.assertEqual([title for title in (panel["title"] for panel in Expense.tecbase_panels(self.domain, "analysis"))], ["By category", "By employee"])
        # The figure cards of the employees' own screen stay Odoo's three amounts.
        self.assertEqual(len(Expense.tecbase_figures(self.domain)), 3)

    @freeze_time("2026-11-20 12:00:00")
    def test_rights(self):
        # Failure path: an employee gets only his own expenses; the Invoicing roles of run 8 (Administrator, Invoicing) get none (D15).
        money = self.env.company.currency_id.format
        cards, panels = self.figures(self.expense_user_employee)
        self.assertEqual({key: value for key, (_label, value, _note, _tone) in cards.items()}, {"month": money(150), "waiting": money(100), "average": money(170 / 3)})
        self.assertEqual(panels, {"category": [("Dash Fuel", 120), ("Dash Repairs", 50)], "employee": [(self.expense_employee.name, 170)]})
        for groups in ("account.group_account_manager", "account.group_account_invoice"):
            bookkeeper = new_test_user(self.env, login=f"dash_{groups}", groups=f"base.group_user,{groups}", company_id=self.env.company.id, company_ids=[Command.set(self.env.company.ids)])
            with self.subTest(groups):
                cards, panels = self.figures(bookkeeper)
                self.assertEqual({key: value for key, (_label, value, _note, _tone) in cards.items()}, {"month": money(0), "waiting": money(0), "average": "—"})
                self.assertEqual(panels, {"category": [], "employee": []})
