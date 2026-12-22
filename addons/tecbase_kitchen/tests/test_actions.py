import json
from contextlib import contextmanager

import psycopg2.errors

from odoo import SUPERUSER_ID, api, fields
from odoo.exceptions import AccessError, UserError
from odoo.modules.registry import Registry
from odoo.tests import BaseCase, get_db_name, new_test_user, tagged
from odoo.tools import mute_logger

from .common import KitchenCommon


@tagged("post_install", "-at_install")
class TestKitchenActions(KitchenCommon):
    def setUp(self):
        super().setUp()
        self.order = self.sync(self.payload([(self.laksa, 1, {}), (self.satay, 6, {}), (self.teh, 1, {})], table_id=self.table.id))
        self.Ticket = self.env["tecbase.kitchen.ticket"]
        self.food_ticket, self.bar_ticket = self.Ticket.search([("order_id", "=", self.order.id)]).with_user(self.chef)

    def shown(self, board=None):
        """The board as {station: (state, [done of each dish])}."""
        board = board or self.Ticket.with_user(self.chef).get_board()
        return {ticket["station"]["name"]: (ticket["state"], [dish["done"] for dish in ticket["dishes"]]) for ticket in board["tickets"]}

    def test_tap_the_dishes(self):
        laksa, satay = self.food_ticket.sudo().dish_ids.ids
        for dish, done, expected in (
            (laksa, True, ("prepare", [True, False])),
            (laksa, True, ("prepare", [True, False])),  # a second screen that taps the same dish
            (laksa, False, ("prepare", [False, False])),
            (satay, True, ("prepare", [False, True])),
            (laksa, True, ("ready", [True, True])),  # the last dish
            (laksa, False, ("ready", [True, True])),  # a screen that still shows it in To prepare
        ):
            board = self.food_ticket.set_dish(dish, done)
            self.assertEqual(self.shown(board), {"Kitchen": expected, "Bar": ("prepare", [False])})

    def test_a_dish_of_another_ticket(self):
        for dish in (self.bar_ticket.sudo().dish_ids.id, 0, False):
            self.food_ticket.set_dish(dish, True)
        self.assertEqual(self.shown(), {"Kitchen": ("prepare", [False, False]), "Bar": ("prepare", [False])})

    def test_the_buttons_of_a_ticket(self):
        new, done = ("prepare", [False, False]), [True, True]
        for state, expected in (
            ("served", new),  # not Ready: a screen that is behind
            ("prepare", new),
            ("ready", ("ready", done)),
            ("ready", ("ready", done)),
            ("prepare", new),
            ("ready", ("ready", done)),
            ("served", ("served", done)),
            ("ready", ("served", done)),
            ("prepare", new),
        ):
            board = self.food_ticket.set_state(state)
            self.assertEqual(self.shown(board), {"Kitchen": expected, "Bar": ("prepare", [False])})

    def test_the_bar_is_ready_first(self):
        self.bar_ticket.set_state("ready")
        self.assertEqual(self.shown(), {"Kitchen": ("prepare", [False, False]), "Bar": ("ready", [True])})

    def test_no_such_state(self):
        for state in ("done", "", False, None):
            with self.subTest(state), self.assertRaises(UserError):
                self.food_ticket.set_state(state)
        self.assertEqual(self.shown()["Kitchen"][0], "prepare")

    def test_a_ticket_that_is_gone(self):
        self.order.sudo().unlink()
        self.assertEqual(self.food_ticket.set_state("ready")["tickets"], [])
        self.assertEqual(self.food_ticket.set_dish(1, True)["tickets"], [])

    def test_the_last_six_served(self):
        start = fields.Datetime.to_datetime("2026-01-01 10:00:00")
        orders = [self.sync(self.payload([(self.laksa, 1, {})], key=f"served{n}", floating_order_name=f"Guest {n}")) for n in range(8)]
        for n, order in enumerate(orders):
            ticket = self.Ticket.search([("order_id", "=", order.id)])
            ticket.with_user(self.chef).set_state("ready")
            ticket.with_user(self.chef).set_state("served")
            ticket.sudo().served_at = fields.Datetime.add(start, minutes=-n)  # served in the opposite order of Order
        self.bar_ticket.set_state("ready")
        self.bar_ticket.set_state("served")  # one ticket of the other station: it takes no place of the Kitchen's six
        names = [ticket["name"] for ticket in self.Ticket.with_user(self.chef).get_board()["tickets"] if ticket["state"] == "served"]
        self.assertEqual(names, ["Table 1"] + [f"Guest {n}" for n in range(6)])

    def assertRefused(self, user, routes):
        for name, route in routes.items():
            with self.subTest(name), self.assertRaises(AccessError):
                route(self.env(user=user))
                self.env.flush_all()

    def test_a_chef_opens_nothing_more(self):
        order, till, ticket = self.order, self.till, self.food_ticket
        self.assertRefused(self.chef, {
            "reads an order": lambda env: order.with_env(env).read(["amount_total"]),
            "finds an order": lambda env: env["pos.order"].search([]),
            "writes an order": lambda env: order.with_env(env).write({"internal_note": "x"}),
            "syncs an order": lambda env: env["pos.order"].sync_from_ui([self.payload([(self.laksa, 1, {})], key="chef")]),
            "reads a payment": lambda env: env["pos.payment"].search_read([], ["amount"]),
            "opens a till": lambda env: self.pos_config_eur.with_env(env).open_ui(),
            "makes a till session": lambda env: env["pos.session"].create({"config_id": self.pos_config_eur.id}),
            "reads the till's data": lambda env: till.current_session_id.with_env(env).load_data({}),
            "reads a station": lambda env: self.kitchen.with_env(env).read(["name"]),
            "writes a station": lambda env: self.kitchen.with_env(env).write({"name": "x"}),
            "deletes a ticket": lambda env: ticket.with_env(env).unlink(),
            "writes a ticket": lambda env: ticket.with_env(env).write({"state": "ready"}),
            "makes a ticket": lambda env: env["tecbase.kitchen.ticket"].create({"order_id": order.id, "station_id": self.kitchen.id}),
            "writes a dish": lambda env: ticket.sudo().dish_ids.with_env(env).write({"done": True}),
        })
        self.assertEqual(self.shown(), {"Kitchen": ("prepare", [False, False]), "Bar": ("prepare", [False])})

    def refused_actions(self):
        ticket, dish = self.food_ticket, self.food_ticket.sudo().dish_ids[0]
        return {
            "sets a dish": lambda env: ticket.with_env(env).set_dish(dish.id, True),
            "sets a ticket": lambda env: ticket.with_env(env).set_state("ready"),
            "writes a ticket": lambda env: ticket.with_env(env).write({"state": "ready"}),
            "reads a ticket": lambda env: ticket.with_env(env).read(["state"]),
        }

    def test_a_user_with_no_kitchen_right(self):
        user = new_test_user(self.env, login="kitchen_no_right", groups="base.group_user", company_id=self.till.company_id.id, company_ids=[(6, 0, self.till.company_id.ids)])
        self.assertRefused(user, {
            "reads the board": lambda env: env["tecbase.kitchen.ticket"].get_board(),
            "reads the list": lambda env: env["tecbase.kitchen.ticket"].search_read([], ["state"]),
            "sets no ticket": lambda env: env["tecbase.kitchen.ticket"].set_state("ready"),
            **self.refused_actions(),
        })
        self.assertEqual(self.shown()["Kitchen"], ("prepare", [False, False]))

    def test_a_chef_of_another_company(self):
        other = self.env["res.company"].create({"name": "Other Kitchen Company"})
        self.assertRefused(new_test_user(self.env, login="kitchen_other", groups="tecbase_kitchen.group_kitchen", company_id=other.id, company_ids=[(6, 0, other.ids)]), self.refused_actions())
        self.assertEqual(self.shown()["Kitchen"], ("prepare", [False, False]))

    def test_the_board_holds_no_private_data(self):
        partner = self.env["res.partner"].create({"name": "Siti Guest", "phone": "+60 12-345 6789", "email": "siti@example.com", "street": "8 Jalan Mawar"})
        self.sync(self.payload([(self.laksa, 3, {})], key="private", partner_id=partner.id, amount_total=21.93, amount_paid=21.93, state="paid", payment_ids=[[0, 0, {
            "uuid": "private-payment", "name": fields.Datetime.to_string(fields.Datetime.now()), "amount": 21.93, "payment_method_id": self.cash_payment_method.id,
        }]]))
        board = self.Ticket.with_user(self.chef).get_board()
        self.assertEqual(len(board["tickets"]), 3)
        for ticket in board["tickets"]:
            self.assertEqual(set(ticket), {"id", "state", "station", "name", "floor", "guests", "age", "notes", "changed", "course", "waits", "dishes"})
            for dish in ticket["dishes"]:
                self.assertEqual(set(dish), {"id", "name", "combo", "quantity", "options", "notes", "changed", "done", "cancelled"})
        text = json.dumps(board)
        for private in ("7.31", "21.93", self.cash_payment_method.name, "345 6789", "siti@example.com", "Jalan Mawar"):
            self.assertNotIn(private, text)


