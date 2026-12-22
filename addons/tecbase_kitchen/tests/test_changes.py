import json

from odoo import fields
from odoo.tests import tagged

from odoo.addons.pos_self_order.tests.self_order_common_test import SelfOrderCommonTest

from .common import KitchenCommon


@tagged("post_install", "-at_install")
class TestKitchenChanges(KitchenCommon):
    """What the till sends after the first press of Order, and what the board shows then."""

    def setUp(self):
        super().setUp()
        self.order = self.sync(self.payload([(self.laksa, 3, {"note": "Less spicy"}), (self.satay, 6, {})], table_id=self.table.id))
        self.line, self.other_line = self.order.lines
        self.press = self.order.prep_order_ids
        self.prep, self.other_prep = self.press.prep_line_ids
        self.Ticket = self.env["tecbase.kitchen.ticket"].with_user(self.chef)

    def board(self):
        """(name, state, [(dish, quantity, its marks)]) of each ticket."""
        return [(ticket["name"], ticket["state"], [
            (dish["name"], dish["quantity"], *(mark for mark in ("done", "cancelled", "changed") if dish[mark])) for dish in ticket["dishes"]
        ]) for ticket in self.Ticket.get_board()["tickets"]]

    def ticket(self, order=None):
        return self.Ticket.search([("order_id", "=", (order or self.order).id)])

    def dish_of(self, prep_line):
        return self.env["tecbase.kitchen.dish"].sudo().search([("prep_line_id", "=", prep_line.id)])

    def change(self, order=None, dishes=(), key="change", **values):
        """A later sync of an order that the server has. dishes: new ones, on a new press of Order."""
        payload = self.payload(dishes, key=key, uuid=(order or self.order).uuid)
        if not dishes:
            payload["prep_order_ids"] = []
        return self.sync({**payload, **values})

    def prep_change(self, *lines, press=None, links=None, **values):
        """The values of a press that the server has, with the commands of its lines."""
        return {"prep_order_ids": [[1, (press or self.press).id, {"prep_line_ids": list(lines), **values}]], "relations_uuid_mapping": {"pos.prep.line": links or {}}}

    def test_dishes_after_ready(self):
        self.ticket().set_state("ready")
        self.change(dishes=[(self.satay, 2, {})])
        # One more of a dish that was sent: the till makes a preparation line for the difference.
        self.change(lines=[[1, self.line.id, {"qty": 4}]], prep_order_ids=[[0, 0, {"uuid": "more", "prep_line_ids": [
            [0, 0, {"uuid": "more-line", "product_id": self.laksa.id, "quantity": 1, "cancelled": 0, "pos_order_line_id": self.line.id}],
        ]}]])
        self.assertEqual(self.board(), [
            ("Table 1", "ready", [("Laksa", 3, "done"), ("Satay", 6, "done")]), ("Table 1", "prepare", [("Satay", 2)]), ("Table 1", "prepare", [("Laksa", 1)]),
        ])

    def test_lower_quantity(self):
        self.change(lines=[[1, self.line.id, {"qty": 1}]], **self.prep_change([1, self.prep.id, {"cancelled": 2}]))
        self.assertEqual(self.board(), [("Table 1", "prepare", [("Laksa", 1), ("Satay", 6)])])

    def test_removed_dish(self):
        self.change(lines=[[2, self.line.id]], **self.prep_change([1, self.prep.id, {"cancelled": 3}]))
        self.assertEqual(self.board(), [("Table 1", "prepare", [("Laksa", 3, "cancelled"), ("Satay", 6)])])
        self.assertEqual(self.Ticket.get_board()["tickets"][0]["dishes"][0]["notes"], ["Less spicy"])
        self.ticket().set_dish(self.dish_of(self.prep).id, True)  # a screen that still shows it
        self.assertEqual(self.board(), [("Table 1", "prepare", [("Laksa", 3, "cancelled"), ("Satay", 6)])])
        self.ticket().set_dish(self.dish_of(self.other_prep).id, True)  # the last dish that is left
        self.assertEqual(self.board(), [("Table 1", "ready", [("Laksa", 3, "cancelled"), ("Satay", 6, "done")])])

    def test_the_dish_that_is_left_was_done(self):
        self.ticket().set_dish(self.dish_of(self.other_prep).id, True)
        self.change(lines=[[2, self.line.id]], **self.prep_change([1, self.prep.id, {"cancelled": 3}]))
        self.assertEqual(self.board(), [("Table 1", "ready", [("Laksa", 3, "cancelled"), ("Satay", 6, "done")])])

    def test_cancelled_order(self):
        cancelled = [("Laksa", 3, "cancelled"), ("Satay", 6, "cancelled")]
        self.order.cancel_order_from_pos()
        self.assertEqual(self.board(), [("Table 1", "prepare", cancelled)])
        self.ticket().set_state("ready")
        self.assertEqual(self.board(), [])
        self.assertTrue(self.ticket())  # the record stays, for the list of tickets

    def test_order_cancelled_at_the_pass(self):
        self.ticket().set_state("ready")
        self.order.cancel_order_from_pos()
        self.assertEqual([(state, [dish[2:] for dish in dishes]) for _name, state, dishes in self.board()], [("ready", [("done", "cancelled")] * 2)])
        self.ticket().set_state("served")
        self.assertEqual(self.board(), [])

    def test_changed_note_of_a_dish(self):
        def dish():
            return next((dish["notes"], dish["changed"]) for dish in self.Ticket.get_board()["tickets"][0]["dishes"] if dish["name"] == "Laksa")

        self.assertEqual(dish(), (["Less spicy"], False))
        self.change(lines=[[1, self.line.id, {"note": "No peanuts"}]])
        self.assertEqual(dish(), (["No peanuts"], True))
        self.ticket().set_dish(self.dish_of(self.other_prep).id, True)  # a tap on the other dish
        self.assertEqual(dish(), (["No peanuts"], True))
        self.ticket().set_dish(self.dish_of(self.prep).id, True)
        self.assertEqual(dish(), (["No peanuts"], False))
        self.change(lines=[[1, self.line.id, {"note": ""}]])  # a note that goes is a change too, also on a ticket that is Ready
        self.assertEqual(dish(), ([], True))
        self.ticket().set_state("prepare")
        self.ticket().set_state("ready")
        self.assertEqual(dish(), ([], False))

    def test_changed_note_of_an_order(self):
        def ticket():
            ticket = self.Ticket.get_board()["tickets"][0]
            return ticket["notes"], ticket["changed"]

        self.assertEqual(ticket(), ([], False))
        self.change(internal_note="Birthday")
        self.assertEqual(ticket(), (["Birthday"], True))
        self.ticket().set_dish(self.dish_of(self.prep).id, True)
        self.assertEqual(ticket(), (["Birthday"], False))

    def test_another_table(self):
        table = self.table.copy({"table_number": 77})
        self.change(table_id=table.id)
        self.assertEqual(self.board(), [("Table 77", "prepare", [("Laksa", 3), ("Satay", 6)])])

    def test_merged_orders(self):
        table = self.table.copy({"table_number": 77})
        other = self.sync(self.payload([(self.laksa, 1, {})], key="other", table_id=table.id))
        self.ticket().set_dish(self.dish_of(self.prep).id, True)
        self.ticket(other).set_state("ready")
        # The till moves the press to the other order, its lines to new lines there, and then it cancels the empty order.
        self.change(other, lines=[[0, 0, {"uuid": f"moved-{line.id}", "product_id": line.product_id.id, "qty": line.qty, "price_unit": 7.31, "price_subtotal": 7.31, "price_subtotal_incl": 7.31, "note": line.note, "tax_ids": [[6, False, []]]}] for line in self.order.lines],
                    **self.prep_change([1, self.prep.id, {}], [1, self.other_prep.id, {}], pos_order_id=other.id, links={
                        self.prep.uuid: {"pos_order_line_id": f"moved-{self.line.id}"}, self.other_prep.uuid: {"pos_order_line_id": f"moved-{self.other_line.id}"}}))
        self.order.cancel_order_from_pos()
        self.assertEqual(self.board(), [("Table 77", "prepare", [("Laksa", 3, "done"), ("Satay", 6)]), ("Table 77", "ready", [("Laksa", 1, "done")])])

    def test_merged_orders_with_two_presses(self):
        # As the till's sync of tours/kitchen_tour.js, tecbase_kitchen_merge_order: the links hold the first press only; the commands of the order lines name the second.
        self.change(dishes=[(self.teh, 2, {})])
        second = self.order.prep_order_ids - self.press
        teh_prep = second.prep_line_ids
        self.ticket().filtered(lambda ticket: ticket.station_name == "Bar").set_state("ready")
        foreign = self.sync(self.payload([(self.laksa, 1, {})], key="foreign", floating_order_name="Siti")).prep_order_ids.prep_line_ids
        foreign_line = foreign.pos_order_line_id
        roti = self.dish("Roti", self.food)
        for name, product in (("other dishes", roti), ("the same dish", self.teh)):
            with self.subTest(name), self.env.cr.savepoint() as savepoint:
                table = self.table.copy({"table_number": 77})
                other = self.sync(self.payload([(product, 1, {})], key="other", table_id=table.id))
                there = other.lines

                def moved(line, *preps):
                    return [0, 0, {"uuid": f"moved-{line.id}", "product_id": line.product_id.id, "qty": line.qty, "price_unit": 7.31, "price_subtotal": 7.31 * line.qty,
                                   "price_subtotal_incl": 7.31 * line.qty, "note": line.note, "tax_ids": [[6, False, []]], "prep_line_ids": [[1, prep.id, {}] for prep in preps]}]
                teh = teh_prep.pos_order_line_id
                teh_command = [1, there.id, {"qty": 3, "prep_line_ids": [[1, teh_prep.id, {"pos_order_line_id": there.id}]]}] if product == self.teh else moved(teh, teh_prep, foreign)
                self.change(other, lines=[moved(self.line), moved(self.other_line), teh_command],
                            prep_order_ids=[[1, press.id, {"pos_order_id": other.id, "prep_line_ids": [[1, prep.id, {}] for prep in press.prep_line_ids]}] for press in (self.press, second)],
                            relations_uuid_mapping={"pos.prep.line": {prep.uuid: {"pos_order_line_id": f"moved-{prep.pos_order_line_id.id}"} for prep in self.press.prep_line_ids}})
                self.order.cancel_order_from_pos()
                merged = [("Siti", "prepare", [("Laksa", 1)]), ("Table 77", "prepare", [("Laksa", 3), ("Satay", 6)]), ("Table 77", "ready", [("Teh Tarik", 2, "done")]), ("Table 77", "prepare", [(product.name, 1)])]
                self.assertCountEqual(self.board(), merged)
                self.assertEqual(foreign.pos_order_line_id, foreign_line)
                self.assertEqual(teh_prep.pos_order_line_id.order_id, other)
                self.change(other, dishes=[(self.satay, 1, {})], key="later")
                merged.append(("Table 77", "prepare", [("Satay", 1)]))
                self.assertCountEqual(self.board(), merged)
                total = 7.31 * sum(other.lines.mapped("qty"))
                self.change(other, state="paid", amount_total=total, amount_paid=total, payment_ids=[[0, 0, {
                    "uuid": "merged-payment", "name": fields.Datetime.to_string(fields.Datetime.now()), "amount": total, "payment_method_id": self.cash_payment_method.id}]])
                self.assertEqual(other.state, "paid")
                self.assertCountEqual(self.board(), merged)
                savepoint.rollback()
                self.env.invalidate_all()

    def test_merge_on_a_table_that_another_till_opened(self):
        # This till does not know the open order of the table, so its press names no order; Odoo puts its dishes into that open order.
        table = self.table.copy({"table_number": 77})
        self.sync(self.payload([(self.laksa, 1, {})], key="other", table_id=table.id))
        payload = self.payload([], key="mine", table_id=table.id, lines=[[0, 0, {"uuid": "moved", "product_id": self.satay.id, "qty": 6, "price_unit": 7.31, "price_subtotal": 7.31, "price_subtotal_incl": 7.31, "tax_ids": [[6, False, []]]}]])
        self.sync({**payload, **self.prep_change([1, self.prep.id, {"cancelled": 3}], [1, self.other_prep.id, {}], links={self.other_prep.uuid: {"pos_order_line_id": "moved"}})})
        self.order.cancel_order_from_pos()
        self.assertCountEqual(self.board(), [("Table 77", "prepare", [("Laksa", 1)]), ("Table 77", "prepare", [("Laksa", 3, "cancelled"), ("Satay", 6)])])

    def split(self, taken, order_first=True):
        """The till's two syncs of a split bill: one with less of each dish, one with a new order that has the rest. taken: {preparation line: quantity}."""
        lines, prep_lines = [], []
        for prep, quantity in taken.items():
            line = prep.pos_order_line_id
            lines.append([2, line.id] if quantity == line.qty else [1, line.id, {"qty": line.qty - quantity}])
            prep_lines.append([1, prep.id, {"quantity": prep.quantity - quantity}])
        first = {**self.payload([], uuid=self.order.uuid, lines=lines), **self.prep_change(*prep_lines)}
        second = self.payload([(prep.product_id, quantity, {"note": prep.pos_order_line_id.note}) for prep, quantity in taken.items()], key="split", floating_order_name="Table 1 B")
        for command, prep in zip(second["prep_order_ids"][0][2]["prep_line_ids"], taken):
            command[2]["tecbase_split_from"] = prep.uuid
        for payload in (first, second) if order_first else (second, first):
            self.sync(payload)

    def test_split_bill(self):
        # The till syncs the two orders one after the other, in either order after a lost connection.
        for order_first in (True, False):
            with self.subTest(order_first=order_first), self.env.cr.savepoint() as savepoint:
                sent_at = fields.Datetime.subtract(fields.Datetime.now(), hours=1)
                self.ticket().sudo().sent_at = sent_at
                self.ticket().set_dish(self.dish_of(self.prep).id, True)
                self.split({self.prep: 1, self.other_prep: 6}, order_first)
                # What is left on the first ticket is done, so it is Ready.
                self.assertCountEqual(self.board(), [("Table 1", "ready", [("Laksa", 2, "done")]), ("Table 1 B", "prepare", [("Laksa", 1, "done"), ("Satay", 6)])])
                self.assertEqual(self.Ticket.search([]).mapped("sent_at"), [sent_at] * 2)
                savepoint.rollback()
                self.env.invalidate_all()

    def test_minutes_to_ready_of_a_split_part(self):
        self.ticket().sudo().sent_at = fields.Datetime.subtract(fields.Datetime.now(), minutes=30)
        self.ticket().set_dish(self.dish_of(self.prep).id, True)
        self.split({self.other_prep: 6})  # what is left is Ready; the part is not
        self.assertEqual([(ticket.state, bool(ticket.ready_at), ticket.minutes_to_ready) for ticket in self.Ticket.search([])], [("ready", True, 30), ("prepare", False, 0)])

    def test_split_of_a_served_ticket(self):
        self.ticket().set_state("ready")
        self.ticket().set_state("served")
        self.split({self.prep: 3, self.other_prep: 6})
        self.assertEqual(self.board(), [("Table 1 B", "served", [("Laksa", 3, "done"), ("Satay", 6, "done")])])
        self.assertEqual(len(set(self.Ticket.search([]).mapped("ready_at"))), 1)
        self.assertTrue(self.Ticket.search([])[1].ready_at)

    def test_dishes_become_a_combo(self):
        # Odoo moves the quantity to new lines of the same press, and does not say from which.
        self.ticket().set_dish(self.dish_of(self.prep).id, True)
        self.change(lines=[[1, self.line.id, {"qty": 2}], [0, 0, {"uuid": "in-combo", "product_id": self.laksa.id, "qty": 1, "price_unit": 7.31, "price_subtotal": 7.31, "price_subtotal_incl": 7.31, "note": "Less spicy", "tax_ids": [[6, False, []]]}]],
                    **self.prep_change([1, self.prep.id, {"quantity": 2}], [0, 0, {"uuid": "in-combo-prep", "product_id": self.laksa.id, "quantity": 1, "cancelled": 0}], links={"in-combo-prep": {"pos_order_line_id": "in-combo"}}))
        self.assertCountEqual(self.board(), [("Table 1", "prepare", [("Laksa", 2, "done"), ("Satay", 6)]), ("Table 1", "ready", [("Laksa", 1, "done")])])

    def paid(self, key, amount, **values):
        return self.payload([(self.laksa, 1, {}), (self.teh, 1, {})], key=key, prep_order_ids=[], relations_uuid_mapping={}, state="paid", amount_total=amount, amount_paid=amount, payment_ids=[[0, 0, {
            "uuid": f"{key}-payment", "name": fields.Datetime.to_string(fields.Datetime.now()), "amount": amount, "payment_method_id": self.cash_payment_method.id,
        }]], **values)

    def test_payment_with_no_order(self):
        payload = self.paid("direct", 14.62, floating_order_name="Siti")
        answer = self.env["pos.order"].sync_from_ui([json.loads(json.dumps(payload))])
        self.assertEqual(answer["pos.prep.line"], [])  # the till does not know that they are sent, so its printer prints them, as today
        self.sync(payload)
        self.assertEqual(self.board()[1:], [("Siti", "prepare", [("Laksa", 1)]), ("Siti", "prepare", [("Teh Tarik", 1)])])
        self.assertEqual(self.env["pos.order"].search([("uuid", "=", "direct-order")]).state, "paid")

    def test_payment_that_the_server_closed(self):
        # An online payment: the server closes the draft order, and the till's sync after it finds a paid order.
        payload = self.paid("online", 14.62, floating_order_name="Siti")
        order = self.sync({**payload, "state": "draft", "payment_ids": []})
        order.add_payment({"amount": 14.62, "payment_method_id": self.cash_payment_method.id, "pos_order_id": order.id})
        order._process_saved_order(False)
        self.assertEqual((order.state, len(self.board())), ("paid", 1))
        self.sync({**payload, "payment_ids": []})
        self.assertEqual(self.board()[1:], [("Siti", "prepare", [("Laksa", 1)]), ("Siti", "prepare", [("Teh Tarik", 1)])])

    def test_payment_at_a_shop(self):
        shop = self.pos_config_eur
        shop.open_ui()
        payload = self.paid("shop", 14.62)
        payload["payment_ids"][0][2]["payment_method_id"] = shop.payment_method_ids[0].id
        order = self.sync({**payload, "session_id": shop.current_session_id.id})
        self.assertEqual((order.state, len(order.prep_order_ids), len(self.board())), ("paid", 0, 1))


