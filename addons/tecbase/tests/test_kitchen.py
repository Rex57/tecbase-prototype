import json
from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.tests import new_test_user, tagged

from odoo.addons.pos_restaurant.tests import test_frontend
from odoo.addons.tecbase_kitchen.tests.common import KitchenSync

from .test_screens import appearance, on_each_page

# As long as the longest values of the demo data: a dish, its options, a combo and the till's notes.
LONG_DISH = "Virtual Interior Design Black embroidered"
LONG_OPTIONS = ("Belgian fresh homemade fries", "Smashed sweet potatoes")

# The tours give the board its clock: run() of each 30-second read and of each 20-second limit, and a later time. The browser refuses
# each sound before a tap on the page, as a real one does and the test browser does not.
CLOCK = """
    window.kitchenReads = []; window.kitchenLimits = []; window.kitchenLater = 0; window.kitchenSounds = [];
    const { setInterval, setTimeout } = window, { now } = Date;
    window.setInterval = (run, delay, ...rest) => delay === 30000 ? window.kitchenReads.push(run) && 0 : setInterval(run, delay, ...rest);
    window.setTimeout = (run, delay, ...rest) => delay === 20000 ? window.kitchenLimits.push(run) && 0 : setTimeout(run, delay, ...rest);
    Date.now = () => now() + window.kitchenLater;
    let tapped = false;
    window.addEventListener("click", () => { tapped = true; }, true);
    HTMLMediaElement.prototype.play = async function () {
        if (!tapped) { throw new DOMException("no tap yet", "NotAllowedError"); }
        window.kitchenSounds.push(this.volume);
    };
"""


class KitchenTour(KitchenSync, test_frontend.TestFrontendCommon):
    """The board of a chef who has only the Kitchen right (tours/kitchen_tour.js)."""

    _test_user_groups = None  # as Odoo's till tests

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.till = cls.pos_config
        cls.printer = cls.till.preparation_printer_ids  # for the drinks only
        cls.till.preparation_printer_ids = False
        cls.env.ref("tecbase_kitchen.station_bar").category_ids = cls.coca_cola_test.pos_categ_ids
        new_test_user(cls.env, login="kitchen_chef", groups="tecbase_kitchen.group_kitchen")

    def board(self, tour, mode="light"):
        with appearance(mode):
            self.start_tour("/odoo/kitchen", tour, login="kitchen_chef")

    def frames(self):
        """A board can be a frame beside the till; Odoo lets no page put its web client in a frame."""
        http = self.registry["ir.http"]
        post_dispatch = http._post_dispatch

        def framed(response):
            post_dispatch(response)
            response.headers.pop("X-Frame-Options", None)

        return patch.object(http, "_post_dispatch", framed)

    def plan(self, tour, mode="light"):
        """A tour of the till on its floor plan, in the mode."""
        with appearance(mode):
            self.start_pos_tour(tour, login="pos_user", cookies={"pos_color_scheme": mode}, timeout=240)

    def flow(self, mode):
        """The till, a board and the floor plan in one browser, from Order to the payment."""
        with self.frames():
            self.plan("tecbase_kitchen_flow", mode)
        self.assertEqual(self.till.current_session_id.order_ids.mapped("state"), ["paid"])


