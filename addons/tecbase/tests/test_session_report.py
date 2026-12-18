import json
from urllib.parse import quote

from freezegun import freeze_time

from odoo.addons.point_of_sale.tests.common import CommonPosTest
from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged


@tagged("post_install", "-at_install")
class TestSessionReport(CommonPosTest):
    """Run 8b T-12 (D7): Point of Sale / Reporting / Session Report, a Dashboard page of the last closed session of the search's tills:
    Payments (Expected, Counted, Difference per payment method, Total), another session by a choice, Export PDF as Odoo's Sales Details."""

    def setUp(self):
        super().setUp()
        self.till = self.pos_config_usd
        self.product = self.env["product.product"].create({"name": "Report Kopi", "list_price": 10, "available_in_pos": True, "taxes_id": []})
        self.money = self.till.currency_id.format
        self.Session = self.env["pos.session"]

    def session(self, cash, bank, counted, day, opening=0):
        """A session of the till closed on the day: the drawer counted at the opening (empty by default), one order paid in cash and one by
        bank, cash counted."""
        with freeze_time(f"{day} 02:00:00"):
            self.till.open_ui()
            session = self.till.current_session_id
            session.set_opening_control(opening, "")
            for method, amount in ((self.cash_payment_method, cash), (self.bank_payment_method, bank)):
                self.create_backend_pos_order({"pos_config": self.till, "line_data": [{"product_id": self.product.id, "price_unit": amount}],
                                               "payment_data": [{"payment_method_id": method.id}]})
            self.assertEqual(session.close_session_from_ui({self.cash_payment_method.id: counted}), {"status": True})
        return session

    def report(self, session=None, domain=None):
        return self.Session.tecbase_panels(domain if domain is not None else [("config_id", "=", self.till.id)], "session", **({"session_id": session.id} if session else {}))

    def test_payments(self):
        # 30 in cash expected in the drawer, 25 counted: 5 short; 20 by bank, as expected.
        session = self.session(30, 20, 25, "2026-03-10")
        [table] = self.report()
        self.assertEqual([column["label"] for column in table["columns"]], [f"{self.till.name}, 10 Mar", "Expected", "Counted", "Difference"])
        money = self.money
        self.assertEqual(table["rows"], [["Cash", money(30), money(25), money(-5)], ["Bank", money(20), money(20), money(0)], ["Total", money(50), money(45), money(-5)]])
        self.assertTrue(table["total"])
        # Each method's row is Odoo's sales details of the same session (its Session Report).
        details = self.env["report.point_of_sale.report_saledetails"].get_sale_details(config_ids=self.till.ids, session_ids=session.ids)
        self.assertEqual(table["rows"][:-1], [[self.env["pos.payment.method"].browse(payment["id"]).name, *(money(payment[key]) for key in ("final_count", "money_counted", "money_difference"))]
                                              for payment in details["payments"]])

    def test_cash_row_from_the_close(self):
        # Review F1 (D12): the cash row is the close's figures, as the till's closing window and the Sessions list. The last closing left 30
        # in the drawer; the cashier counts 50 at the opening, sells 10 in cash, so 60 is expected; 55 counted: 5 short. Odoo's sales
        # details count the 20 put in at the opening as a difference too.
        self.session(30, 0, 30, "2026-03-09")
        session = self.session(10, 0, 55, "2026-03-10", opening=50)
        [table] = self.report()
        money = self.money
        self.assertEqual(table["rows"][0], ["Cash", money(60), money(55), money(-5)])
        self.assertEqual(table["rows"][-1], ["Total", money(60), money(55), money(-5)])
        self.assertEqual(table["rows"][0][3], money(session.tecbase_cash_difference))  # the Sessions list's Cash Difference

    def test_cash_without_payment(self):
        # Review F7 (F21): a session with no cash payment: Odoo's sales details name its cash line "Cash <session>", with no method; the row
        # is the till's cash method's name.
        with freeze_time("2026-03-10 02:00:00"):
            self.till.open_ui()
            session = self.till.current_session_id
            session.set_opening_control(0, "")
            self.create_backend_pos_order({"pos_config": self.till, "line_data": [{"product_id": self.product.id, "price_unit": 20}],
                                           "payment_data": [{"payment_method_id": self.bank_payment_method.id}]})
            self.assertEqual(session.close_session_from_ui({self.cash_payment_method.id: 0}), {"status": True})
        [table] = self.report()
        self.assertEqual([row[0] for row in table["rows"]], [self.cash_payment_method.name, self.bank_payment_method.name, "Total"])
        self.assertEqual(self.cash_payment_method.name, "Cash")

    def test_choice_of_session(self):
        # The last closed session first; the choice names the closed sessions of the search, the newest first; another one by its id. An open
        # session is no choice, and a session of another till's search is not shown.
        older = self.session(10, 5, 10, "2026-03-09")
        newer = self.session(30, 20, 30, "2026-03-10")
        with freeze_time("2026-03-11 02:00:00"):
            self.till.open_ui()  # open: not closed yet
        [table] = self.report()
        self.assertEqual((table["chosen"], [choice["id"] for choice in table["choices"]]), (newer.id, [newer.id, older.id]))
        self.assertEqual([choice["label"] for choice in table["choices"]], [f"{newer.name}, 10 Mar", f"{older.name}, 9 Mar"])
        [table] = self.report(older)
        self.assertEqual((table["chosen"], table["columns"][0]["label"], table["rows"][-1]), (older.id, f"{self.till.name}, 9 Mar", ["Total", *map(self.money, (15, 15, 0))]))
        # A session that is not in the search is no choice: the search's last closed session shows.
        self.assertEqual(self.report(older, [("id", "=", newer.id)])[0]["chosen"], newer.id)

    def test_pdf(self):
        # Export PDF is Odoo's Sales Details PDF of the chosen session, with the data of Odoo's own Session Report.
        session = self.session(30, 20, 130, "2026-03-10")
        [table] = self.report()
        data = self.env["pos.daily.sales.reports.wizard"].new({"pos_session_id": session.id})._get_report_data()
        self.assertEqual(table["pdf"], f"/report/pdf/point_of_sale.report_saledetails?options={quote(json.dumps(data))}")
        pdf = self.env["ir.actions.report"].with_context(force_report_rendering=True)._render_qweb_pdf("point_of_sale.report_saledetails", data=data)[0]
        self.assertEqual(pdf[:5], b"%PDF-")

    def test_no_closed_session(self):
        # No closed session: no panel, so the page shows its empty text; an open session alone is no report.
        self.assertEqual(self.report(), [])
        self.till.open_ui()
        self.assertEqual(self.report(), [])

    def test_rights(self):
        # A user without Point of Sale rights gets an access error.
        self.session(30, 20, 130, "2026-03-10")
        for login, groups in (("report.employee", "base.group_user"), ("report.seller", "sales_team.group_sale_salesman"), ("report.accountant", "account.group_account_invoice")):
            with self.subTest(login=login), self.assertRaises(AccessError):
                self.Session.with_user(new_test_user(self.env, login, groups=groups)).tecbase_panels([], "session")
