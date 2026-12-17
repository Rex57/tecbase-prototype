from lxml import etree

from odoo import Command
from odoo.addons.tecbase.models.account_move import AccountMove
from odoo.addons.hr_expense.tests.common import TestExpenseCommon
from odoo.exceptions import AccessError, MissingError, UserError
from odoo.fields import Domain
from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools import convert_file
from odoo.tools.safe_eval import safe_eval

from .test_figures import cards
from .test_menus import visible

def reverse(method):
    """The step of the button "Reverse" (refund_moves) or "Reverse and Create Invoice" (modify_moves)."""
    def step(moves):
        wizard = moves.env["account.move.reversal"].with_context(active_model="account.move", active_ids=moves.ids).create({"journal_id": moves.journal_id.id})
        getattr(wizard, method)()
    return step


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

    def bookkeepers(self):
        """The two roles of Invoicing: "Administrator" and "Invoicing"."""
        manager = new_test_user(self.env, login="exp_bookkeeper", groups="base.group_user,account.group_account_manager", company_id=self.env.company.id, company_ids=[Command.set(self.env.company.ids)])
        return manager, self.accountant

    def test_entry_of_an_expense(self):
        # Run 8 F24: both roles open the bill and the entry of an expense; the expense itself stays closed (D15).
        card = self.env["hr.expense"].create({"name": "fuel", "employee_id": self.expense_employee.id, "product_id": self.product_c.id, "total_amount_currency": 5000, "payment_mode": "company_account"})
        card.action_submit()
        card.with_user(self.expense_user_manager).action_approve()
        card.account_move_id.action_post()
        expenses = {"draft bill": self.expenses["approved"], "posted bill": self.expenses["posted"], "card": card}
        self.assertEqual([expense.account_move_id.state for expense in expenses.values()], ["draft", "posted", "posted"])

        def form(user, move):
            self.env.flush_all()
            self.env.invalidate_all()
            move = move.with_user(user)
            arch = etree.fromstring(move.get_view(self.env.ref("account.view_move_form").id)["arch"])
            [values] = move.web_read({field.get("name"): {} for field in arch.xpath("//field[not(ancestor::field)]")})
            self.assertEqual(bool(values["tax_totals"]), move.is_invoice(include_receipts=True))  # the entry of a company card has no such block
            return values["nb_expenses"], (values["tax_totals"], move.read(["amount_untaxed", "amount_tax", "amount_total", "amount_residual"]))

        def lines(move):
            return sorted((line.account_id.id, line.balance, line.tax_ids.ids) for line in move.line_ids)

        manager, accountant = self.bookkeepers()
        for user in (manager, accountant):
            for name, expense in expenses.items():
                with self.subTest(name, user=user.login):
                    move = expense.account_move_id
                    mine, theirs = form(user, move), form(self.env.user, move)
                    self.assertEqual(mine[1], theirs[1])
                    self.assertEqual((mine[0], theirs[0]), (0, 1))  # F27: no button to an expense that the user may not open
                    form(user, move)
                    for field in ("name", "total_amount", "payment_mode"):
                        with self.assertRaises(AccessError):
                            expense.with_user(user).read([field])
                    with self.assertRaises(AccessError):
                        expense.with_user(user).write({"name": "x"})
                    self.assertFalse(self.env["hr.expense"].with_user(user).search([("id", "=", expense.id)]))
        for name, expense in expenses.items():
            with self.subTest(name):
                move = expense.account_move_id.with_user(manager)
                before = lines(move)
                for step, state in (("button_draft", "draft"), ("action_post", "posted")):
                    if move.state != state:
                        self.env.flush_all()
                        self.env.invalidate_all()
                        getattr(move, step)()
                        self.assertEqual(move.state, state)
                self.env.flush_all()
                self.assertEqual(lines(move), before)

    def test_bill_taken_back(self):
        # Run 8 D18: a bill that is cancelled, reversed or deleted leaves its expense alike for each user who may do it, also without a right on expenses.
        Expense = self.env["hr.expense"]
        numbers = iter(range(100))

        def bill(posted):
            number = next(numbers)  # each with its own amount: Odoo asks first before a manager approves the same one again
            expense = Expense.create({"name": f"taxi {number}", "employee_id": self.expense_employee.id, "product_id": self.product_c.id, "total_amount_currency": 1000 + number, "tax_ids": False})
            expense.action_submit()
            expense.with_user(self.expense_user_manager).action_approve()
            if posted:
                expense.account_move_id.action_post()
            self.env.flush_all()
            self.env.invalidate_all()
            return expense, expense.account_move_id

        steps = {
            "cancel a draft": (False, lambda move: move.button_cancel()), "cancel": (True, lambda move: move.button_cancel()),
            "reverse": (True, reverse("refund_moves")), "reverse and make a new one": (True, reverse("modify_moves")), "delete": (False, lambda move: move.unlink()),
        }
        roles = {"admin": self.env.user, **{user.login: user for user in self.bookkeepers()}}
        for name, (posted, step) in steps.items():
            after = {}
            for role, user in roles.items():
                with self.subTest(name, role=role):
                    other, _move = bill(posted)
                    expense, move = bill(posted)
                    step(move.with_user(user))
                    self.env.flush_all()
                    self.env.invalidate_all()
                    after[role] = (expense.state, expense.approval_state, expense.account_move_id)
                    self.assertEqual(after[role], (*(("submitted",) * 2 if name == "delete" else ("approved",) * 2), self.env["account.move"]))
                    self.assertTrue(other.account_move_id)  # the link of no other bill
                    if role != "admin":  # the expense stays closed (D15)
                        mine = expense.with_user(user)
                        for call in (lambda: mine.read(["name"]), lambda: mine.write({"name": "x"})):
                            with self.assertRaises(AccessError):
                                call()
                        self.assertFalse(mine.search([("id", "=", expense.id)]))
                    if name == "cancel":  # it gets a new bill, through Odoo's own steps
                        expense.action_reset()
                        expense.action_submit()
                        expense.with_user(self.expense_user_manager).action_approve()
                        self.assertEqual((expense.state, expense.account_move_id.state), ("approved", "draft"))
                        self.assertNotEqual(expense.account_move_id, move)
            with self.subTest(name, role="without a right on the bill"):
                expense, move = bill(posted)
                with self.assertRaises(AccessError):
                    step(move.with_user(self.expense_user_employee))
                self.env.invalidate_all()
                self.assertEqual((expense.state, expense.account_move_id), ("approved", move))

    def reinvoiced(self, order=True, date=False):
        """A posted bill of an expense that the customer pays: the expense, its bill and the customer's order, with 1 ordered, 1 delivered and 1 to invoice."""
        fee = self.env["product.product"].create({"name": "Customer's taxi", "type": "service", "can_be_expensed": True, "invoice_policy": "delivery", "reinvoice_policy": "sales_price", "list_price": 10, "taxes_id": False, "supplier_taxes_id": False})
        self.env.user.sudo().group_ids += self.env.ref("sales_team.group_sale_manager")
        orders = self.env["sale.order"]
        if order:
            orders = orders.create({"partner_id": self.partner_a.id, "order_line": [Command.create({"product_id": self.product_a.id, "price_unit": 1, "tax_ids": False})]})
            orders.action_confirm()
        analytic = self.env["account.analytic.account"].sudo().create({"name": "customer's taxi", "plan_id": self.env["account.analytic.plan"].sudo().search([], limit=1).id})
        expense = self.env["hr.expense"].create({"name": "customer's taxi", "analytic_distribution": {str(analytic.id): 100}, "employee_id": self.expense_employee.id, "product_id": fee.id, "total_amount_currency": 1000 + fee.id, "tax_ids": False, "sale_order_id": orders.id})
        self.bill_again(expense, date)
        self.assertEqual(self.on_order(orders), ([(1, 1, 1)], 11) if order else ([], 0))
        return expense, expense.account_move_id, orders

    def bill_again(self, expense, date=False):
        if expense.account_move_id:
            return expense.account_move_id.action_post()
        if expense.approval_state != "submitted":
            if expense.approval_state:
                expense.action_reset()
            expense.action_submit()
        expense.with_user(self.expense_user_manager).action_approve()
        if date:
            expense.account_move_id.invoice_date = date
        expense.account_move_id.action_post()

    def on_order(self, order):
        self.env.flush_all()
        self.env.invalidate_all()
        return [(line.product_uom_qty, line.qty_delivered, line.qty_to_invoice) for line in order.order_line.filtered("is_expense").sorted("id")], order.amount_total

    def test_bill_taken_back_on_the_order(self):
        # Run 8 D22: the bill of an expense that the customer pays leaves the customer's order alike for each user who may take it back.
        def reset_and_delete(moves):
            moves.button_draft()
            moves.unlink()

        steps = {"cancel": lambda moves: moves.button_cancel(), "reset from the list": lambda moves: moves.action_reset_selected_to_draft(),
                 "reverse": reverse("refund_moves"), "reverse and make a new one": reverse("modify_moves"), "reset, then delete": reset_and_delete}
        for role, user in {"admin": self.env.user, **{user.login: user for user in self.bookkeepers()}}.items():
            _kept, _move, kept = self.reinvoiced()
            for name, step in steps.items():
                with self.subTest(name, role=role):
                    expense, move, order = self.reinvoiced()
                    if name in ("cancel", "reset from the list"):  # two bills at once, one that no customer pays
                        move += self.reinvoiced(order=False)[1]
                    step(move.with_user(user))
                    self.assertEqual(self.on_order(order), ([(0, 0, 0)], 1))
                    self.assertEqual(self.on_order(kept), ([(1, 1, 1)], 11))
                    self.bill_again(expense)
                    self.assertEqual(self.on_order(order), ([(0, 0, 0), (1, 1, 1)], 11))  # the expense stands on it once
                    if role != "admin":  # no new right
                        with self.assertRaises(AccessError):
                            expense.with_user(user).read(["name"])

    def test_delete_of_an_old_draft(self):
        # Run 8 F48: a draft bill whose expense still stands on the order, as a bookkeeper's Reset to Draft left it before D22; its delete leaves the order as admin's does.
        for role, user in {**{user.login: user for user in reversed(self.bookkeepers())}, "admin": self.env.user}.items():  # "Invoicing" first: it may delete only the last bill of the chain
            with self.subTest(role=role):
                expense, move, order = self.reinvoiced()
                super(AccountMove, move.with_user(self.accountant)).button_draft()  # Odoo's reset with a bookkeeper's rights, without D22's step
                self.assertEqual((move.state, self.on_order(order)), ("draft", ([(1, 0, 0)], 11)))
                move.with_user(user).unlink()
                self.assertEqual(self.on_order(order), ([(0, 0, 0)], 1))
                self.assertEqual((expense.state, expense.approval_state, expense.account_move_id), ("submitted", "submitted", self.env["account.move"]))  # D18

    def test_refused_step_leaves_the_order(self):
        # Run 8 D22, failure path: a step that Odoo refuses leaves the order, the link and the state as they were.
        def same(expense, move, order):
            self.assertEqual(self.on_order(order), ([(1, 1, 1)], 11))
            self.assertEqual((expense.state, expense.account_move_id, move.state), ("approved", move, "posted"))

        steps = {"cancel": lambda moves: moves.button_cancel(), "reset": lambda moves: moves.button_draft(), "reset from the list": lambda moves: moves.action_reset_selected_to_draft(),
                 "reverse": reverse("refund_moves"), "reverse and make a new one": reverse("modify_moves"), "delete": lambda moves: moves.unlink()}
        old, old_move, old_order = self.reinvoiced(date="2020-01-15")
        self.assertEqual(old_move.date.year, 2020)
        _other, cancelled, _none = self.reinvoiced(order=False)
        cancelled.button_cancel()
        expense, move, order = self.reinvoiced()
        for name, step in steps.items():
            with self.subTest(name, role="a plain employee"):
                with self.assertRaises(AccessError):
                    step(move.with_user(self.expense_user_employee))
                same(expense, move, order)
        bookkeepers = self.bookkeepers()
        for user in bookkeepers:
            with self.subTest("a batch with a cancelled bill", user=user.login):
                with self.assertRaises(UserError):
                    (move + cancelled).with_user(user).button_cancel()
                same(expense, move, order)
        self.env.company.purchase_lock_date = "2020-12-31"
        for user in (self.env.user, *bookkeepers):
            for name in ("cancel", "reset", "reset from the list", "delete"):
                with self.subTest(name, user=user.login, role="a locked date"):
                    with self.assertRaises(UserError):
                        steps[name](old_move.with_user(user))
                    same(old, old_move, old_order)
            with self.subTest("from the list, one of two is locked", user=user.login):
                _expense, open_move, open_order = self.reinvoiced()
                (old_move + open_move).with_user(user).action_reset_selected_to_draft()
                same(old, old_move, old_order)
                self.assertEqual((open_move.state, self.on_order(open_order)), ("draft", ([(0, 0, 0)], 1)))

    def test_split(self):
        # Run 8 F25, failure path: Odoo's split wizard gives no name and no amount of another's expense to the two roles, also after an update.
        Wizard = self.env["hr.expense.split.wizard"]
        for update in (False, True):
            if update:
                self.env.ref("hr_expense.ir_rule_hr_expense_split_accountant").group_id = self.env.ref("account.group_account_invoice")
                convert_file(self.env, "tecbase", "data/tecbase_data.xml", {}, mode="update")
            for user in (self.bookkeepers() if not update else self.env["res.users"].search([("login", "in", ("exp_bookkeeper", "exp_invoicing"))])):
                for name in ("draft", "submitted", "approved"):
                    with self.subTest(name, user=user.login, update=update):
                        with self.assertRaises(AccessError):
                            Wizard.with_user(user).create({"expense_id": self.expenses[name].id})
                        wizard = Wizard.create({"expense_id": self.expenses[name].id})
                        self.env.flush_all()
                        self.env.invalidate_all()
                        with self.assertRaises(AccessError):
                            wizard.with_user(user).read(["expense_id", "total_amount_currency_original"])
        # An employee still splits an own expense, and an approver one of the team.
        for user, name in ((self.expense_user_employee, "draft"), (self.lead, "submitted")):
            with self.subTest(name, user=user.login):
                self.env.invalidate_all()
                action = self.expenses[name].with_user(user).action_split_wizard()
                wizard = Wizard.with_user(user).browse(action["res_id"])
                self.assertEqual(len(wizard.expense_split_line_ids), 2)
                wizard.action_split_expense()
                self.assertEqual(len(self.env["hr.expense"].search([("split_expense_origin_id", "=", self.expenses[name].id)])), 2)

    def test_split_onchange(self):
        # Run 8 F31, failure path: the wizard's onchange, which makes no record, gives the amount of another's expense to no user.
        def onchange(user, name, *fields):
            self.env.flush_all()
            self.env.invalidate_all()
            Wizard = self.env["hr.expense.split.wizard"].with_user(user)
            return Wizard.onchange({"expense_id": self.expenses[name].id}, ["expense_id"], {field: {} for field in ("expense_id", *fields)})["value"]

        amount, currency = "total_amount_currency_original", "currency_id"
        for user in (self.expense_user_employee, *self.bookkeepers()):
            for fields in ([amount], ["split_possible"], [currency], [currency, amount], [amount, currency, "split_possible"]):
                with self.subTest(user=user.login, fields=fields), self.assertRaises(AccessError):
                    onchange(user, "other", *fields)
        for user, name, total in ((self.expense_user_employee, "draft", 10), (self.lead, "submitted", 20)):
            with self.subTest(name, user=user.login):
                self.assertEqual(onchange(user, name, currency, amount)[amount], total)

    def test_split_lines(self):
        # Run 8 D19, failure path: the lines of the split wizard give nothing of an expense that the user may not read, on no route, also after an update.
        rule = self.env.ref("hr_expense.access_hr_expense_split_manager")
        rule.domain = False
        convert_file(self.env, "tecbase", "data/tecbase_data.xml", {}, mode="update")
        plain = new_test_user(self.env, login="exp_plain", groups="base.group_user", company_id=self.env.company.id, company_ids=[Command.set(self.env.company.ids)])
        Line, Wizard, Expense = (self.env[model] for model in ("hr.expense.split", "hr.expense.split.wizard", "hr.expense"))
        spec = {"name": {}, "total_amount_currency": {}, "employee_id": {"fields": {"display_name": {}}}, "expense_id": {"fields": {"display_name": {}}}}

        def values(expense, name="mine"):
            return {"name": name, "product_id": self.product_c.id, "employee_id": self.expense_employee.id, "expense_id": expense.id, "total_amount_currency": 1}

        def gives(call):
            """What a route gives: nothing when it is refused. Each route starts from the same records."""
            self.env.flush_all()
            self.env.invalidate_all()
            with self.env.cr.savepoint() as savepoint:
                try:
                    return call()
                except AccessError:
                    return None
                finally:
                    self.env.invalidate_all(flush=False)
                    savepoint.rollback()

        for user in (plain, *self.bookkeepers()):
            user.group_ids += self.env.ref("base.group_allow_export")
            employee = self.env["hr.employee"].sudo().create({"name": user.login, "user_id": user.id, "company_id": self.env.company.id})
            own = Expense.create({"name": f"own {user.login}", "employee_id": employee.id, "product_id": self.product_c.id, "total_amount_currency": 8, "tax_ids": False})
            mine = Line.with_user(user).create(values(own))
            for state in ("draft", "submitted", "approved"):
                expense = self.expenses[state]
                owners = Line.create(values(expense, "secret"))
                line, Lines, Wizards = owners.with_user(user), Line.with_user(user), Wizard.with_user(user)
                routes = {
                    "create": lambda: Lines.create(values(expense)).read(["name", "display_name"]),
                    "create with the defaults": lambda: Lines.with_context(default_expense_id=expense.id).create({}).read(["name", "total_amount_currency"]),
                    "web_save": lambda: Lines.web_save(values(expense), spec),
                    "read": lambda: line.read(["name", "total_amount_currency"]),
                    "web_read": lambda: line.web_read(spec),
                    "search_read": lambda: Lines.search_read([("expense_id", "=", expense.id)], ["name"]),
                    "search on the expense's name": lambda: Lines.search([("expense_id.name", "=", expense.name)]).ids,
                    "name_search": lambda: Lines.name_search("secret"),
                    "read_group": lambda: [row for row in Lines.formatted_read_group([("expense_id", "=", expense.id)], ["name"], ["total_amount_currency:sum"]) if row["name"]],
                    "write": lambda: line.write({"name": "x"}),
                    "delete": lambda: line.unlink(),
                    "copy": lambda: line.copy().read(["name"]),
                    "copy_data": lambda: line.copy_data(),
                    "export_data": lambda: line.export_data(["name", "expense_id/name"])["datas"],
                    "default_get": lambda: Lines.with_context(default_expense_id=expense.id).default_get(["name", "expense_id", "total_amount_currency"]),
                    "onchange, a new line": lambda: Lines.with_context(default_expense_id=expense.id).onchange({}, [], spec),
                    "onchange, the expense typed": lambda: Lines.onchange(values(expense), ["expense_id"], spec)["value"].get("expense_id"),
                    "onchange of the line": lambda: line.onchange({"product_id": self.product_a.id}, ["product_id"], {**spec, "currency_id": {}})["value"],
                    "an own line moved": lambda: mine.write({"expense_id": expense.id}) and mine.read(["expense_id"]),
                    "an own line moved with web_save": lambda: mine.web_save({"expense_id": expense.id}, spec),
                    "the wizard, a new line": lambda: Wizards.create({"expense_id": own.id, "expense_split_line_ids": [Command.create(values(expense))]}).expense_split_line_ids.read(["name"]),
                    "the wizard, their line": lambda: Wizards.create({"expense_id": own.id, "expense_split_line_ids": [Command.link(owners.id)]}).expense_split_line_ids.read(["name"]),
                    "the wizard, their line with web_save": lambda: Wizards.web_save({"expense_id": own.id, "expense_split_line_ids": [Command.link(owners.id)]}, {"expense_split_line_ids": {"fields": spec}}),
                    "the wizard, a set of lines": lambda: Wizards.web_save({"expense_id": own.id, "expense_split_line_ids": [Command.set(owners.ids)]}, {"expense_split_line_ids": {"fields": spec}}),
                    "the wizard's onchange": lambda: Wizards.onchange({"expense_id": own.id, "expense_split_line_ids": [Command.link(owners.id)]}, ["expense_split_line_ids"], {"expense_split_line_ids": {"fields": spec}, "total_amount_currency": {}})["value"],
                }
                for route, call in routes.items():
                    with self.subTest(route, user=user.login, state=state):
                        self.assertFalse(gives(call))
                with self.subTest("nothing changed", user=user.login, state=state):
                    self.env.invalidate_all()
                    self.assertEqual((owners.exists().name, owners.wizard_id.id, owners.expense_id, mine.sudo().expense_id), ("secret", False, expense, own))
            with self.subTest("an own line", user=user.login):
                self.assertEqual(mine.web_read(spec)[0]["expense_id"]["display_name"], own.display_name)

    def test_split_still_works(self):
        # Run 8 D19: who may read an open expense splits it, with a line more and one less, as the wizard's list does it.
        for user, name in ((self.expense_user_employee, "draft"), (self.lead, "submitted"), (self.approver, "other"), (self.expense_user_manager, "card")):
            with self.subTest(name, user=user.login):
                self.env.flush_all()
                self.env.invalidate_all()
                expense = self.expenses[name].with_user(user)
                wizard = self.env["hr.expense.split.wizard"].with_user(user).browse(expense.action_split_wizard()["res_id"])
                first, second = wizard.expense_split_line_ids
                new = self.env["hr.expense.split"].with_user(user).with_context(default_expense_id=expense.id).onchange(
                    {}, [], {field: {} for field in ("name", "expense_id", "product_id", "employee_id", "company_id", "currency_id")})["value"]  # the list's "Add a line"
                total = expense.total_amount_currency
                wizard.web_save({"expense_split_line_ids": [
                    Command.update(first.id, {"total_amount_currency": total - 3}), Command.delete(second.id), Command.create({**new, "total_amount_currency": 3})]}, {"split_possible": {}})
                self.assertTrue(wizard.split_possible)
                wizard.action_split_expense()
                self.env.invalidate_all()
                parts = self.env["hr.expense"].search([("split_expense_origin_id", "=", expense.id)])
                self.assertEqual(sorted(parts.mapped("total_amount_currency")), [3, total - 3])

    def test_names_of_others(self):
        # Run 8 D23, failure path: an activity and a message, which point to a record by a model and a number, give its name only to who may read the record.
        Models = self.env["ir.model"]
        entry = self.expenses["posted"].account_move_id
        others = {"expense": self.expenses["other"], "gone": self.env["hr.expense"].browse(99999999)}
        plain = new_test_user(self.env, login="exp_plain", groups="base.group_user", company_id=self.env.company.id, company_ids=[Command.set(self.env.company.ids)])
        employee = self.env["hr.employee"].sudo().create({"name": "Plain", "user_id": plain.id, "company_id": self.env.company.id})
        own = self.env["hr.expense"].create({"name": "own taxi", "employee_id": employee.id, "product_id": self.product_c.id, "total_amount_currency": 8, "tax_ids": False})
        note = {}  # the message of each user

        def asked(user, record, start=None):
            """The names that the onchange of a new activity and a new message gives, and of those that the user has."""
            values = {"res_model_id": Models._get_id(record._name), "res_model": record._name, "res_id": record.id}
            message = {"model": record._name, "res_id": record.id}
            names = []
            for model, vals, name, mine in (("mail.activity", values, "res_name", start), ("mail.message", message, "record_name", note.get(user))):
                for records in (self.env[model], mine):
                    if records is None:
                        continue
                    self.env.flush_all()
                    self.env.invalidate_all()
                    names.append(records.with_user(user).onchange(vals, list(vals), {name: {}})["value"].get(name) or False)
                names.append(self.env[model].with_user(user).with_context({f"default_{key}": value for key, value in vals.items()}).onchange({}, [], {key: {} for key in (name, *vals)})["value"].get(name) or False)
            return names

        for user in (plain, *self.bookkeepers()):
            Activity = self.env["mail.activity"].with_user(user)
            mine = Activity.create({"summary": "mine"})
            note[user] = self.env["res.partner"].with_user(user).browse(user.partner_id.id).message_post(body="mine")
            for name, record in {**others, **({"entry": entry} if user == plain else {})}.items():
                values = {"res_model_id": Models._get_id(record._name), "res_id": record.id}
                with self.subTest(name, user=user.login):
                    self.assertEqual(asked(user, record, mine), [False] * 6)
                for route, call in {
                    "create": lambda: Activity.create({"summary": "x", **values}),
                    "web_save": lambda: Activity.web_save({"summary": "x", **values}, {"res_name": {}}),
                    "write": lambda: mine.write(values),
                    "an own one, web_save": lambda: mine.web_save(values, {"res_name": {}}),
                    "message, create": lambda: self.env["mail.message"].with_user(user).create({"model": record._name, "res_id": record.id, "body": "x"}),
                    "message, write": lambda: note[user].write({"model": record._name, "res_id": record.id}),
                }.items():
                    with self.subTest(name, user=user.login, route=route), self.assertRaises((AccessError, MissingError)):
                        call()
                self.env.invalidate_all()
                self.assertEqual((mine.res_name, mine.res_id, note[user].record_name), (False, 0, user.partner_id.display_name))
            # What the user may read has its name, as before.
            for record in (self.partner_a, *([own] if user == plain else [entry])):
                with self.subTest("may read", user=user.login, record=record._name):
                    self.assertEqual(asked(user, record, mine), [record.display_name] * 6)
            mine.write({"res_model_id": Models._get_id("res.partner"), "res_id": user.partner_id.id})
            self.assertEqual(mine.read(["res_name"])[0]["res_name"], user.partner_id.display_name)

        # What Odoo itself makes keeps its name, also for a user who may not read the record: the check of the activity is Odoo's own.
        activity = self.expenses["other"].with_user(plain).sudo().activity_schedule("mail.mail_activity_data_todo", user_id=plain.id)
        self.env.flush_all()
        self.env.invalidate_all()
        self.assertEqual(activity.with_user(plain).sudo(False).res_name, "other")
        self.assertEqual(own.with_user(plain).message_post(body="mine").record_name, "own taxi")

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

    def test_bookkeeper_opens_the_bill(self):
        # Run 8 F24: a click in Bills on the bill of an employee's expense, as a user with only the Invoicing role "Administrator".
        new_test_user(self.env, login="bill_bookkeeper", password="bill_bookkeeper", groups="base.group_user,account.group_account_manager")
        worker = self.env["hr.employee"].create({"name": "Bill Worker", "work_contact_id": self.env["res.partner"].create({"name": "Bill Worker"}).id})
        product = self.env["product.product"].create({"name": "Bill Travel", "can_be_expensed": True})
        expense = self.env["hr.expense"].create({"name": "Bill Taxi", "employee_id": worker.id, "product_id": product.id, "total_amount_currency": 42})
        expense.action_submit()
        if not expense.account_move_id:
            expense.action_approve()
        self.assertTrue(expense.account_move_id)
        self.start_tour("/odoo/action-account.action_move_in_invoice?view_type=list", "tecbase_expense_bill", login="bill_bookkeeper")

    def test_employee_splits(self):
        # Run 8 D19: the lines of the split wizard work in the browser for the one who may read the expense.
        user = new_test_user(self.env, login="split_employee", password="split_employee", groups="base.group_user")
        worker = self.env["hr.employee"].create({"name": "Split Worker", "user_id": user.id})
        product = self.env["product.product"].create({"name": "Split Travel", "can_be_expensed": True, "supplier_taxes_id": False})
        expense = self.env["hr.expense"].create({"name": "Split Taxi", "employee_id": worker.id, "product_id": product.id, "total_amount_currency": 90})
        self.start_tour(f"/odoo/action-hr_expense.hr_expense_actions_my_all/{expense.id}", "tecbase_expense_split", login="split_employee")
        self.assertEqual(sorted(self.env["hr.expense"].search([("split_expense_origin_id", "=", expense.id)]).mapped("total_amount_currency")), [15, 30, 45])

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