@tagged("post_install", "-at_install")
class TestKitchen1440(KitchenTour):
    browser_size = "1440x900"

    def look(self, mode):
        attribute = self.env["product.attribute"].create({"name": "Sides", "create_variant": "no_variant", "display_type": "multi", "value_ids": [(0, 0, {"name": name}) for name in LONG_OPTIONS]})
        dish = self.bruschetta
        dish.name = LONG_DISH
        dish.product_tmpl_id.attribute_line_ids = [(0, 0, {"attribute_id": attribute.id, "value_ids": [(6, 0, attribute.value_ids.ids)]})]
        combo = self.env["product.combo"].create({"name": "Dish", "combo_item_ids": [(0, 0, {"product_id": dish.id})]})
        meal = self.env["product.product"].create({"name": "T-shirt & Pants Combo", "type": "combo", "available_in_pos": True, "combo_ids": [(6, 0, combo.ids)]})
        self.till.open_ui()
        self.sync(self.payload([(meal, 1, {}), (dish, 12, {
            "combo": 0, "attribute_value_ids": dish.product_tmpl_id.attribute_line_ids.product_template_value_ids.ids,
            "note": '[{"text": "Emergency", "colorIndex": 0}, {"text": "No Dressing", "colorIndex": 0}]', "customer_note": "The child of this table may not eat peanuts, eggs or milk",
        })], table_id=self.main_floor_table_5.id, customer_count=12))
        self.board("tecbase_kitchen_look", mode)

    def test_look_light(self):
        self.look("light")

    def test_look_dark(self):
        self.look("dark")

    def work(self, mode):
        self.till.open_ui()
        self.sync(self.payload([(self.bruschetta, 1, {}), (self.wholemeal_loaf, 2, {})], table_id=self.main_floor_table_5.id, customer_count=2))
        self.board("tecbase_kitchen_work", mode)

    def test_work_light(self):
        self.work("light")

    def test_work_dark(self):
        self.work("dark")

    def changes(self, mode):
        self.till.open_ui()
        payload = self.payload([(self.bruschetta, 1, {}), (self.wholemeal_loaf, 2, {})], table_id=self.main_floor_table_5.id)
        order = self.sync(payload)
        gone, changed = order.prep_order_ids.prep_line_ids
        self.sync({**payload, "lines": [[2, gone.pos_order_line_id.id], [1, changed.pos_order_line_id.id, {"note": "No butter"}]],
                   "prep_order_ids": [[1, order.prep_order_ids.id, {"prep_line_ids": [[1, gone.id, {"cancelled": 1}]]}]], "relations_uuid_mapping": {}})
        self.board("tecbase_kitchen_changes", mode)

    def test_changes_light(self):
        self.changes("light")

    def test_changes_dark(self):
        self.changes("dark")

    def late(self, mode):
        """Two tickets of 10 minutes; the Bar's late time is 5 minutes, the Kitchen's 15."""
        self.env.ref("tecbase_kitchen.station_bar").late_minutes = 5
        self.till.open_ui()
        self.sync(self.payload([(self.bruschetta, 1, {}), (self.coca_cola_test, 2, {})], table_id=self.main_floor_table_5.id, customer_count=2))
        self.env["tecbase.kitchen.ticket"].sudo().search([]).sent_at = fields.Datetime.now() - timedelta(minutes=10)
        with on_each_page(CLOCK):
            self.board("tecbase_kitchen_late", mode)

    def test_late_light(self):
        self.late("light")

    def test_late_dark(self):
        self.late("dark")

    def test_flow_light(self):
        self.flow("light")

    def test_flow_dark(self):
        self.flow("dark")

    def settings(self, mode):
        """A manager adds a station; a chef reads the list of tickets, and has no Configuration."""
        new_test_user(self.env, login="kitchen_manager", groups="point_of_sale.group_pos_manager")
        self.env["pos.category"].create({"name": "Breads and Pastries"})
        self.till.open_ui()
        self.sync(self.payload([(self.bruschetta, 1, {}), (self.coca_cola_test, 2, {})], table_id=self.main_floor_table_5.id))
        tickets = self.env["tecbase.kitchen.ticket"].sudo().search([])
        tickets.sent_at = fields.Datetime.now() - timedelta(minutes=12)
        self.main_floor.name = "Main Floor (Second Storey)"
        bar = self.env.ref("tecbase_kitchen.station_bar")
        bar.name = "Bar of the Second Storey"
        tickets.filtered(lambda ticket: ticket.station_id == bar).set_state("ready")
        for action, tour, login in (("stations", "tecbase_kitchen_new_station", "kitchen_manager"), ("tickets", "tecbase_kitchen_tickets", "kitchen_chef")):
            with self.subTest(tour), appearance(mode):
                self.start_tour(f"/odoo/action-tecbase_kitchen.action_{action}", tour, login=login, cookies={"color_scheme": mode})
                self.assertEqual(self.env["tecbase.kitchen.station"].search([("name", "=", "Kitchen of the Second Storey")]).late_minutes, 1000)

    def test_settings_light(self):
        self.settings("light")

    def test_settings_dark(self):
        self.settings("dark")

    def test_order_of_the_till(self):
        self.start_pos_tour("tecbase_kitchen_till", login="pos_user", timeout=240)
        self.board("tecbase_kitchen_stations")


@tagged("post_install", "-at_install")
class TestKitchen390(TestKitchen1440):
    browser_size = "390x844"
    touch_enabled = True
    allow_inherited_tests_method = True  # Odoo's loader runs only a class's own test methods without it

    test_order_of_the_till = None  # at 1440 only


