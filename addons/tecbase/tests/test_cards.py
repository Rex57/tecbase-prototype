from datetime import datetime, timedelta

from freezegun import freeze_time

from odoo import Command
from odoo.addons.point_of_sale.tests.common import CommonPosTest
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

KL = "Asia/Kuala_Lumpur"  # UTC+8


@tagged("post_install", "-at_install")
class TestTillCard(CommonPosTest):
    """Run 8a T-8: the lines and the button of a till's card on the Point of Sale dashboard."""

    def setUp(self):
        super().setUp()
        self.till = self.pos_config_usd.with_context(tz=KL)
        self.product = self.env["product.product"].create({"name": "Card Kopi", "list_price": 10, "available_in_pos": True, "taxes_id": []})
        self.money = self.till.currency_id.format

    def card(self, till=None):
        """(kind, {key of a line: its value}, button)"""
        self.env.flush_all()
        self.env.invalidate_all()
        card = (till or self.till).tecbase_card
        return card["kind"], {line["key"]: line["value"] for line in card["lines"]}, card["button"]

    def open(self, cash, now="2026-03-10 02:05:00"):
        with freeze_time(now):
            self.till.open_ui()
            self.till.current_session_id.set_opening_control(cash, "")
        return self.till.current_session_id

    def order(self, **vals):
        return self.env["pos.order"].create({
            "session_id": self.till.current_session_id.id, "company_id": self.env.company.id, "amount_total": 10, "amount_paid": 0, "amount_tax": 0, "amount_return": 0,
            "lines": [Command.create({"product_id": self.product.id, "qty": 1, "price_unit": 10, "price_subtotal": 10, "price_subtotal_incl": 10})], **vals,
        })

    def test_never_opened(self):
        self.assertEqual(self.card(), ("Shop", {"status": "Closed", "cashier": "—", "orders": "0", "session": "—", "balance": self.money(0)}, "Open register"))

    def test_open_and_closed(self):
        session = self.open(100)
        with freeze_time("2026-03-10 03:00:00"):
            self.order()
            self.order()
            self.create_backend_pos_order({"pos_config": self.till, "line_data": [{"product_id": self.product.id, "price_unit": 30}], "payment_data": [{"payment_method_id": self.cash_payment_method.id}]})
            kind, lines, button = self.card()
            self.assertRegex(lines.pop("status"), r"^Open since 10:05\sAM$")
            self.assertEqual((kind, lines, button), ("Shop", {"cashier": session.user_id.name, "orders": "2", "session": session.name, "balance": self.money(130)}, "Continue selling"))
            figures = {card["key"]: card["value"] for card in self.env["pos.config"].tecbase_figures([("id", "=", self.till.id)])}
            self.assertEqual(figures["cash"], self.money(130))  # the same cash as the figure card
        with freeze_time("2026-03-11 03:00:00"):
            self.assertRegex(self.card()[1]["status"], r"^Open since Mar 10, 10:05\sAM$")
        with freeze_time("2026-03-10 17:00:00"):  # 01:00 on March 11 of the user
            session.order_ids.filtered(lambda order: order.state == "draft").state = "cancel"
            self.assertEqual(session.close_session_from_ui({self.cash_payment_method.id: 130}), {"status": True})
            self.assertEqual(self.card(), ("Shop", {
                "status": "Closed", "cashier": "—", "orders": "0", "session": "—", "balance": self.money(130), "closing": "Mar 11, 2026",
            }, "Open register"))

    def test_opening_and_closing_control(self):
        self.till.open_ui()
        session = self.till.current_session_id
        self.assertEqual(session.state, "opening_control")
        self.assertEqual(self.card(), ("Shop", {"status": "Opening control", "cashier": session.user_id.name, "orders": "0", "session": "—", "balance": self.money(0)}, "Open register"))
        session.set_opening_control(0, "")
        session.state = "closing_control"
        _kind, lines, button = self.card()
        self.assertEqual((lines["status"], button), ("Closing control", "Close"))

    def test_restaurant(self):
        self.till.module_pos_restaurant = True
        floor = self.env["restaurant.floor"].create({"name": "Card Floor", "pos_config_ids": [Command.set(self.till.ids)], "table_ids": [Command.create({"table_number": n}) for n in (1, 2, 3)]})
        self.till.floor_ids = floor
        self.env["restaurant.table"].create({"table_number": 4, "floor_id": floor.id, "active": False})
        self.open(0)
        one, two, _three = floor.table_ids
        self.order(table_id=one.id)
        self.order(table_id=one.id)  # two orders at one table
        self.order(table_id=two.id).state = "cancel"
        kind, lines, button = self.card()
        self.assertEqual((kind, list(lines), lines["tables"], lines["orders"], button), (
            "Restaurant", ["status", "cashier", "orders", "session", "tables", "balance"], "1 of 3", "2", "Open floor plan",
        ))

    def test_kiosk_and_logged_cashiers(self):
        if "self_ordering_mode" not in self.till._fields or "logged_employee_ids" not in self.env["pos.session"]._fields:
            self.skipTest("pos_self_order or pos_hr is not installed")
        self.till.module_pos_restaurant = True  # a kiosk in a restaurant
        session = self.open(0)
        session.logged_employee_ids = self.env["hr.employee"].sudo().create([{"name": "Card Ali"}, {"name": "Card Siti"}])
        self.assertEqual(self.card()[1]["cashier"], "Card Ali and Card Siti")
        self.env.cr.execute("UPDATE pos_config SET self_ordering_mode = 'kiosk' WHERE id = %s", [self.till.id])
        kind, lines, _button = self.card()
        self.assertEqual(kind, "Kiosk")
        self.assertNotIn("tables", lines)

    def test_till_user(self):
        # Failure path: no manager's rights, and the card is the same.
        user = new_test_user(self.env, login="card_cashier", groups="base.group_user,point_of_sale.group_pos_user", company_id=self.env.company.id, company_ids=[Command.set(self.env.company.ids)])
        self.till.module_pos_restaurant = True
        self.open(100)
        self.order()
        self.assertEqual(self.card(self.till.with_user(user)), self.card())


