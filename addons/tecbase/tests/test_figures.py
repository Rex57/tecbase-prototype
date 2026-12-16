import json
from datetime import date, datetime, timedelta
from unittest.mock import patch

from freezegun import freeze_time

from odoo import Command
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.addons.point_of_sale.tests.common import CommonPosTest
from odoo.exceptions import AccessError
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

KL = "Asia/Kuala_Lumpur"  # UTC+8: 16:00 UTC is the user's midnight


def cards(model, domain):
    """{key: (value, note, tone)} of the figure cards; the stock value comes in a call of its own."""
    found = model.tecbase_figures(domain)
    if model._name == "stock.picking.type":
        found += model.tecbase_stock_value(domain)
    return {card["key"]: (card["value"], card["note"], card["tone"]) for card in found}


def values(model, domain):
    """{key: value} of the figure cards."""
    return {key: value for key, (value, _note, _tone) in cards(model, domain).items()}


def two_companies(case):
    """A second company whose currency is worth half of the first one's; returns it."""
    euro = case.env["res.currency"].create({"name": "FIG", "symbol": "F", "rounding": 0.01})
    case.env["res.currency.rate"].create({"name": "2020-01-01", "rate": 2, "currency_id": euro.id, "company_id": case.env.company.id})
    other = case.env["res.company"].create({"name": "Second Branch", "currency_id": euro.id})
    case.env["res.currency.rate"].create({"name": "2020-01-01", "rate": 0.5, "currency_id": case.env.company.currency_id.id, "company_id": other.id})
    case.env.user.company_ids += other
    return other


@tagged("post_install", "-at_install")
class TestCrmFigures(TransactionCase):
    def setUp(self):
        super().setUp()
        self.Lead = self.env["crm.lead"].with_context(tz=KL)
        self.domain = [("type", "=", "opportunity"), ("name", "like", "Figure")]

    def lead(self, revenue=0, probability=50, **vals):
        return self.Lead.create({"name": "Figure", "type": "opportunity", "expected_revenue": revenue, "probability": probability, "user_id": self.env.uid, **vals})

    def money(self, amount):
        return self.env.company.currency_id.format(amount)

    @freeze_time("2026-03-10 04:00:00")
    def test_figures(self):
        other = two_companies(self)
        self.lead(1000, 50, date_deadline="2026-03-31")
        self.lead(400, 25, date_deadline="2026-04-01")
        self.lead(600, 10, company_id=other.id, team_id=False, user_id=False, date_deadline="2026-03-01")  # worth 300
        self.Lead.create({"name": "Figure", "type": "lead", "expected_revenue": 9999})
        self.lead(5000).action_set_won()
        lost = self.lead(7000)
        lost.action_set_lost()
        self.assertFalse(lost.active)
        self.lead(8000).action_set_lost()
        companies = [self.env.company.id, other.id]
        manager = new_test_user(self.env, login="figure_manager", groups="base.group_user,sales_team.group_sale_manager", company_id=companies[0], company_ids=[Command.set(companies)])
        Lead = self.Lead.with_user(manager)
        both = Lead.with_context(allowed_company_ids=companies)
        self.assertEqual(cards(both, self.domain), {
            "open": (self.money(1700), "3 opportunities", False),
            "expected": (self.money(530), "Weighted by chance", False),
            "win_rate": ("33%", "Last 90 days", "good"),
            "overdue": ("0", "Need a follow-up", False),
        })
        self.assertEqual(values(Lead.with_context(allowed_company_ids=companies[:1]), self.domain)["open"], self.money(1400))  # the other company is not active

    def test_nothing(self):
        self.assertEqual(cards(self.Lead, [("id", "=", 0)]), {
            "open": (self.money(0), "0 opportunities", False), "expected": (self.money(0), "Weighted by chance", False),
            "win_rate": ("—", "Last 90 days", False), "overdue": ("0", "Need a follow-up", False),
        })

    def test_month_end(self):
        self.lead(1000, 50, date_deadline="2026-03-31")
        self.lead(400, 50, date_deadline="2026-04-01")
        for now, expected in (("2026-03-31 15:59:00", 500), ("2026-03-31 16:00:00", 200)):  # 23:59 and 00:00 of the user
            with self.subTest(now), freeze_time(now):
                self.assertEqual(values(self.Lead, self.domain)["expected"], self.money(expected))

    def test_ninety_days(self):
        with freeze_time("2026-01-10 04:00:00"):  # 12:00 on January 10 of the user
            self.lead().action_set_won()
        for now, rate in (("2026-04-10 15:59:00", "100%"), ("2026-04-10 16:00:00", "—")):  # day 90, and the first minute of day 91
            with self.subTest(now), freeze_time(now):
                self.assertEqual(values(self.Lead, self.domain)["win_rate"], rate)

    def test_overdue_activities(self):
        lead = self.lead()
        for _i in range(2):
            lead.activity_schedule("mail.mail_activity_data_todo", date_deadline="2026-03-10", user_id=self.env.uid)
        for now, overdue in (("2026-03-10 15:59:00", ("0", False)), ("2026-03-10 16:00:00", ("2", "bad"))):
            with self.subTest(now), freeze_time(now):
                value, _note, tone = cards(self.Lead, self.domain)["overdue"]
                self.assertEqual((value, tone), overdue)

    def test_own_documents_only(self):
        seller = new_test_user(self.env, login="figure_seller", groups="base.group_user,sales_team.group_sale_salesman")
        self.lead(100, user_id=seller.id).activity_schedule("mail.mail_activity_data_todo", date_deadline="2020-01-01", user_id=seller.id)
        self.lead(1000).activity_schedule("mail.mail_activity_data_todo", date_deadline="2020-01-01", user_id=self.env.uid)
        self.lead(user_id=seller.id).action_set_won()
        self.lead().action_set_lost()
        mine = values(self.Lead.with_user(seller), self.domain)
        self.assertEqual((mine["open"], mine["win_rate"], mine["overdue"]), (self.money(100), "100%", "1"))
        everyone = values(self.Lead, self.domain)
        self.assertEqual((everyone["open"], everyone["win_rate"], everyone["overdue"]), (self.money(1100), "50%", "2"))