@tagged("post_install", "-at_install")
class TestKitchenOrder(KitchenTour):
    """What one press of Order sends to the board, at a till with a printer for the drinks only."""

    browser_size = "1440x900"

    def order(self, tour, printer=True):
        self.till.preparation_printer_ids = printer and self.printer
        self.start_pos_tour(tour, login="pos_user", timeout=240)
        self.board(f"{tour}_board")

    def test_printer_that_takes_no_dish(self):
        self.order("tecbase_kitchen_no_print")

    def test_printer_and_stations(self):
        self.order("tecbase_kitchen_print")
        self.assertEqual(len(self.till.current_session_id.order_ids.print_history), 1)

    def test_reprint_after_a_failed_print(self):
        self.order("tecbase_kitchen_reprint")
        self.assertEqual([[line["basic_name"] for line in change["addedQuantity"]] for change in self.till.current_session_id.order_ids.print_history], [["Coca-Cola"]])

    def test_retry_of_a_failed_print(self):
        self.order("tecbase_kitchen_retry")

    def test_reprint_of_a_dish_with_no_station(self):
        kitchen = self.env.ref("tecbase_kitchen.station_kitchen")
        kitchen.write({"takes_other": False, "category_ids": self.bruschetta.pos_categ_ids})
        self.env.ref("tecbase_kitchen.station_bar").active = False
        self.order("tecbase_kitchen_reprint_no_station")

    def test_window_of_a_failed_print(self):
        self.order("tecbase_kitchen_window")

    def test_late_and_ready_on_the_floor_plan(self):
        self.order("tecbase_kitchen_plan", printer=False)
        for mode in ("light", "dark"):
            with self.subTest(mode=mode):
                # Almost as old as a ticket on a board can be: the longest text.
                self.env["tecbase.kitchen.ticket"].sudo().search([]).write({"state": "prepare", "sent_at": fields.Datetime.now() - timedelta(minutes=710)})
                self.plan("tecbase_kitchen_plan_late", mode)

    def test_floor_plan_with_no_live_message(self):
        self.order("tecbase_kitchen_plan", printer=False)
        with on_each_page(CLOCK), patch.object(self.registry["ir.websocket"], "_build_bus_channel_list", lambda *args: []):
            self.plan("tecbase_kitchen_plan_read")

    def test_courses(self):
        self.order("tecbase_kitchen_courses")
        for ticket in self.env["tecbase.kitchen.ticket"].sudo().search([]):
            ticket.sent_at -= timedelta(minutes=20)
        for mode in ("light", "dark"):
            self.board("tecbase_kitchen_course_waits", mode)
        self.start_pos_tour("tecbase_kitchen_fire", login="pos_user", timeout=240)
        self.board("tecbase_kitchen_course_fired")

    def history(self):
        return [[line["basic_name"] for line in change["addedQuantity"] or change["noteUpdate"]] for change in self.till.current_session_id.order_ids.print_history or []]

    def test_printer_that_does_not_answer(self):
        self.order("tecbase_kitchen_slow_printer")
        self.assertEqual(self.history(), [["Coca-Cola"]])

    def test_second_order_while_the_printer_does_not_answer(self):
        self.order("tecbase_kitchen_slow_printer_two")
        self.assertEqual(self.history(), [["Coca-Cola"], ["Coca-Cola"]])

    def test_sync_that_gets_no_answer(self):
        self.order("tecbase_kitchen_no_answer")
        self.assertEqual(self.history(), [["Coca-Cola"]])

    def test_two_printers_with_one_dead(self):
        self.printer += self.printer.copy({"name": "Food Printer", "product_categories_ids": [(6, 0, self.bruschetta.pos_categ_ids.ids)]})
        self.order("tecbase_kitchen_two_printers")

    def test_fire_while_the_printer_does_not_answer(self):
        self.order("tecbase_kitchen_courses")
        for ticket in self.env["tecbase.kitchen.ticket"].sudo().search([]):
            ticket.sent_at -= timedelta(minutes=20)
        self.start_pos_tour("tecbase_kitchen_fire_slow", login="pos_user", timeout=240)
        self.board("tecbase_kitchen_course_fired")
        self.assertEqual(self.history()[-1], ["Coca-Cola"])

    def test_merge_while_the_printer_does_not_answer_then_retry(self):
        self.order("tecbase_kitchen_merge_retry")

    def test_merge_while_the_printer_does_not_answer_then_reprint(self):
        self.order("tecbase_kitchen_merge_continue")

    def test_two_merges_while_the_printer_does_not_answer(self):
        self.order("tecbase_kitchen_merge_twice")

    def test_merge_that_the_server_did_not_end(self):
        self.till.preparation_printer_ids = self.printer
        self.start_pos_tour("tecbase_kitchen_merge_not_deleted", login="pos_user", timeout=240)

    def test_merge_while_the_first_of_two_printers_does_not_answer(self):
        self.printer += self.printer.copy({"name": "Food Printer", "product_categories_ids": [(6, 0, self.bruschetta.pos_categ_ids.ids)]})
        self.order("tecbase_kitchen_merge_two_printers")

    def test_merge_while_the_paper_of_fire_waits(self):
        self.order("tecbase_kitchen_merge_fire")

    def test_cancel_while_the_printer_does_not_answer(self):
        self.order("tecbase_kitchen_cancel_retry")

    def test_payment_with_no_order(self):
        self.order("tecbase_kitchen_pay")

    def test_payment_with_no_order_and_no_printer(self):
        self.order("tecbase_kitchen_pay_no_printer", printer=False)

    def test_payment_with_no_order_and_a_dead_printer(self):
        self.order("tecbase_kitchen_pay_dead_printer")

    def test_payment_that_the_server_closed(self):
        # With no printer: after a print, Odoo syncs the order itself.
        self.order("tecbase_kitchen_pay_server", printer=False)

    def test_payment_after_order(self):
        self.order("tecbase_kitchen_pay_later")

    def test_split_bill(self):
        self.order("tecbase_kitchen_split")
        lines = self.till.current_session_id.order_ids.prep_order_ids.prep_line_ids
        self.assertEqual(lines.filtered("tecbase_split_from").mapped("tecbase_split_from"), lines.filtered(lambda line: not line.tecbase_split_from).mapped("uuid"))

    def test_merged_tables(self):
        self.order("tecbase_kitchen_merge")

    def test_merged_tables_with_two_presses_then_order(self):
        self.order("tecbase_kitchen_merge_order")

    def test_merged_tables_with_two_presses_then_payment(self):
        self.order("tecbase_kitchen_merge_pay")

    def test_merge_into_an_order_with_an_unsent_drink(self):
        self.order("tecbase_kitchen_merge_unsent")

    def test_merge_into_an_order_that_the_server_does_not_have(self):
        self.order("tecbase_kitchen_merge_offline_order")

    def test_break_combo_sends_no_other_dish(self):
        combos = self.env["product.combo"].create([{"name": dish.name, "combo_item_ids": [(0, 0, {"product_id": dish.id})]} for dish in (self.bruschetta, self.coca_cola_test)])
        self.env["product.product"].create({"name": "Lunch Set", "type": "combo", "available_in_pos": True, "list_price": 9, "pos_categ_ids": self.bruschetta.pos_categ_ids, "combo_ids": combos})
        self.order("tecbase_kitchen_break_combo")