@tagged("post_install", "-at_install")
class TestOperationCard(TransactionCase):
    """Run 8a T-8: the transfers done on each day of this week, on an operation's card of the Inventory overview."""

    def setUp(self):
        super().setUp()
        self.warehouse = self.env["stock.warehouse"].create({"name": "Card House", "code": "CARD"})
        self.receipts = self.warehouse.in_type_id.with_context(tz=KL)

    def done(self, *moments, operation=None, state="done"):
        for moment in moments:
            picking = self.env["stock.picking"].create({"picking_type_id": (operation or self.receipts).id})
            picking.state = state
            picking.date_done = moment

    def week(self, operation=None):
        (operation or self.receipts).invalidate_recordset()
        week = (operation or self.receipts).tecbase_week
        self.assertEqual([day["day"] for day in week["days"]], ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
        return [day["count"] for day in week["days"]], week["done"]

    def test_days_of_this_week(self):
        # Monday March 9 to Sunday March 15, 2026, in Kuala Lumpur: from Sunday 16:00 to Sunday 16:00 UTC.
        self.done("2026-03-08 15:59:59")  # Sunday 23:59 of the week before
        self.done("2026-03-08 16:00:00", "2026-03-09 15:59:00")  # Monday 00:00 and 23:59
        self.done("2026-03-11 04:00:00")  # Wednesday
        self.done("2026-03-15 15:30:00")  # Sunday 23:30
        self.done("2026-03-11 04:00:00", state="cancel")
        self.done("2026-03-11 04:00:00", operation=self.warehouse.out_type_id)
        for now in ("2026-03-09 01:00:00", "2026-03-15 15:45:00"):  # Monday 09:00, Sunday 23:45
            with self.subTest(now), freeze_time(now):
                self.assertEqual(self.week(), ([2, 0, 1, 0, 0, 0, 1], "4 done this week"))
                self.assertEqual(self.week(self.warehouse.out_type_id.with_context(tz=KL))[1], "1 done this week")
        with freeze_time("2026-03-15 16:00:00"):  # Monday 00:00: a new week
            self.assertEqual(self.week(), ([0] * 7, "0 done this week"))

    def test_heights(self):
        self.done(*["2026-03-09 04:00:00"] * 50, "2026-03-10 04:00:00", *["2026-03-11 04:00:00"] * 25)
        with freeze_time("2026-03-11 05:00:00"):
            self.assertEqual([day["height"] for day in self.receipts.tecbase_week["days"]], [100, 4, 50, 0, 0, 0, 0])  # one transfer is still seen

    def test_operation_of_a_till(self):
        user = new_test_user(self.env, login="card_stock", groups="base.group_user,stock.group_stock_user")
        self.assertTrue(self.warehouse.pos_type_id.with_user(user).tecbase_till)  # no till uses it yet
        self.assertFalse(self.receipts.with_user(user).tecbase_till)
        self.env["pos.config"].create({"name": "Card Till", "picking_type_id": self.receipts.id})
        self.env.invalidate_all()
        self.assertTrue(self.receipts.with_user(user).tecbase_till)

    def test_new_transfer(self):
        action = self.receipts.tecbase_new_transfer()
        self.assertEqual((action["res_model"], action["views"], action["context"]["default_picking_type_id"]), ("stock.picking", [(False, "form")], self.receipts.id))


@tagged("post_install", "-at_install")
class TestDashboardCards(HttpCase):
    """The same cards in the browser (tours/dashboard_cards_tour.js)."""

    browser_size = "1440x900"

    def test_till(self):
        # Failure path too: a till user without a manager's rights.
        Config = self.env["pos.config"]
        Config.create({"name": "Card Till"})
        journal, methods = Config._create_journal_and_payment_methods(cash_journal_vals={"name": "Other Cash", "show_on_dashboard": False})
        Config.create({"name": "Other", "journal_id": journal.id, "payment_method_ids": methods}).open_ui()  # Odoo asks how to show prices before a Business's first session
        new_test_user(self.env, login="card_cashier", password="card_cashier", groups="base.group_user,point_of_sale.group_pos_user")
        self.start_tour("/odoo", "tecbase_till_card", login="card_cashier")

    def test_operations(self):
        admin = self.env.ref("base.user_admin")
        admin.group_ids += self.env.ref("stock.group_stock_picking_batch")
        house, _van = self.env["stock.warehouse"].create([{"name": "Card House", "code": "CARD"}, {"name": "Card Van", "code": "CVAN"}])
        receipts = house.in_type_id
        receipts.name, house.out_type_id.name = "Card Receipts", "Card Deliveries"
        house.out_type_id.favorite_user_ids = admin

        def transfer(name, state, days=1, **vals):
            picking = self.env["stock.picking"].create({"name": f"CARD/{name}", "picking_type_id": receipts.id, "scheduled_date": datetime.now() + timedelta(days=days), **vals})
            picking.state = state
            return picking

        first = transfer("READY", "assigned")
        transfer("LATE", "assigned", days=-3)
        transfer("BACK", "assigned", backorder_id=first.id)
        transfer("WAITING", "confirmed")
        self.env["stock.picking.batch"].create({"name": "Card Batch", "picking_type_id": receipts.id})
        self.start_tour("/odoo", "tecbase_overview_cards", login="admin", timeout=120)

    def test_one_warehouse(self):
        # Failure path: no warehouse buttons with one warehouse, and no New operation type for a user who is no manager.
        company = self.env["res.company"].create({"name": "Card Company"})
        self.assertEqual(self.env["stock.warehouse"].search_count([("company_id", "=", company.id)]), 1)
        new_test_user(self.env, login="card_stock", password="card_stock", groups="base.group_user,stock.group_stock_user", company_id=company.id, company_ids=[Command.set(company.ids)])
        self.start_tour("/odoo", "tecbase_overview_one_warehouse", login="card_stock")
