import psycopg2

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import new_test_user, tagged
from odoo.tools import mute_logger

from .common import KitchenCommon


@tagged("post_install", "-at_install")
class TestKitchenStations(KitchenCommon):
    """The stations as the manager changes them, and the list of all tickets."""

    def setUp(self):
        super().setUp()
        self.manager = new_test_user(self.env, login="kitchen_manager", groups="point_of_sale.group_pos_manager", company_id=self.till.company_id.id, company_ids=[(6, 0, self.till.company_id.ids)])
        self.stations = (self.kitchen + self.bar).with_user(self.manager)
        self.Ticket = self.env["tecbase.kitchen.ticket"].with_user(self.chef)

    def send(self, key="one", dishes=None, **values):
        """One press of Order at the till; its new tickets."""
        order = self.sync(self.payload(dishes or [(self.laksa, 1, {}), (self.teh, 2, {})], key=key, **values))
        return self.Ticket.search([("order_id", "=", order.id)])

    def test_a_change_counts_for_the_next_order(self):
        kitchen, bar = self.stations
        first = self.send("first")
        self.assertEqual(first.station_id.mapped("name"), ["Kitchen", "Bar"])
        for name, station, values, expected in (
            ("a category", bar, {"category_ids": [(4, self.noodles.id)]}, ["Bar"]),
            ("a till", bar, {"config_ids": [(6, 0, self.till.copy({"name": "Terrace"}).ids)]}, ["Kitchen"]),
            ("the name", kitchen, {"name": "Wok"}, ["Wok"]),
        ):
            with self.subTest(name):
                station.write(values)
                self.assertEqual(self.send(name).station_id.mapped("name"), expected)
        self.assertEqual(first.station_id, (kitchen + bar).with_user(self.chef))
        kitchen.late_minutes = 40
        self.assertEqual({ticket["station"]["late_minutes"] for ticket in self.Ticket.get_board()["tickets"] if ticket["station"]["name"] == "Wok"}, {40})

    def test_a_till_that_is_open_during_the_change(self):
        def categories():
            return self.env["pos.config"]._load_pos_data_read(self.till, self.till)[0]["_tecbase_kitchen_categories"]

        kitchen, bar = self.stations
        kitchen.takes_other = False  # the till sends only drinks to a station
        self.assertFalse({self.noodles.id, self.food.id} & set(categories()))
        before = self.payload([(self.laksa, 1, {}), (self.teh, 2, {})])  # on the till since before the change
        grill = self.env["tecbase.kitchen.station"].with_user(self.manager).create({"name": "Grill", "category_ids": [(6, 0, self.food.ids)]})
        self.sync(before)
        self.assertEqual(self.Ticket.search([]).station_id.mapped("name"), ["Bar", "Grill"] if bar.sequence < grill.sequence else ["Grill", "Bar"])
        self.assertLessEqual({self.noodles.id, self.food.id, self.drinks.id}, set(categories()))  # the till's reload

    def test_delete_and_archive(self):
        bar = self.stations[1]
        ticket = self.send()[1]
        with self.assertRaisesRegex(UserError, "Archive"):
            bar.unlink()
        bar.active = False
        self.assertEqual(self.tickets(), [("Kitchen", ["Laksa"]), ("Bar", ["Teh Tarik"])])  # All stations
        self.assertNotIn("Bar", [station["name"] for station in self.Ticket.get_board()["stations"]])
        self.assertEqual(self.send("two").station_id.mapped("name"), ["Kitchen"])
        ticket.set_state("ready")
        self.assertEqual(ticket.state, "ready")
        self.env["tecbase.kitchen.station"].with_user(self.manager).create({"name": "No Tickets"}).unlink()

    def test_late_time(self):
        for minutes in (0, -5):
            with self.subTest(minutes=minutes), self.assertRaises(psycopg2.errors.CheckViolation), mute_logger("odoo.sql_db"), self.env.cr.savepoint():
                self.stations[0].late_minutes = minutes
                self.env.flush_all()

    def test_minutes_to_ready(self):
        ticket = self.send()[0]

        def ago(minutes):
            return fields.Datetime.subtract(fields.Datetime.now(), minutes=minutes)

        def is_ready():
            return bool(ticket.ready_at), ticket.minutes_to_ready

        ticket.sudo().sent_at = ago(12)
        self.assertEqual(is_ready(), (False, 0))
        ticket.set_state("ready")
        self.assertEqual(is_ready(), (True, 12))
        ticket.set_state("served")
        self.assertEqual(is_ready(), (True, 12))
        ticket.set_state("prepare")
        self.assertEqual(is_ready(), (False, 0))
        ticket.sudo().sent_at = ago(20)
        ticket.set_dish(ticket.sudo().dish_ids.id, True)  # the last dish
        self.assertEqual(is_ready(), (True, 20))

    def test_minutes_to_ready_of_a_cancelled_order(self):
        ticket = self.send()[0]
        ticket.sudo().order_id.cancel_order_from_pos()
        ticket.set_state("ready")
        self.assertEqual((ticket.state, ticket.ready_at), ("served", False))

    def test_the_list_of_tickets(self):
        food, drinks = self.send(table_id=self.table.id)
        order = food.sudo().order_id
        columns = ["order_name", "table_name", "station_name", "dish_count", "minutes_to_ready"]
        for user in (self.chef, self.manager):
            self.env.invalidate_all()
            self.assertEqual((food + drinks).with_user(user).read(columns, load=None), [
                {"id": ticket.id, "order_name": order.pos_reference, "table_name": self.table.display_name, "station_name": station, "dish_count": count, "minutes_to_ready": 0} for ticket, station, count in ((food, "Kitchen", 1), (drinks, "Bar", 2))])
            self.assertEqual(self.Ticket.with_user(user).search([("station_name", "ilike", "bar")]), drinks)
            self.assertEqual([group["station_id"][1] for group in self.Ticket.with_user(user).formatted_read_group([], ["station_id"], ["__count"])], ["Kitchen", "Bar"])
        order.prep_order_ids.prep_line_ids[1].sudo().cancelled = 1
        self.assertEqual(drinks.dish_count, 1)
        self.assertEqual(self.Ticket.search([("order_name", "ilike", order.pos_reference)]), food + drinks)
        self.assertFalse(self.send("takeaway")[0].table_name)

    def test_the_fields_to_group_by(self):
        # The menu Custom Group shows each of these by its label.
        fields_of = self.Ticket.fields_get(attributes=["string", "groupable"])
        labels = [field["string"] for field in fields_of.values() if field["groupable"]]
        self.assertCountEqual(labels, set(labels))
        self.assertLessEqual({"Order", "Station"}, set(labels))

    def test_the_rights(self):
        def menus(user):
            shown = self.env["ir.ui.menu"].with_user(user).load_menus(False)
            return {menu["xmlid"].partition(".")[2] for menu in shown.values() if (menu.get("xmlid") or "").startswith("tecbase_kitchen.")}

        self.assertEqual(menus(self.chef), {"menu_root", "menu_tickets"})
        self.assertEqual(menus(self.manager), {"menu_root", "menu_tickets", "menu_configuration", "menu_stations"})
        with self.assertRaises(AccessError):
            self.kitchen.with_user(self.chef).name = "Mine"
        with self.assertRaises(AccessError):
            self.send()[0].sudo().order_id.with_user(self.chef).read(["amount_total"])