@tagged("post_install", "-at_install")
class TestCustomerFigures(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids += cls.env.ref("sales_team.group_sale_manager")
        cls.Partner = cls.env["res.partner"].with_context(tz=KL)
        cls.domain = [("name", "like", "Figure")]
        cls.one, cls.two, cls.none = cls.Partner.create([{"name": f"Figure {n}"} for n in ("One", "Two", "None")])

    def money(self, amount):
        return self.env.company.currency_id.format(amount)

    def order(self, partner, amount, day="2026-03-10 04:00:00", confirmed=True, **vals):
        order = self.env["sale.order"].create({"partner_id": partner.id, "order_line": [Command.create({"name": "x", "product_id": self.product_a.id, "price_unit": amount, "tax_ids": []})], **vals})
        if confirmed:
            order.action_confirm()
        order.date_order = day
        return order

    def invoice(self, partner, amount, due, move_type="out_invoice"):
        move = self.env["account.move"].create({
            "move_type": move_type, "partner_id": partner.id, "invoice_date": "2026-03-01", "invoice_date_due": due, "invoice_payment_term_id": False,
            "invoice_line_ids": [Command.create({"name": "x", "price_unit": amount, "tax_ids": []})],
        })
        move.action_post()
        return move

    @freeze_time("2026-03-20 04:00:00")
    def test_figures(self):
        other = two_companies(self)
        self.env.cr.execute("UPDATE res_partner SET create_date = '2026-02-01' WHERE id IN %s", [tuple((self.one + self.two).ids)])
        self.env.cr.execute("UPDATE res_partner SET create_date = '2026-03-05' WHERE id = %s", [self.none.id])
        self.env.invalidate_all()
        self.order(self.one, 100)
        self.order(self.two, 200)
        self.order(self.two, 300)
        self.order(self.two, 1000, confirmed=False)
        self.order(self.one, 2000)._action_cancel()
        self.order(self.one, 50, day="2025-12-01 00:00:00")  # last year: an order, but no sale of this year
        self.env["sale.order"].with_company(other).create({"partner_id": self.two.id, "currency_id": other.currency_id.id}).write({"state": "sale", "date_order": "2026-03-01"})
        self.invoice(self.one, 80, "2026-03-19")
        self.invoice(self.one, 30, "2026-03-19", "out_refund")
        self.invoice(self.two, 40, "2026-03-20")  # due today
        self.assertEqual(cards(self.Partner, self.domain), {
            "customers": ("3", "1 new this month", False),
            "repeat": ("100%", "Bought more than once", False),
            "sales": (self.money(600), "", False),
            "owed": (self.money(90), "1 overdue", "warn"),
        })
        self.assertEqual(90, sum(self.Partner.search(self.domain).mapped("credit")))  # Odoo's own figure
        self.assertEqual(values(self.Partner, [("id", "=", self.none.id)]), {"customers": "1", "repeat": "—", "sales": self.money(0), "owed": self.money(0)})

    def test_second_currency(self):
        other = two_companies(self)
        pricelist = self.env["product.pricelist"].create({"name": "Figure", "currency_id": other.currency_id.id})
        with freeze_time("2026-03-20 04:00:00"):
            self.order(self.one, 100)
            self.order(self.two, 100, pricelist_id=pricelist.id)  # worth 50
            self.order(self.two, 10)
            found = values(self.Partner, self.domain)
        self.assertEqual((found["sales"], found["repeat"]), (self.money(160), "50%"))

    def test_orders_of_contact_persons(self):
        # An order counts for the customer of its contact: the company of a contact person, or the person.
        firm, family, person = self.Partner.create([{"name": "Figure Firm", "is_company": True}, {"name": "Figure Family", "is_company": True}, {"name": "Figure Person"}])
        ali, siti, tan = self.Partner.create([{"name": name, "parent_id": parent.id} for name, parent in (("Ali", firm), ("Siti", firm), ("Tan", family))])
        self.order(ali, 100)
        self.order(siti, 200)
        self.order(tan, 40)
        self.order(person, 5)
        with freeze_time("2026-03-20 04:00:00"):
            for shown, sales, repeat in ((firm, 300, "100%"), (family, 40, "0%"), (person, 5, "0%"), (firm + family + person, 345, "33%"), (firm + ali + siti, 300, "100%"), (ali, 100, "0%")):
                with self.subTest(shown.mapped("name")):
                    found = values(self.Partner, [("id", "in", shown.ids)])
                    self.assertEqual((found["sales"], found["repeat"]), (self.money(sales), repeat))

    def test_year_and_month_end(self):
        self.env.cr.execute("UPDATE res_partner SET create_date = '2026-12-31 15:59:00' WHERE id = %s", [self.one.id])
        self.env.cr.execute("UPDATE res_partner SET create_date = '2026-12-31 16:00:00' WHERE id IN %s", [tuple((self.two + self.none).ids)])
        self.env.invalidate_all()
        self.order(self.one, 100, day="2026-12-31 15:59:00")
        self.order(self.one, 30, day="2026-12-31 16:00:00")  # January 1 of the user
        for now, sales, new in (("2026-12-31 15:59:30", 100, 3), ("2026-12-31 16:00:30", 30, 2)):
            with self.subTest(now), freeze_time(now):
                found = cards(self.Partner, self.domain)
                self.assertEqual((found["sales"][0], found["customers"][1]), (self.money(sales), f"{new} new this month"))

    def test_rights(self):
        # Failure path: a card that needs a right the user has not is not sent.
        seller = new_test_user(self.env, login="figure_seller", groups="base.group_user,sales_team.group_sale_salesman", company_id=self.env.company.id, company_ids=[Command.set(self.env.company.ids)])
        clerk = new_test_user(self.env, login="figure_clerk", groups="base.group_user", company_id=self.env.company.id, company_ids=[Command.set(self.env.company.ids)])
        self.order(self.one, 100, user_id=seller.id)
        self.order(self.two, 100)
        found = values(self.Partner.with_user(seller), self.domain)
        self.assertEqual(list(found), ["customers", "repeat", "sales"])
        with freeze_time("2026-03-20"):
            self.assertEqual(values(self.Partner.with_user(seller), self.domain)["sales"], self.money(100))  # own orders only
        self.assertEqual(list(values(self.Partner.with_user(clerk), self.domain)), ["customers"])
        for field in ("credit", "debit", "credit_limit"):
            with self.subTest(field), self.assertRaises(AccessError):
                self.Partner.with_user(seller).tecbase_figures([(field, ">", 0)])

    def test_queries(self):
        # A list of many contacts: no query for each of them.
        def queries(n):
            partners = self.Partner.create([{"name": f"Figure Many {i}"} for i in range(n)])
            self.env["sale.order"].create([{"partner_id": partner.id} for partner in partners]).state = "sale"
            for partner in partners[:5]:
                self.invoice(partner, 10, "2026-03-01")
            self.env.flush_all()
            self.env.invalidate_all()
            before = self.env.cr.sql_log_count
            self.assertEqual(values(self.Partner, [("id", "in", partners.ids)])["customers"], str(n))
            return self.env.cr.sql_log_count - before

        queries(2)  # fills the caches of the registry
        few = queries(2)
        self.assertLessEqual(queries(200), few)


@tagged("post_install", "-at_install")
class TestTillFigures(CommonPosTest):
    def setUp(self):
        super().setUp()
        self.Till = self.env["pos.config"].with_context(tz=KL)
        self.till = self.pos_config_usd
        self.product = self.env["product.product"].create({"name": "Figure Kopi", "list_price": 10, "available_in_pos": True, "taxes_id": []})
        self.money = self.env.company.currency_id.format

    def sell(self, price, method=None, till=None, refund=False):
        method = method or self.cash_payment_method
        return self.create_backend_pos_order({
            "pos_config": till or self.till, "line_data": [{"product_id": self.product.id, "price_unit": price}], "payment_data": [{"payment_method_id": method.id}],
            **({"refund_data": [{"payment_method_id": method.id}]} if refund else {}),
        })

    def open(self, till, cash, now):
        with freeze_time(now):
            till.open_ui()
            till.current_session_id.set_opening_control(cash, "")

    def test_one_till(self):
        mine = [("id", "=", self.till.id)]
        self.assertEqual(cards(self.Till, mine), {
            "today": (self.money(0), "0 orders", "good"), "session": ("Closed", "", False), "cash": (self.money(0), "", False), "basket": ("—", "", False),
        })
        self.open(self.till, 100, "2026-03-10 02:05:00")
        with freeze_time("2026-03-10 03:00:00"):
            self.sell(30)
            self.sell(50, self.bank_payment_method)
            self.sell(25, refund=True)
            self.create_backend_pos_order({"line_data": [{"product_id": self.product.id}]})  # not paid
            self.create_backend_pos_order({"line_data": [{"product_id": self.product.id}]})[0].state = "cancel"
            found = cards(self.Till, mine)
            session = self.till.current_session_id
            self.assertEqual(found["today"], (self.money(80), "3 orders", "good"))
            self.assertEqual(found["basket"][0], self.money(80 / 3))
            self.assertEqual(found["session"][0], "Open")
            self.assertRegex(found["session"][1], rf"^Since 10:05\sAM, {session.user_id.name}$")
            self.assertEqual(found["cash"][0], self.money(130))
            self.assertEqual(session.get_closing_control_data()["default_cash_details"]["amount"], 130)  # Odoo's own figure

    def test_session_of_an_earlier_day(self):
        self.open(self.till, 0, "2026-03-10 15:30:00")  # 23:30 of the user
        for now, since in (("2026-03-10 15:59:00", r"11:30\sPM"), ("2026-03-10 16:00:00", r"Mar 10, 11:30\sPM")):
            with self.subTest(now), freeze_time(now):
                self.assertRegex(cards(self.Till, [("id", "=", self.till.id)])["session"][1], rf"^Since {since}, ")

    def test_midnight(self):
        self.open(self.till, 0, "2026-03-10 02:00:00")
        with freeze_time("2026-03-10 15:59:00"):
            self.sell(30)
        with freeze_time("2026-03-10 16:00:00"):
            self.sell(7)
        for now, today in (("2026-03-10 15:59:30", 30), ("2026-03-10 16:00:30", 7)):
            with self.subTest(now), freeze_time(now):
                self.assertEqual(values(self.Till, [("id", "=", self.till.id)])["today"], self.money(today))

    def test_two_tills_and_currencies(self):
        euro = self.env.ref("base.EUR")
        euro.rate_ids.unlink()
        self.env["res.currency.rate"].create({"name": "2020-01-01", "rate": 2, "currency_id": euro.id, "company_id": self.env.company.id})
        both = [("id", "in", (self.till + self.pos_config_eur).ids)]
        self.assertEqual(values(self.Till, both)["session"], "0 of 2 open")
        self.open(self.till, 100, "2026-03-10 02:00:00")
        self.assertEqual(cards(self.Till, both)["session"], ("1 of 2 open", "", False))
        self.pos_config_eur.open_ui()
        with freeze_time("2026-03-10 03:00:00"):
            self.sell(30)
            self.sell(50, self.bank_payment_method, self.pos_config_eur)  # worth 25
            found = values(self.Till, both)
        self.assertEqual((found["today"], found["basket"], found["session"], found["cash"]), (self.money(55), self.money(27.5), "2 of 2 open", self.money(130)))

    def test_till_user(self):
        user = new_test_user(self.env, login="figure_cashier", groups="base.group_user,point_of_sale.group_pos_user", company_id=self.env.company.id, company_ids=[Command.set(self.env.company.ids)])
        self.open(self.till, 100, "2026-03-10 02:00:00")
        self.assertEqual(values(self.Till.with_user(user), [("id", "=", self.till.id)])["cash"], self.money(100))

    def test_queries(self):
        def queries(n):
            tills = self.env["pos.config"].create([{"name": f"Figure {i}", "payment_method_ids": [Command.set(self.bank_payment_method.ids)]} for i in range(n)])
            for till in tills:
                self.env["pos.session"].create({"config_id": till.id, "user_id": self.env.uid})
            self.env.flush_all()
            self.env.invalidate_all()
            before = self.env.cr.sql_log_count
            self.assertEqual(values(self.Till, [("id", "in", tills.ids)])["session"], f"{n} of {n} open")
            return self.env.cr.sql_log_count - before

        queries(2)  # fills the caches of the registry
        few = queries(2)
        self.assertLessEqual(queries(200), few)


@tagged("post_install", "-at_install")
class TestStockFigures(TransactionCase):
    def setUp(self):
        super().setUp()
        self.warehouse = self.env["stock.warehouse"].create({"name": "Figure House", "code": "FIGH"})
        self.van = self.env["stock.warehouse"].create({"name": "Figure Van", "code": "FIGV"})
        self.domain = [("warehouse_id", "in", (self.warehouse + self.van).ids)]
        self.Operation = self.env["stock.picking.type"]
        self.product = self.env["product.product"].create({"name": "Figure Box", "is_storable": True, "standard_price": 5})

    def transfer(self, operation, state, days=1):
        picking = self.env["stock.picking"].create({"picking_type_id": operation.id, "scheduled_date": datetime.now() + timedelta(days=days)})
        picking.state = state
        return picking

    def test_figures(self):
        receipts, deliveries = self.warehouse.in_type_id, self.van.out_type_id
        self.transfer(receipts, "assigned")
        self.transfer(deliveries, "assigned", days=-3)  # ready and late
        self.transfer(deliveries, "confirmed")
        self.transfer(deliveries, "waiting")
        self.transfer(deliveries, "cancel", days=-3)
        self.transfer(self.env.ref("stock.picking_type_out"), "assigned")  # not on the screen
        for warehouse, quantity in ((self.warehouse, 10), (self.van, 4), (self.env.ref("stock.warehouse0"), 100)):
            self.env["stock.quant"]._update_available_quantity(self.product, warehouse.lot_stock_id, quantity)
        money = self.env.company.currency_id.format
        self.assertEqual(cards(self.Operation, self.domain), {
            "ready": ("2", "Figure House and Figure Van", False),
            "late": ("1", "Scheduled date passed", "bad"),
            "waiting": ("2", "On stock or another operation", "warn"),
            "value": (money(70), "Figure House and Figure Van", False),
        })
        self.assertEqual(values(self.Operation, [("warehouse_id", "=", self.van.id)]), {"ready": "1", "late": "1", "waiting": "2", "value": money(20)})
        self.assertEqual(cards(self.Operation, [("warehouse_id", "=", self.warehouse.id)])["late"], ("0", "Scheduled date passed", False))

    def odoo_value(self):
        """Odoo's own value of each stock line of the two warehouses, added up."""
        lines = self.env["stock.quant"].search([("location_id", "child_of", (self.warehouse + self.van).view_location_id.ids)])
        self.env.invalidate_all()
        return sum(lines.mapped("value"))

    def move(self, product, operation, quantity, lot=None, **vals):
        move = self.env["stock.move"].create({
            "product_id": product.id, "product_uom_qty": quantity, "picking_type_id": operation.id,
            "location_id": operation.default_location_src_id.id, "location_dest_id": operation.default_location_dest_id.id, **vals,
        })
        move._action_confirm()
        move.move_line_ids.unlink()
        move.move_line_ids = [Command.create({"product_id": product.id, "quantity": quantity, "lot_id": lot and lot.id, "location_id": move.location_id.id, "location_dest_id": move.location_dest_id.id})]
        move.picked = True
        move._action_done()

    def receive(self, product, warehouse, quantity, price, lot=None):
        self.move(product, warehouse.in_type_id, quantity, lot, price_unit=price, value_manual=quantity * price)

    def test_stock_value_after_deliveries(self):
        fifo, average = self.env["product.category"].create([{"name": f"Figure {method}", "property_cost_method": method} for method in ("fifo", "average")])
        tea, coffee = self.env["product.product"].create([{"name": f"Figure {name}", "is_storable": True, "categ_id": category.id} for name, category in (("Tea", fifo), ("Coffee", average))])
        wine = self.env["product.product"].create({"name": "Figure Wine", "is_storable": True, "categ_id": fifo.id, "tracking": "lot", "lot_valuated": True})
        lot = self.env["stock.lot"].create({"name": "Figure Lot", "product_id": wine.id})
        for product, its_lot in ((tea, None), (coffee, None), (wine, lot)):
            self.receive(product, self.warehouse, 10, 1, its_lot)
            self.receive(product, self.van, 10, 4, its_lot)
            self.move(product, self.warehouse.out_type_id, 6, its_lot)
        self.env.flush_all()
        # FIFO: 4 x 1 + 10 x 4 = 44, the lot too; on average: 14 x 2.50 = 35.
        self.assertAlmostEqual(self.odoo_value(), 44 + 35 + 44)
        self.assertEqual(values(self.Operation, self.domain)["value"], self.env.company.currency_id.format(123))

    def test_stock_value_is_odoos(self):
        Product, Quant, home = self.env["product.product"], self.env["stock.quant"], self.env.ref("stock.warehouse0")
        average, fifo = self.env["product.category"].create([{"name": f"Figure {method}", "property_cost_method": method} for method in ("average", "fifo")])
        coffee = Product.create({"name": "Figure Coffee", "is_storable": True, "categ_id": average.id})
        tea = Product.create({"name": "Figure Tea", "is_storable": True, "categ_id": fifo.id})
        wine = Product.create({"name": "Figure Wine", "is_storable": True, "categ_id": average.id, "tracking": "lot", "lot_valuated": True})
        old, new = self.env["stock.lot"].create([{"name": name, "product_id": wine.id} for name in ("Figure Old", "Figure New")])

        receive = self.receive
        receive(coffee, self.warehouse, 10, 2)
        receive(coffee, self.van, 30, 4)  # on average 3.50 each
        receive(coffee, home, 40, 3.5)  # not on the screen
        receive(tea, self.warehouse, 5, 1)
        receive(tea, self.van, 5, 3)  # on average 2 each
        receive(wine, self.warehouse, 2, 10, old)
        receive(wine, self.van, 3, 20, new)
        Quant._update_available_quantity(self.product, self.warehouse.lot_stock_id, 7)  # standard cost, 5 each
        stranger = self.env["res.partner"].create({"name": "Figure Owner"})
        for product in (self.product, coffee):
            Quant._update_available_quantity(product, self.van.lot_stock_id, 100, owner_id=stranger)
        # A place inside the warehouse that is no stock of the company: Odoo gives what is there no value.
        display = self.env["stock.location"].create({"name": "Figure Customer Shelf", "usage": "customer", "location_id": self.van.view_location_id.id})
        self.assertFalse(display.is_valued)
        Quant._update_available_quantity(self.product, display, 50)
        self.env.flush_all()
        self.assertEqual(self.odoo_value(), 140 + 20 + 80 + 35)
        money = self.env.company.currency_id.format
        self.assertEqual(values(self.Operation, self.domain)["value"], money(275))
        self.assertEqual(values(self.Operation, [("warehouse_id", "=", self.warehouse.id)])["value"], money(35 + 10 + 20 + 35))

    def stock_value_queries(self):
        self.env.flush_all()
        self.env.invalidate_all()
        before = self.env.cr.sql_log_count
        self.Operation.tecbase_stock_value(self.domain)
        return self.env.cr.sql_log_count - before

    def test_stock_value_queries_of_products(self):
        # Many products: no query for each of them.
        def stock(n):
            for product in self.env["product.product"].create([{"name": f"Figure Part {i}", "is_storable": True, "standard_price": 5} for i in range(n)]):
                self.env["stock.quant"]._update_available_quantity(product, self.warehouse.lot_stock_id, 1)

        stock(2)
        self.stock_value_queries()  # fills the caches of the registry
        few = self.stock_value_queries()
        stock(58)
        self.stock_value_queries()  # again: a new product empties them
        self.assertLessEqual(self.stock_value_queries(), few)

    def test_stock_value_queries(self):
        # Many stock lines of the same products: no query for each line.
        queries = self.stock_value_queries

        shelves = self.env["stock.location"].create([{"name": f"Shelf {i}", "location_id": self.warehouse.lot_stock_id.id} for i in range(60)])
        for shelf in shelves[:2]:
            self.env["stock.quant"]._update_available_quantity(self.product, shelf, 1)
        queries()  # fills the caches of the registry
        few = queries()
        for shelf in shelves[2:]:
            self.env["stock.quant"]._update_available_quantity(self.product, shelf, 1)
        self.assertLessEqual(queries(), few)

    def test_second_company(self):
        other = two_companies(self)
        there = self.env["stock.warehouse"].search([("company_id", "=", other.id)], limit=1)
        product = self.product.with_company(other)
        product.standard_price = 8
        self.env["stock.quant"].with_company(other)._update_available_quantity(product, there.lot_stock_id, 10)  # 80, worth 40
        self.env["stock.quant"]._update_available_quantity(self.product, self.warehouse.lot_stock_id, 2)
        both = self.Operation.with_context(allowed_company_ids=[self.env.company.id, other.id])
        self.assertEqual(values(both, [("warehouse_id", "in", (self.warehouse + there).ids)])["value"], self.env.company.currency_id.format(50))

    def test_rights(self):
        user = new_test_user(self.env, login="figure_stock", groups="base.group_user,stock.group_stock_user")
        manager = new_test_user(self.env, login="figure_stock_manager", groups="base.group_user,stock.group_stock_manager")
        self.assertEqual(list(values(self.Operation.with_user(user), self.domain)), ["ready", "late", "waiting"])
        self.assertEqual(list(values(self.Operation.with_user(manager), self.domain)), ["ready", "late", "waiting", "value"])


@tagged("post_install", "-at_install")
class TestAccountingFigures(AccountTestInvoicingCommon):
    """The Invoicing Dashboard (run 8 D8): its four figures and its To do lines belong to the active companies."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Journal = cls.env["account.journal"].with_context(tz=KL)
        cls.one, cls.two = cls.env["res.partner"].create([{"name": "Figure One", "is_company": True}, {"name": "Figure Two"}])

    def money(self, amount):
        return self.env.company.currency_id.format(amount)

    def document(self, move_type, partner, amount, due, post=True, data=None, **vals):
        data = data or self.company_data
        account = data["default_account_expense" if move_type.startswith("in") else "default_account_revenue"]
        move = self.env["account.move"].with_company(data["company"]).create({
            "move_type": move_type, "partner_id": partner.id, "invoice_date": "2026-03-02", "date": "2026-03-02", "invoice_date_due": due, "invoice_payment_term_id": False,
            "invoice_line_ids": [Command.create({"name": "x", "price_unit": amount, "account_id": account.id, "tax_ids": []})], **vals,
        })
        if post:
            move.action_post()
        return move

    def entry(self, debit, credit, amount, day="2026-03-02", post=True, partner=False, data=None):
        data = data or self.company_data
        move = self.env["account.move"].with_company(data["company"]).create({"move_type": "entry", "date": day, "journal_id": data["default_journal_misc"].id, "line_ids": [
            Command.create({"name": "x", "account_id": data[debit].id, "debit": amount, "partner_id": partner and partner.id}),
            Command.create({"name": "x", "account_id": data[credit].id, "credit": amount, "partner_id": partner and partner.id}),
        ]})
        if post:
            move.action_post()
        return move

    def bank(self, data):
        return {**data, "bank": data["default_journal_bank"].default_account_id}

    @freeze_time("2026-03-18 04:00:00")  # a Wednesday; the week of en_US is March 15 to 21
    def test_figures(self):
        data = self.bank(self.company_data)
        self.entry("bank", "default_account_revenue", 1000, day="2026-02-10", data=data)  # last month: cash, no profit of March
        self.entry("bank", "default_account_revenue", 5000, post=False, data=data)  # a draft counts nowhere
        late = self.document("out_invoice", self.one, 300, "2026-03-17")
        paid = self.entry("bank", "default_account_receivable", 100, partner=self.one, data=data)
        (late + paid).line_ids.filtered(lambda line: line.account_type == "asset_receivable").reconcile()
        self.assertEqual((late.payment_state, late.amount_residual), ("partial", 200))
        currency = two_companies(self).currency_id  # 2 for 1
        self.document("out_invoice", self.two, 400, "2026-03-18", currency_id=currency.id)  # worth 200, due today
        self.document("out_invoice", self.two, 999, "2026-03-01", post=False)
        self.document("out_refund", self.one, 30, "2026-03-10")  # an open credit note: the customers owe less, also of what is late
        self.document("in_invoice", self.one, 150, "2026-03-21")
        self.document("in_invoice", self.one, 70, "2026-03-22")
        expected = {
            "cash": (self.money(1100), "Bank and cash", False),
            "receivable": (self.money(370), f"{self.money(170)} overdue", "warn"),
            "payable": (self.money(220), f"{self.money(150)} due this week", False),
            "profit": (self.money(250), "March", "good"),
        }
        self.assertEqual(cards(self.Journal, []), expected)
        self.assertEqual(cards(self.Journal, [("type", "=", "cash")]), expected)  # a filter on the journals does not change them
        self.entry("default_account_expense", "default_account_payable", 1000, partner=self.one)
        found = cards(self.Journal, [])
        self.assertEqual((found["profit"], found["payable"][0]), ((self.money(-750), "March", "bad"), self.money(1220)))

    def test_no_entries(self):
        with freeze_time("2026-03-18 04:00:00"):
            self.assertEqual(cards(self.Journal, []), {
                "cash": (self.money(0), "Bank and cash", False),
                "receivable": (self.money(0), f"{self.money(0)} overdue", False),
                "payable": (self.money(0), f"{self.money(0)} due this week", False),
                "profit": (self.money(0), "March", False),
            })
            self.assertEqual(self.Journal.tecbase_todo(), [])

    def test_month_and_week_ends(self):
        self.entry("default_account_expense", "default_account_payable", 10, day="2026-03-31")
        self.entry("default_account_expense", "default_account_payable", 5, day="2026-04-01")
        for amount, due in ((1, "2026-03-28"), (2, "2026-03-29"), (4, "2026-04-04"), (8, "2026-04-05")):
            self.document("in_invoice", self.one, amount, due, date="2026-01-31")
        lang = self.env["res.lang"]._lang_get(self.env.user.lang)
        # 16:00 UTC on March 31 is April 1 of the user; the week starts on the day of the user's language.
        for now, start, profit, week in (("2026-03-31 15:59:00", "7", -10, 6), ("2026-03-31 16:01:00", "7", -5, 6), ("2026-03-31 16:01:00", "1", -5, 12)):
            lang.week_start = start
            with self.subTest(now, start=start), freeze_time(now):
                found = cards(self.Journal, [])
                self.assertEqual((found["profit"][0], found["payable"][1]), (self.money(profit), f"{self.money(week)} due this week"))

    @freeze_time("2026-03-18 04:00:00")
    def test_todo(self):
        person = self.env["res.partner"].create({"name": "Figure Person", "parent_id": self.one.id})
        drafts = self.document("out_invoice", self.one, 10, "2026-03-01", post=False) + self.document("out_invoice", self.two, 20, "2026-04-01", post=False)
        late = self.document("out_invoice", self.one, 100, "2026-03-17") + self.document("out_invoice", person, 50, "2026-03-01")
        self.document("out_refund", self.one, 5, "2026-03-01", post=False)
        self.document("in_invoice", self.one, 7, "2026-03-01", post=False)
        self.document("in_invoice", self.one, 70, "2026-03-01")
        self.document("out_invoice", self.two, 30, "2026-03-18")  # due today
        todo = {line["key"]: line for line in self.Journal.tecbase_todo()}
        self.assertEqual([(line["key"], line["label"], line["note"]) for line in todo.values()],
                         [("check", "2 invoices to check", ""), ("follow_up", "1 customer to follow up", f"{self.money(150)} overdue")])
        late += self.document("out_invoice", self.two, 30, "2026-03-10")
        drafts[0].unlink()
        todo = {line["key"]: line for line in self.Journal.tecbase_todo()}
        self.assertEqual([(line["label"], line["note"]) for line in todo.values()], [("1 invoice to check", ""), ("2 customers to follow up", f"{self.money(180)} overdue")])
        # The button of each line opens the records that it counts.
        for key, records in (("check", drafts.exists()), ("follow_up", late)):
            with self.subTest(key):
                action = todo[key]["action"]
                self.assertEqual(self.env[action["res_model"]].search(action["domain"]), records)
                self.assertNotIn("search_default", str(action["context"]))  # no filter of the list hides one
        self.assertEqual(todo["follow_up"]["action"]["context"]["group_by"], ["commercial_partner_id"])

    @freeze_time("2026-03-18 04:00:00")
    def test_one_overdue_amount(self):
        # Run 8 D16: the card, the To do line and Odoo's "Late" on the sales journals' cards are one amount.
        def follow_up():
            return next((line for line in self.Journal.tecbase_todo() if line["key"] == "follow_up"), None)

        credit = self.document("out_refund", self.two, 15, "2026-03-10")
        self.assertIsNone(follow_up())  # failure path: a late credit note alone is nothing to follow up
        late = self.document("out_invoice", self.one, 150, "2026-03-10") + self.document("out_refund", self.one, 40, "2026-03-11")
        self.entry("bank", "default_account_receivable", 25, partner=self.one, data=self.bank(self.company_data))  # a payment that is not matched yet
        self.document("out_invoice", self.one, 500, "2026-03-18")  # due today
        line = follow_up()
        self.assertEqual((line["label"], line["note"]), ("1 customer to follow up", f"{self.money(95)} overdue"))
        self.assertEqual(cards(self.Journal, [])["receivable"][1], f"{self.money(95)} overdue")
        opened = self.env["account.move"].search(line["action"]["domain"])
        self.assertEqual(opened, late + credit)
        self.assertEqual(sum(opened.mapped("amount_residual_signed")), 95)
        journals = self.Journal.search([("type", "=", "sale"), ("company_id", "=", self.env.company.id)])
        self.assertEqual([data["sum_late"] for data in journals._get_journal_dashboard_data_batched().values() if data["number_late"]], [self.money(95)])

    @freeze_time("2026-03-18 04:00:00")
    def test_companies(self):
        # The second company is active, the third is not.
        second, third = (self.bank(self.setup_other_company(name=name, currency_id=self.env.company.currency_id.id)) for name in ("Figure Second", "Figure Third"))
        for data, amount in ((self.bank(self.company_data), 1), (second, 10), (third, 100)):
            self.entry("bank", "default_account_revenue", amount, data=data)
            self.document("out_invoice", self.one, amount, "2026-03-17", data=data)
            self.document("in_invoice", self.one, amount, "2026-03-20", data=data)
            self.document("out_invoice", self.one, amount, "2026-03-17", post=False, data=data)
        self.env.user.company_ids += second["company"] + third["company"]
        journals = self.Journal.with_context(allowed_company_ids=(self.env.company + second["company"]).ids)
        self.assertEqual(cards(journals, []), {
            "cash": (self.money(11), "Bank and cash", False),
            "receivable": (self.money(11), f"{self.money(11)} overdue", "warn"),
            "payable": (self.money(11), f"{self.money(11)} due this week", False),
            "profit": (self.money(11), "March", "good"),
        })
        self.assertEqual([(line["label"], line["note"]) for line in journals.tecbase_todo()], [("2 invoices to check", ""), ("1 customer to follow up", f"{self.money(11)} overdue")])

    @freeze_time("2026-03-18 04:00:00")
    def test_companies_in_two_currencies(self):
        # Run 8 F26: the rate stands only in the active company; the list behind "Follow up" uses it, so the card and the line do too.
        euro = self.env["res.currency"].create({"name": "FIG", "symbol": "F", "rounding": 0.01})
        self.env["res.currency.rate"].create({"name": "2020-01-01", "rate": 2, "currency_id": euro.id, "company_id": self.env.company.id})
        second = self.setup_other_company(name="Figure Second", currency_id=euro.id)
        self.env.user.company_ids += second["company"]
        self.document("out_invoice", self.one, 100, "2026-03-17")
        self.document("out_invoice", self.one, 80, "2026-03-17", data=second)  # worth 40
        journals = self.Journal.with_context(allowed_company_ids=(self.env.company + second["company"]).ids)
        self.assertEqual(cards(journals, [])["receivable"], (self.money(140), f"{self.money(140)} overdue", "warn"))
        [line] = journals.tecbase_todo()
        self.assertEqual(line["note"], f"{self.money(140)} overdue")
        [[total]] = journals.env["account.move"]._read_group(line["action"]["domain"], [], ["amount_residual_signed:sum_currency"])
        self.assertEqual(total, 140)

    def test_rights(self):
        # Failure path: no figure and no line for a user without the accounting right; who may only read the accounts sees them.
        self.document("out_invoice", self.one, 10, "2026-03-01", post=False)
        company = {"company_id": self.env.company.id, "company_ids": [Command.set(self.env.company.ids)]}
        for login, groups, figures, lines in (
            ("figure_employee", "base.group_user", 0, 0), ("figure_invoicing", "base.group_user,account.group_account_invoice", 0, 0),
            ("figure_expenses", "base.group_user,hr_expense.group_hr_expense_manager", 0, 0), ("figure_auditor", "base.group_user,account.group_account_readonly", 4, 1),
            ("figure_manager", "base.group_user,account.group_account_manager", 4, 1),
        ):
            with self.subTest(login):
                journals = self.Journal.with_user(new_test_user(self.env, login=login, groups=groups, **company))
                self.assertEqual((len(journals.tecbase_figures([])), len(journals.tecbase_todo())), (figures, lines))


@tagged("post_install", "-at_install")
class TestFigureCards(HttpCase):
    """The cards above the screens (tours/figure_cards_tour.js)."""

    browser_size = "1440x900"

    def setUp(self):
        super().setUp()
        admin = self.env.ref("base.user_admin")
        self.env["crm.lead"].search([]).active = False
        self.env["crm.lead"].create([
            {"name": "Figure Mine", "type": "opportunity", "expected_revenue": 100, "user_id": admin.id},
            {"name": "Figure Free", "type": "opportunity", "expected_revenue": 25, "user_id": False},
        ])

    def test_search(self):
        self.start_tour("/odoo", "tecbase_figure_cards", login="admin")

    def test_every_view(self):
        self.start_tour("/odoo", "tecbase_figure_cards_views", login="admin")

    def test_changed_record(self):
        self.start_tour("/odoo", "tecbase_figure_cards_changed", login="admin")

    def test_drop_under_a_column(self):
        self.start_tour("/odoo", "tecbase_drop_under_a_column", login="admin")

    def test_changed_in_the_popup(self):
        if self.env["ir.module.module"]._get("tecbase_form_dialog").state != "installed":
            self.skipTest("tecbase_form_dialog is not installed")
        self.start_tour("/odoo", "tecbase_figure_cards_popup", login="admin")

    def test_four_screens(self):
        self.env["pos.config"].create({"name": "Figure Till"})
        for size in ("1440x900", "700x900", "390x844"):  # 4, 2 and 1 cards in a row
            with self.subTest(size):
                self.browser_size = size
                self.start_tour("/odoo", "tecbase_figure_cards_screens", login="admin")

    def test_failed_figures(self):
        # Failure path: the screen works without the cards; the error is in the server's log.
        def boom(model, *args):
            raise ValueError("figures failed")

        with patch.object(self.env.registry["crm.lead"], "tecbase_figures", boom), self.assertLogs("odoo.http", "ERROR") as logged:
            self.start_tour("/odoo", "tecbase_figure_cards_failed", login="admin")
        self.assertIn("figures failed", "".join(logged.output))


@tagged("post_install", "-at_install")
class TestInvoicingDashboard(HttpCase):
    """The figures and the To do strip on the Dashboard (tours/figure_cards_tour.js)."""

    browser_size = "1440x900"

    def setUp(self):
        super().setUp()
        self.Journal = self.env["account.journal"].with_user(self.env.ref("base.user_admin"))
        self.env["account.move"].search([("move_type", "=", "out_invoice"), ("state", "=", "draft")]).unlink()

    def document(self, name, amount, due):
        partner = self.env["res.partner"].create({"name": name})
        return self.env["account.move"].create({"move_type": "out_invoice", "partner_id": partner.id, "invoice_date": due, "invoice_date_due": due, "invoice_payment_term_id": False,
                                                "invoice_line_ids": [(0, 0, {"name": "x", "price_unit": amount, "tax_ids": False})]})

    def test_todo(self):
        self.document("Figure Draft", 10, date.today())
        self.document("Figure Late", 150, date.today() - timedelta(days=3)).action_post()
        self.env["account.journal"].create([{"name": f"Figure Journal {n}", "type": "general", "code": f"FIG{n}", "show_on_dashboard": True} for n in range(9)])  # the page is higher than the screen
        money = self.env.company.currency_id.format(150).replace("\xa0", " ")
        todo = ["1 invoice to check Review", f"1 customer to follow up {money} overdue Follow up"]
        for size in ("1440x900", "390x844"):
            with self.subTest(size):
                self.browser_size = size
                self.start_tour("/odoo", "tecbase_dashboard", login="admin", code=f"window.tecbaseTodo = {json.dumps(todo)}; odoo.startTour('tecbase_dashboard', {{stepDelay: 0, debug: false}})")

    def test_journal_cards(self):
        """Run 8 T-5: a card for each kind of journal, with 1,250,000.50 in every amount, and cards of journals with no entry."""
        amount, late = 1250000.5, date.today() - timedelta(days=3)
        kinds = {"Sales": "sale", "Purchases": "purchase", "Bank": "bank", "Cash": "cash", "Entries": "general", "New Sales": "sale", "New Purchases": "purchase", "New Bank": "bank"}
        # The favourites come first, and only these show: the tour reads each card.
        self.env["account.journal"].search([]).show_on_dashboard = False
        journals = {name: self.env["account.journal"].create({"name": f"Card {name}", "type": kind, "code": f"CRD{n}", "show_on_dashboard": True}) for n, (name, kind) in enumerate(kinds.items())}
        journals["Bank"].bank_account_id = self.env["res.partner.bank"].create({"account_number": "CARD3810", "partner_id": self.env.company.partner_id.id})

        def document(move_type, journal, partner):
            return self.env["account.move"].create({
                "move_type": move_type, "partner_id": self.env["res.partner"].create({"name": partner}).id, "journal_id": journals[journal].id, "invoice_date": late, "invoice_date_due": late, "invoice_payment_term_id": False,
                "invoice_line_ids": [(0, 0, {"name": "x", "price_unit": amount, "tax_ids": False})],
            })

        for move_type, journal in (("out_invoice", "Sales"), ("in_invoice", "Purchases")):
            document(move_type, journal, "Card Late").action_post()
            document(move_type, journal, "Card Draft")
        document("out_refund", "Sales", "Card Credit").button_cancel()  # in no line of the card
        for journal in ("Bank", "Cash"):
            self.env["account.bank.statement.line"].create({"journal_id": journals[journal].id, "date": late, "payment_ref": "Card Line", "amount": amount})
        accounts = journals["Bank"].default_account_id + journals["Sales"].default_account_id
        for journal, account, state in (("Entries", accounts[0], "draft"), ("Entries", accounts[0], "posted")):  # the posted one is a miscellaneous operation of the bank's account
            move = self.env["account.move"].create({"journal_id": journals[journal].id, "ref": "Card Entry", "date": late, "line_ids": [
                (0, 0, {"name": "x", "account_id": account.id, "debit": amount}), (0, 0, {"name": "x", "account_id": accounts[1].id, "credit": amount})]})
            if state == "posted":
                move.action_post()
        for size in ("1440x900", "390x844"):
            with self.subTest(size):
                self.browser_size = size
                self.start_tour("/odoo", "tecbase_journal_cards", login="admin", timeout=120)

    def test_nothing_to_do(self):
        # Failure path: with no line, the strip does not show.
        self.assertEqual(self.Journal.tecbase_todo(), [])
        self.start_tour("/odoo", "tecbase_dashboard_nothing_to_do", login="admin")

    def test_failed_figures(self):
        # Failure path: the Dashboard opens with its journal cards; the errors are in the server's log.
        def boom(model, *args):
            raise ValueError("figures failed" if args else "to do failed")

        journal = self.env.registry["account.journal"]
        with patch.object(journal, "tecbase_figures", boom), patch.object(journal, "tecbase_todo", boom), self.assertLogs("odoo.http", "ERROR") as logged:
            self.start_tour("/odoo", "tecbase_dashboard_failed", login="admin")
        for text in ("figures failed", "to do failed"):
            self.assertIn(text, "".join(logged.output))