@tagged("post_install", "-at_install")
class TestKitchenSameTime(BaseCase):
    """Two screens at the same time: two transactions on committed records, which the test deletes again. Odoo runs a call again when
    the database reports such a conflict; here the test does it."""

    @contextmanager
    def screen(self):
        with Registry(get_db_name()).cursor() as cr:
            yield api.Environment(cr, SUPERUSER_ID, {})["tecbase.kitchen.ticket"].browse(self.ticket_id)

    def setUp(self):
        super().setUp()
        with Registry(get_db_name()).cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            till = env["pos.config"].create({"name": "Same Time", "module_pos_restaurant": True, "payment_method_ids": []})
            session = env["pos.session"].create({"config_id": till.id})
            products = env["product.product"].create([{"name": "Same Time Rice"}, {"name": "Same Time Soup"}])
            station = env["tecbase.kitchen.station"].create({"name": "Same Time"})
            order = env["pos.order"].create({"session_id": session.id, "company_id": till.company_id.id, "amount_tax": 0, "amount_total": 0, "amount_paid": 0, "amount_return": 0})
            press = env["pos.prep.order"].create({"pos_order_id": order.id, "prep_line_ids": [(0, 0, {"product_id": product.id, "quantity": 1}) for product in products]})
            ticket = env["tecbase.kitchen.ticket"].create({"order_id": order.id, "station_id": station.id, "dish_ids": [(0, 0, {"prep_line_id": line.id}) for line in press.prep_line_ids]})
            self.ticket_id, self.dish_ids = ticket.id, ticket.dish_ids.ids
            records = [(record._name, record.ids) for record in (order, station, session, till, products)]
        self.addCleanup(self.delete, records)

    def delete(self, records):
        with Registry(get_db_name()).cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            for model, ids in records:
                env[model].browse(ids).unlink()

    def same_time(self, first, second):
        """Both screens see the ticket as it is now; first's action ends before second's starts. The state and the done dishes after both."""
        with self.screen() as behind:
            behind.read(["state"])
            with self.screen() as ticket:
                first(ticket)
            with mute_logger("odoo.sql_db"), self.assertRaises(psycopg2.errors.SerializationFailure):
                second(behind)
            behind.env.cr.rollback()
            behind.env.invalidate_all()
            second(behind)
        with self.screen() as ticket:
            return ticket.state, ticket.dish_ids.mapped("done")

    def test_all_done_two_times(self):
        self.assertEqual(self.same_time(lambda ticket: ticket.set_state("ready"), lambda ticket: ticket.set_state("ready")), ("ready", [True, True]))

    def test_all_done_and_recall(self):
        self.assertEqual(self.same_time(lambda ticket: ticket.set_state("ready"), lambda ticket: ticket.set_state("prepare")), ("prepare", [False, False]))
        self.assertEqual(self.same_time(lambda ticket: ticket.set_state("prepare"), lambda ticket: ticket.set_state("ready")), ("ready", [True, True]))

    def test_the_last_two_dishes(self):
        # Each screen taps one of the two dishes: with no conflict, each sees the other dish as not done, and the ticket stays in To prepare.
        rice, soup = self.dish_ids
        self.assertEqual(self.same_time(lambda ticket: ticket.set_dish(rice, True), lambda ticket: ticket.set_dish(soup, True)), ("ready", [True, True]))