@tagged("post_install", "-at_install")
class TestKitchenLive(KitchenTour):
    """An open board and what comes in later. No 30-second read runs before the tour asks for it (CLOCK)."""

    browser_size = "1440x900"

    def open_board(self, tour, messages=False):
        """A cashier's board; the page has the till's data of three orders, which the tour sends."""
        self.till.with_user(self.pos_user).open_ui()
        orders = [self.payload([(self.bruschetta, 1, {})], key=name, floating_order_name=name) for name in ("One", "Two", "Three")]
        websocket = self.registry["ir.websocket"]
        channels = websocket._build_bus_channel_list
        with (
            on_each_page(CLOCK + f"window.kitchenOrders = {json.dumps(orders, default=str)};"),
            appearance("light"),
            patch.object(websocket, "_build_bus_channel_list", lambda *args: channels(*args) if messages else []),
        ):
            self.start_tour("/odoo/kitchen", tour, login="pos_user")

    def test_till_and_two_boards(self):
        with on_each_page(CLOCK), self.frames():
            self.start_pos_tour("tecbase_kitchen_live", login="pos_user", timeout=240)

    def test_no_live_message(self):
        self.open_board("tecbase_kitchen_read")

    def test_no_connection(self):
        self.open_board("tecbase_kitchen_offline")

    def test_sound(self):
        self.open_board("tecbase_kitchen_sound", messages=True)


@tagged("post_install", "-at_install")
class TestResidualOrder(test_frontend.TestFrontendCommon):
    """Odoo's test expects no number on a table with an unsent drink at a till with no printer (v1.0.1 D9): right with the stations off."""

    def test_user_on_residual_order(self):
        self.env["tecbase.kitchen.station"].search([]).active = False
        test_frontend.TestFrontend.test_user_on_residual_order(self)


@tagged("post_install", "-at_install", "-standard", "tecbase_stations_off")
class TestRestaurantStationsOff(test_frontend.TestFrontendCommon):
    """Odoo's test expects the dishes to wait for Order again after a failed print (v1.0.1 D10): right with the stations off. It fails at
    times by its own fault, so only dev/odoo-till-tests.sh runs it, with its tries (FLAKY), and not the normal run."""

    def test_01_pos_restaurant(self):
        self.env["tecbase.kitchen.station"].search([]).active = False
        test_frontend.TestFrontend.test_01_pos_restaurant(self)