@tagged("post_install", "-at_install")
class TestKitchenCourses(KitchenCommon):
    """Laksa and Teh Tarik in course 1, which starts at Order; Satay in course 2, which waits."""

    def order_with_courses(self, dishes, courses, key="one", table=None):
        """An order with the course number of each dish; the till fires course 1 at Order."""
        payload = self.payload([(product, quantity, {}) for product, quantity in dishes], key=key, table_id=(table or self.table).id,
                               course_ids=[[0, 0, {"uuid": f"{key}-course-{number}", "name": f"Course {number}", "index": number, "fired": number == 1}] for number in (1, 2)])
        payload["relations_uuid_mapping"]["pos.order.line"] = {f"{key}-line-{number}": {"course_id": f"{key}-course-{course}"} for number, course in enumerate(courses)}
        return self.sync(payload)

    def setUp(self):
        super().setUp()
        self.order = self.order_with_courses([(self.laksa, 1), (self.teh, 1), (self.satay, 6)], (1, 1, 2))
        self.first, self.second = self.order.course_ids.sorted("index")
        self.Ticket = self.env["tecbase.kitchen.ticket"].with_user(self.chef)
        self.waiting = self.Ticket.search([("waits", "=", True)])
        self.Ticket.search([]).sudo().sent_at = fields.Datetime.subtract(fields.Datetime.now(), minutes=20)

    def change(self, **values):
        return self.sync({**self.payload([], uuid=self.order.uuid), "prep_order_ids": [], **values})

    def board(self):
        """(course, waits, state, minutes, [dishes]) of each ticket."""
        return [(ticket["course"], ticket["waits"], ticket["state"], ticket["age"] // 60, [dish["name"] for dish in ticket["dishes"]]) for ticket in self.Ticket.get_board()["tickets"]]

    def test_fire(self):
        started = [("Course 1", False, "prepare", 20, ["Laksa"]), ("Course 1", False, "prepare", 20, ["Teh Tarik"])]
        self.assertEqual(self.board(), [*started, ("Course 2", True, "prepare", 20, ["Satay"])])
        self.change(course_ids=[[1, self.second.id, {"fired": True}]])
        self.assertEqual(self.board(), [*started, ("Course 2", False, "prepare", 0, ["Satay"])])
        self.change(course_ids=[[1, self.second.id, {"fired": True}]])  # a later sync does not start it again
        self.assertEqual(len(self.board()), 3)

    def test_an_action_on_a_course_that_waits(self):
        before = self.board()
        for action, *args in (("set_state", "ready"), ("set_state", "served"), ("set_state", "prepare"), ("set_dish", self.waiting.sudo().dish_ids.id, True)):
            with self.subTest(action, args=args):
                getattr(self.waiting, action)(*args)
                self.assertEqual(self.board(), before)
                self.assertFalse(self.waiting.sudo().dish_ids.done)

    def test_a_table_with_only_a_course_that_waits(self):
        self.assertEqual(self.Ticket.get_tables(), {self.table.id: {"state": "late", "minutes": 20}})
        self.Ticket.search([("waits", "=", False)]).set_state("ready")
        self.assertEqual(self.Ticket.get_tables(), {self.table.id: {"state": "ready"}})
        self.Ticket.search([("waits", "=", False)]).set_state("served")
        self.assertEqual(self.Ticket.get_tables(), {})
        self.change(course_ids=[[1, self.second.id, {"fired": True}]])
        self.assertEqual(self.Ticket.get_tables(), {self.table.id: {"state": "cooking"}})

    def test_payment_before_the_course(self):
        self.change(state="paid", amount_total=58.48, amount_paid=58.48, payment_ids=[[0, 0, {
            "uuid": "course-payment", "name": fields.Datetime.to_string(fields.Datetime.now()), "amount": 58.48, "payment_method_id": self.cash_payment_method.id}]])
        self.assertEqual(self.order.state, "paid")
        self.assertEqual(self.board()[-1], ("Course 2", False, "prepare", 0, ["Satay"]))

    def test_a_dish_moves_to_the_course_that_started(self):
        self.order = self.order_with_courses([(self.laksa, 1), (self.satay, 6)], (2, 2), key="two", table=self.table.copy({"table_number": 77}))
        self.assertEqual(self.board()[-1], ("Course 2", True, "prepare", 0, ["Laksa", "Satay"]))
        self.change(lines=[[1, self.order.lines[0].id, {"course_id": self.order.course_ids.sorted("index")[0].id}]])
        self.assertCountEqual(self.board()[-2:], [("Course 2", True, "prepare", 0, ["Satay"]), ("Course 1", False, "prepare", 0, ["Laksa"])])

    def test_a_cancelled_course_does_not_wait(self):
        self.order.cancel_order_from_pos()
        self.waiting.set_state("ready")
        self.assertEqual([(course, waits) for course, waits, *_rest in self.board()], [("Course 1", False)] * 2)

    def test_split_of_a_course_that_started(self):
        # The till fires no course of the new order.
        second = self.payload([(self.laksa, 1, {})], key="split", course_ids=[[0, 0, {"uuid": "split-course", "name": "Course 1", "index": 1, "fired": False}]])
        second["prep_order_ids"][0][2]["prep_line_ids"][0][2]["tecbase_split_from"] = "one-prep-0"
        second["relations_uuid_mapping"]["pos.order.line"] = {"split-line-0": {"course_id": "split-course"}}
        self.sync(second)
        self.assertIn(("Course 1", False, "prepare", 20, ["Laksa"]), [row for row in self.board() if row[4] == ["Laksa"]][1:])


@tagged("post_install", "-at_install")
class TestKitchenTables(KitchenCommon):
    """The kitchen state of a table, for the floor plan of the till: Laksa at the Kitchen, Teh Tarik at the Bar."""

    def setUp(self):
        super().setUp()
        self.order = self.sync(self.payload([(self.laksa, 1, {}), (self.teh, 1, {})], table_id=self.table.id))
        self.Ticket = self.env["tecbase.kitchen.ticket"].with_user(self.chef)
        self.food, self.drink = self.Ticket.search([("order_id", "=", self.order.id)])

    def state(self):
        """The state of the table; no other table has one."""
        tables = self.Ticket.get_tables()
        self.assertLessEqual(set(tables), {self.table.id})
        return tables.get(self.table.id)

    def wait(self, ticket, minutes):
        ticket.sudo().sent_at = fields.Datetime.subtract(fields.Datetime.now(), minutes=minutes)

    def test_ready_then_what_is_left(self):
        self.assertEqual(self.state(), {"state": "cooking"})
        self.drink.set_state("ready")
        self.assertEqual(self.state(), {"state": "ready"})
        self.drink.set_state("served")
        self.assertEqual(self.state(), {"state": "cooking"})
        self.food.set_state("ready")
        self.assertEqual(self.state(), {"state": "ready"})
        self.food.set_state("served")
        self.assertIsNone(self.state())

    def test_late(self):
        self.bar.late_minutes = 5
        self.wait(self.food, 14)
        self.wait(self.drink, 4)
        self.assertEqual(self.state(), {"state": "cooking"})
        self.wait(self.drink, 5)
        self.assertEqual(self.state(), {"state": "late", "minutes": 5})  # the food waits longer, and it is not late
        self.wait(self.food, 16)
        self.assertEqual(self.state(), {"state": "late", "minutes": 16})
        self.drink.set_state("ready")
        self.assertEqual(self.state(), {"state": "ready"})
        self.drink.set_state("prepare")
        self.food.set_state("ready")  # the older one is ready, the other one is late
        self.assertEqual(self.state(), {"state": "ready"})

    def test_no_state(self):
        with self.subTest("cancelled dishes"), self.env.cr.savepoint() as savepoint:
            self.order.prep_order_ids.prep_line_ids.sudo().cancelled = 1
            self.assertIsNone(self.state())
            savepoint.rollback()
        self.env.invalidate_all()
        with self.subTest("a paid order"):
            self.assertEqual(self.state(), {"state": "cooking"})
            self.sync({**self.payload([], uuid=self.order.uuid), "prep_order_ids": [], "state": "paid", "amount_total": 14.62, "amount_paid": 14.62, "payment_ids": [[0, 0, {
                "uuid": "table-payment", "name": fields.Datetime.to_string(fields.Datetime.now()), "amount": 14.62, "payment_method_id": self.cash_payment_method.id}]]})
            self.assertEqual(self.order.state, "paid")
            self.assertIsNone(self.state())
        with self.subTest("an order with no table"):
            self.sync(self.payload([(self.laksa, 1, {})], key="takeaway", floating_order_name="Siti"))
            self.assertIsNone(self.state())
        with self.subTest("a ticket of 12 hours is on no board"):
            self.sync(self.payload([(self.laksa, 1, {})], key="old", table_id=self.table.id))
            self.assertEqual(self.state(), {"state": "cooking"})
            self.wait(self.Ticket.search([]), 12 * 60 + 1)
            self.assertIsNone(self.state())


@tagged("post_install", "-at_install")
class TestKitchenBoardTime(KitchenCommon):
    """What leaves the board with time and with the register, and the live message."""

    def setUp(self):
        super().setUp()
        self.Ticket = self.env["tecbase.kitchen.ticket"].with_user(self.chef)

    def shown(self):
        return {(ticket["name"], ticket["state"]) for ticket in self.Ticket.get_board()["tickets"]}

    def ticket(self, state):
        self.sync(self.payload([(self.laksa, 1, {})], key=state, floating_order_name=state))
        ticket = self.Ticket.search([], order="id desc", limit=1)
        for step in ("ready", "served")[:("prepare", "ready", "served").index(state)]:
            ticket.set_state(step)
        return ticket

    def test_twelve_hours(self):
        tickets = self.Ticket.union(*[self.ticket(state) for state in ("prepare", "ready", "served")])
        everything = {(state, state) for state in ("prepare", "ready", "served")}
        for minutes, expected in ((-1, everything), (1, set())):
            tickets.sudo().sent_at = fields.Datetime.subtract(fields.Datetime.now(), hours=12, minutes=minutes)
            self.assertEqual(self.shown(), expected)
        self.assertEqual(len(tickets.exists()), 3)

    def test_the_register_closes(self):
        tickets = self.Ticket.union(*[self.ticket(state) for state in ("prepare", "ready", "served")])
        self.assertEqual(len(self.shown()), 3)
        self.till.current_session_id.sudo().write({"state": "closed"})
        self.assertEqual(self.shown(), {("prepare", "prepare")})
        self.assertEqual(sorted(tickets.exists().mapped("state")), ["prepare", "ready", "served"])

    def messages(self, action):
        """The live messages of the kitchen that an action sends."""
        self.env.cr.precommit.run()
        Bus = self.env["bus.bus"].sudo()
        before = Bus.search([])
        action()
        self.env.cr.precommit.run()
        sent = [(json.loads(record.channel), json.loads(record.message)) for record in Bus.search([]) - before]
        return [(channel[1:], message) for channel, message in sent if message["type"].startswith("tecbase_kitchen")]

    def test_the_live_message(self):
        expected = [["res.groups", self.env.ref("tecbase_kitchen.group_kitchen").id], {"type": "tecbase_kitchen/changed", "payload": {}}]
        order = self.env["pos.order"].browse()

        def send():
            nonlocal order
            order = self.sync(self.payload([(self.laksa, 1, {}), (self.satay, 1, {})], floating_order_name="Secret Guest"))

        ticket = lambda: self.Ticket.search([("order_id", "=", order.id)])
        for name, action in {
            "Order": send,
            "a changed note": lambda: self.sync({**self.payload([], uuid=order.uuid), "prep_order_ids": [], "internal_note": "No nuts"}),
            "a dish": lambda: ticket().set_dish(ticket().sudo().dish_ids[0].id, True),
            "All done": lambda: ticket().set_state("ready"),
            "cancelled": lambda: order.cancel_order_from_pos(),
        }.items():
            with self.subTest(name):
                sent = self.messages(action)
                self.assertTrue(sent)
                for message in sent:
                    self.assertEqual(list(message), expected)

        shop = self.pos_config_eur
        self.assertFalse(shop.module_pos_restaurant)
        shop.open_ui()
        self.assertEqual(self.messages(lambda: self.sync(self.payload([(self.laksa, 1, {})], key="shop", till=shop))), [])


@tagged("post_install", "-at_install")
class TestKitchenSelfOrder(SelfOrderCommonTest):
    def test_kiosk(self):
        self.pos_config.self_ordering_mode = "kiosk"
        self.pos_config.with_user(self.pos_user).open_ui()
        data = self._create_order_data([{"product": self.cola, "qty": 2}])
        result = self.make_request_to_controller("/pos-self-order/process-order/kiosk", data)
        ticket = self.env["tecbase.kitchen.ticket"].search([("order_id", "=", result["pos.order"][0]["id"])])
        self.assertEqual((ticket.station_id, ticket.dish_ids.prep_line_id.product_id, ticket.dish_ids.prep_line_id.mapped("quantity")), (self.env.ref("tecbase_kitchen.station_kitchen"), self.cola, [2]))
