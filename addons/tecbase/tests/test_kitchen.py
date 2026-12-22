from odoo.tests import new_test_user, tagged

from odoo.addons.pos_restaurant.tests.test_frontend import TestFrontendCommon
from odoo.addons.tecbase_kitchen.tests.common import KitchenSync

from .test_screens import appearance

# As long as the longest values of the demo data: a dish, its options, a combo and the till's notes.
LONG_DISH = "Virtual Interior Design Black embroidered"
LONG_OPTIONS = ("Belgian fresh homemade fries", "Smashed sweet potatoes")


class KitchenTour(KitchenSync, TestFrontendCommon):
    """The board of a chef who has only the Kitchen right (tours/kitchen_tour.js)."""

    _test_user_groups = None  # as Odoo's till tests

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.till = cls.pos_config
        cls.till.preparation_printer_ids = False
        cls.env.ref("tecbase_kitchen.station_bar").category_ids = cls.coca_cola_test.pos_categ_ids
        new_test_user(cls.env, login="kitchen_chef", groups="tecbase_kitchen.group_kitchen")

    def board(self, tour, mode="light"):
        with appearance(mode):
            self.start_tour("/odoo/kitchen", tour, login="kitchen_chef")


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

    def test_order_of_the_till(self):
        self.start_pos_tour("tecbase_kitchen_till", login="pos_user", timeout=240)
        self.board("tecbase_kitchen_stations")


@tagged("post_install", "-at_install")
class TestKitchen390(TestKitchen1440):
    browser_size = "390x844"
    touch_enabled = True
    allow_inherited_tests_method = True  # Odoo's loader runs only a class's own test methods without it

    test_order_of_the_till = None  # at 1440 only
