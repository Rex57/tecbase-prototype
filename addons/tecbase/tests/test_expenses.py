from lxml import etree

from odoo import Command
from odoo.addons.hr_expense.tests.common import TestExpenseCommon
from odoo.exceptions import AccessError
from odoo.fields import Domain
from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools.safe_eval import safe_eval

from .test_figures import cards
from .test_menus import visible

STEPS = {"approve": "tecbase.menu_expenses_to_approve", "post": "tecbase.menu_expenses_to_post", "pay": "tecbase.menu_expenses_to_pay", "all": "tecbase.menu_expenses_all"}


@tagged("post_install", "-at_install")
class TestExpenses(TestExpenseCommon):
    """Run 8 T-6 (D4, D9): the lists of the managers, and the three cards of My Expenses."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        company = {"company_id": cls.env.company.id, "company_ids": [Command.set(cls.env.company.ids)]}
        cls.lead, cls.approver, cls.accountant = (
            new_test_user(cls.env, login=login, groups=f"base.group_user,{group}", **company)
            for login, group in (("exp_lead", "hr_expense.group_hr_expense_team_approver"), ("exp_approver", "hr_expense.group_hr_expense_user"), ("exp_invoicing", "account.group_account_invoice")))
        cls.expense_employee.sudo().expense_manager_id = cls.lead
        other = cls.env["hr.employee"].sudo().create({"name": "Another Employee", "expense_manager_id": cls.expense_user_manager.id})
        cls.env["hr.employee"].sudo().create({"name": "Lead", "user_id": cls.lead.id, "expense_manager_id": cls.expense_user_manager.id})

        # One expense in each state, through Odoo's own steps; the amounts add up to a sum that names its parts.
        names = ("draft", "submitted", "approved", "posted", "paid", "refused", "card")
        cls.expenses = dict(zip(names, (
            cls.env["hr.expense"].create({"name": name, "employee_id": cls.expense_employee.id, "product_id": cls.product_c.id, "total_amount_currency": 10 * 2**n, "tax_ids": False,
                                          "payment_mode": "company_account" if name == "card" else "own_account"}) for n, name in enumerate(names)), strict=True))
        cls.expenses["other"] = cls.expenses["submitted"].copy({"name": "other", "employee_id": other.id})
        cls.of(*names[1:], "other").action_submit()
        for name in ("approved", "posted", "paid"):  # one by one: together they get one journal entry
            cls.expenses[name].with_user(cls.expense_user_manager).action_approve()
        cls.expenses["refused"].with_user(cls.expense_user_manager)._do_refuse("no receipt")
        done = cls.of("posted", "paid")
        done.account_move_id.action_post()
        paid = cls.expenses["paid"].account_move_id
        cls.env["account.payment.register"].with_context(active_model="account.move", active_ids=paid.ids).create({})._create_payments()

    @classmethod
    def of(cls, *names):
        return cls.env["hr.expense"].browse([cls.expenses[name].id for name in names])

    def shown(self, user, action, filters=True):
        """The names that a user finds behind an action: its domain and the filters that it sets."""
        env = self.env(user=user)
        data = env["ir.actions.act_window"]._for_xml_id(action)
        search = etree.fromstring(env["hr.expense"].get_view(data["search_view_id"][0], "search")["arch"])
        domain = Domain(safe_eval(data["domain"] or "[]"))
        context = safe_eval(data["context"])
        self.assertFalse([key for key in context if key.startswith("searchpanel_default")])
        for name in [key.removeprefix("search_default_") for key in context if key.startswith("search_default_")] if filters else ():
            [node] = search.xpath(f"//filter[@name='{name}']")
            domain &= Domain(safe_eval(node.get("domain"), {"uid": user.id}))
        found = env["hr.expense"].search(domain)
        return {name for name, expense in self.expenses.items() if expense.id in found.ids}

    def test_states(self):
        self.assertEqual({name: expense.state for name, expense in self.expenses.items()} | {"paid": "paid"}, {
            "draft": "draft", "submitted": "submitted", "approved": "approved", "posted": "approved", "paid": "paid", "refused": "refused", "card": "submitted", "other": "submitted"})
        self.assertIn(self.expenses["paid"].state, ("in_payment", "paid"))
        self.assertEqual(self.expenses["posted"].account_move_id.state, "posted")

    def test_steps(self):
        team = {"approve": {"submitted", "card"}, "post": {"approved"}, "pay": {"posted"}, "all": set(self.expenses) - {"other"}}
        everyone = {**team, "approve": {"submitted", "card", "other"}, "all": set(self.expenses)}
        for user, expected in ((self.lead, team), (self.approver, everyone), (self.expense_user_manager, everyone)):
            for step, menu in STEPS.items():
                with self.subTest(step, user=user.login):
                    self.assertTrue(visible(self.env, user, menu))
                    self.assertEqual(self.shown(user, self.env.ref(menu).action.get_external_id()[self.env.ref(menu).action.id]), expected[step])

    def test_no_approver(self):
        # Failure path: without approval rights, none of the menus; My Expenses has no one else's expense, also without its filters.
        mine = "hr_expense.hr_expense_actions_my_all"
        for user in (self.expense_user_employee, self.accountant):
            for menu in (*STEPS.values(), "hr_expense.menu_hr_expense_expenses_to_process"):
                with self.subTest(menu, user=user.login):
                    self.assertFalse(visible(self.env, user, menu))
            self.assertTrue(visible(self.env, user, "hr_expense.menu_hr_expense_my_expenses_all"))
        self.assertEqual(self.shown(self.expense_user_employee, mine), {"draft", "submitted", "approved", "posted", "card"} | ({"paid"} if self.expenses["paid"].state == "in_payment" else set()))
        self.assertEqual(self.shown(self.expense_user_employee, mine, filters=False), set(self.expenses) - {"other"})
        self.assertEqual(self.shown(self.accountant, mine, filters=False), set())
        self.assertEqual(self.shown(self.lead, mine), set())  # an approver's own

    def test_invoicing_administrator(self):
        # Run 8 D15, failure path: the Invoicing role "Administrator" opens no one's expenses, on no route.
        user = new_test_user(self.env, login="exp_invoicing_admin", groups="base.group_user,account.group_account_manager", company_id=self.env.company.id, company_ids=[Command.set(self.env.company.ids)])
        Expense = self.env["hr.expense"].with_user(user)
        with self.subTest("search"):
            self.assertFalse(Expense.search([("id", "in", self.of(*self.expenses).ids)]))
        for name in self.expenses:
            expense = Expense.browse(self.expenses[name].id)
            for route, call in (("read", lambda: expense.read(["name", "total_amount"])), ("write", lambda: expense.write({"name": "x"})), ("delete", lambda: expense.unlink())):
                with self.subTest(route, expense=name), self.assertRaises(AccessError):
                    call()
        entry = self.expenses["posted"].account_move_id.with_user(user)
        self.env.invalidate_all()
        self.assertTrue(entry.read(["name", "amount_total"]))  # the accounts are the administrator's
        self.assertFalse(entry.expense_ids)
        self.assertFalse(visible(self.env, user, "tecbase.menu_account_employee_expenses"))

    def test_cards(self):
        def money(amount):
            return self.env.company.currency_id.format(amount)

        def amounts(user, domain=()):
            return {key: value for key, (value, _note, _tone) in cards(self.env["hr.expense"].with_user(user), list(domain)).items()}

        # 10; 20 and the company card's 640; 40 approved and 80 posted, not yet paid back.
        self.assertEqual(amounts(self.expense_user_employee), {"draft": money(10), "submitted": money(660), "approved": money(120)})
        # D17: a search does not change them.
        self.assertEqual(amounts(self.expense_user_employee, [("payment_mode", "=", "company_account")]), amounts(self.expense_user_employee))
        # D17: a manager's own, not those of the people under the manager.
        boss = self.env["hr.employee"].sudo().create({"name": "Boss", "user_id": self.expense_user_manager.id, "company_id": self.env.company.id})
        self.expense_employee.sudo().parent_id = boss
        self.env["hr.expense"].sudo().create({"name": "boss", "employee_id": boss.id, "product_id": self.product_c.id, "total_amount_currency": 7, "tax_ids": False})
        self.assertEqual(amounts(self.expense_user_manager), {"draft": money(7), "submitted": money(0), "approved": money(0)})
        self.assertEqual(amounts(self.approver), {"draft": money(0), "submitted": money(0), "approved": money(0)})  # no employee, and not the sum of the others


@tagged("post_install", "-at_install")
class TestExpenseCards(HttpCase):
    """The cards of My Expenses in the browser (tours/figure_cards_tour.js)."""

    browser_size = "1440x900"

    def test_click(self):
        admin = self.env.ref("base.user_admin")
        employee = admin.employee_id or self.env["hr.employee"].create({"name": "Card Employee", "user_id": admin.id})
        product = self.env["product.product"].create({"name": "Card Travel", "default_code": "XTRV", "can_be_expensed": True})
        self.env["hr.expense"].search([]).sudo().unlink()
        for name, amount, state in (("Card Taxi", 42, False), ("Card Hotel", 180, "submitted"), ("Card Flight", 300, "approved")):
            self.env["hr.expense"].create({"name": name, "employee_id": employee.id, "product_id": product.id, "total_amount_currency": amount}).approval_state = state
        for name, amount, mode in (("Card Dinner", 500, "own_account"), ("Card Lunch", 700, "company_account")):
            expense = self.env["hr.expense"].create({"name": name, "employee_id": employee.id, "product_id": product.id, "total_amount_currency": amount, "payment_mode": mode, "tax_ids": False})
            if mode == "own_account":
                expense.action_submit()  # no approver: approved at once
                expense.account_move_id.action_post()
            else:
                expense.approval_state = "approved"
        for size in ("1440x900", "390x844"):
            with self.subTest(size):
                self.browser_size = size
                self.start_tour("/odoo", "tecbase_expense_cards", login="admin", timeout=120)
                self.assertEqual(self.env["hr.expense"].search_count([]), 5)  # the dropped file made none (F19)

    def test_duplicates_text(self):
        # Run 8 F23: the dialog names the category, as the column under its text.
        arch = self.env["hr.expense.approve.duplicate"].get_view()["arch"]
        self.assertIn("These expenses have the same employee, amount and category. Check that none is a duplicate.", arch)
        self.assertNotIn("and product than", arch)

    def test_nothing_to_do(self):
        self.env["hr.expense"].search([]).sudo().unlink()
        for size in ("1440x900", "390x844"):
            with self.subTest(size):
                self.browser_size = size
                self.start_tour("/odoo", "tecbase_expense_steps", login="admin")
