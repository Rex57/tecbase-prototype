from odoo.tests import new_test_user, tagged

from .common import KitchenCommon


@tagged("post_install", "-at_install")
class TestKitchenTickets(KitchenCommon):
    def test_one_ticket_for_each_station(self):
        payload = self.payload([(self.laksa, 2, {}), (self.teh, 1, {}), (self.satay, 6, {})], table_id=self.table.id, customer_count=3)
        self.sync(payload)
        self.assertEqual(self.tickets(), [("Kitchen", ["Laksa", "Satay"]), ("Bar", ["Teh Tarik"])])
        self.sync(payload)  # the till got no answer and sends it again
        self.assertEqual(self.tickets(), [("Kitchen", ["Laksa", "Satay"]), ("Bar", ["Teh Tarik"])])

    def test_what_a_ticket_shows(self):
        size = self.env["product.attribute"].create({"name": "Size", "create_variant": "no_variant", "value_ids": [(0, 0, {"name": "Large"}), (0, 0, {"name": "Own", "is_custom": True})]})
        self.laksa.product_tmpl_id.attribute_line_ids = [(0, 0, {"attribute_id": size.id, "value_ids": [(6, 0, size.value_ids.ids)]})]
        large, own = self.laksa.product_tmpl_id.attribute_line_ids.product_template_value_ids
        self.sync(self.payload([(self.laksa, 2, {
            "attribute_value_ids": [large.id, own.id], "note": '[{"text": "Less spicy", "colorIndex": 0}, {"text": "No egg", "colorIndex": 1}]', "customer_note": "For the child",
            "custom_attribute_value_ids": [[0, 0, {"custom_product_template_attribute_value_id": own.id, "custom_value": "half"}]],
        })], table_id=self.table.id, customer_count=3, internal_note='[{"text": "Birthday", "colorIndex": 0}]'))
        ticket, = self.env["tecbase.kitchen.ticket"].with_user(self.chef).get_board()["tickets"]
        self.assertEqual((ticket["name"], ticket["guests"], ticket["state"], ticket["notes"]), ("Table 1", 3, "prepare", ["Birthday"]))
        self.assertLess(ticket["age"], 60)
        dish, = ticket["dishes"]
        self.assertEqual((dish["name"], dish["quantity"], dish["options"], dish["notes"]), ("Laksa", 2, ["Large", "Own: half"], ["Less spicy, No egg", "For the child"]))

    def test_order_with_no_table(self):
        self.sync(self.payload([(self.laksa, 1, {})], key="named", floating_order_name="Siti"))
        order = self.sync(self.payload([(self.laksa, 1, {})], key="number"))
        names = [ticket["name"] for ticket in self.env["tecbase.kitchen.ticket"].with_user(self.chef).get_board()["tickets"]]
        self.assertTrue(order.tracking_number)
        self.assertEqual(names, ["Siti", f"Order {order.tracking_number}"])

    def test_floor_of_the_table(self):
        self.sync(self.payload([(self.laksa, 1, {})], table_id=self.table.id))
        Ticket = self.env["tecbase.kitchen.ticket"].with_user(self.chef)
        self.assertEqual(Ticket.get_board()["tickets"][0]["floor"], "")
        self.env["restaurant.floor"].create({"name": "Patio", "pos_config_ids": [(4, self.till.id)]})
        self.assertEqual(Ticket.get_board()["tickets"][0]["floor"], self.table.floor_id.name)

    def test_the_station_of_a_dish(self):
        self.kitchen.write({"takes_other": False, "category_ids": [(6, 0, self.food.ids)]})
        both = self.dish("Affogato", self.drinks | self.noodles)
        bare = self.dish("Gift Card", self.env["pos.category"])
        other = self.dish("Bread", self.env["pos.category"].create({"name": "Bakery"}))
        self.sync(self.payload([(self.laksa, 1, {}), (both, 1, {}), (bare, 1, {}), (other, 1, {})]))
        self.assertEqual(self.tickets(), [("Kitchen", ["Laksa", "Affogato"])])  # by the parent category; the first station only
        self.kitchen.sequence = 30
        self.sync(self.payload([(both, 1, {})], key="two"))
        self.assertEqual(self.tickets()[1:], [("Bar", ["Affogato"])])
        self.kitchen.takes_other = True
        self.sync(self.payload([(bare, 1, {}), (other, 1, {}), (self.teh, 1, {})], key="three"))
        self.assertEqual(self.tickets()[2:], [("Kitchen", ["Bread"]), ("Bar", ["Teh Tarik"])])

    def test_combo(self):
        combos = self.env["product.combo"].create([{"name": dish.name, "combo_item_ids": [(0, 0, {"product_id": dish.id})]} for dish in (self.laksa, self.teh)])
        lunch = self.dish("Lunch Set", self.food, type="combo", combo_ids=[(6, 0, combos.ids)])
        self.sync(self.payload([(lunch, 1, {}), (self.laksa, 1, {"combo": 0}), (self.teh, 1, {"combo": 0})]))
        self.assertEqual(self.tickets(), [("Kitchen", ["Laksa"]), ("Bar", ["Teh Tarik"])])
        board = self.env["tecbase.kitchen.ticket"].with_user(self.chef).get_board()
        self.assertEqual([dish["combo"] for ticket in board["tickets"] for dish in ticket["dishes"]], ["Lunch Set", "Lunch Set"])

    def test_tills_with_no_station(self):
        shop = self.pos_config_eur
        shop.open_ui()
        self.sync(self.payload([(self.laksa, 1, {})], key="shop", till=shop))
        self.assertEqual(self.tickets(), [])
        other = self.env["pos.config"].create({"name": "Other Restaurant", "module_pos_restaurant": True})
        self.kitchen.config_ids = other
        self.sync(self.payload([(self.laksa, 1, {}), (self.teh, 1, {})]))
        self.assertEqual(self.tickets(), [("Bar", ["Teh Tarik"])])
        other.active = False  # still the only till of the Kitchen
        self.sync(self.payload([(self.laksa, 1, {})], key="two"))
        self.assertEqual(self.tickets(), [("Bar", ["Teh Tarik"])])

    def test_the_only_till_of_a_station_is_deleted(self):
        popup, other = self.env["pos.config"].create([{"name": name, "module_pos_restaurant": True} for name in ("Pop-up", "Terrace")])
        grill, wok = self.env["tecbase.kitchen.station"].create([
            {"name": "Grill", "sequence": 1, "category_ids": self.food, "config_ids": popup},
            {"name": "Wok", "sequence": 2, "category_ids": self.food, "config_ids": popup | other},
        ])
        popup.unlink()
        self.assertEqual((grill.active, wok.active, self.kitchen.active), (False, True, True))
        self.sync(self.payload([(self.laksa, 1, {})]))
        self.assertEqual(self.tickets(), [("Kitchen", ["Laksa"])])

    def test_stations_of_another_company(self):
        away = self.env["res.company"].create({"name": "Other Kitchen Company"})
        till = self.env["pos.config"].with_company(away).create({"name": "Away", "module_pos_restaurant": True, "company_id": away.id, "payment_method_ids": []})
        own = self.env["pos.config"].create({"name": "Closed", "module_pos_restaurant": True, "active": False})  # an archived till is still a chosen one
        stations = self.env["tecbase.kitchen.station"].create([{"name": "Away Grill", "config_ids": till}, {"name": "Own Grill", "config_ids": own}])
        names = [station["name"] for station in self.env["tecbase.kitchen.ticket"].with_user(self.chef).get_board()["stations"]]
        self.assertEqual(set(names) & {"Kitchen", *stations.mapped("name")}, {"Kitchen", "Own Grill"})

    def test_categories_of_the_till(self):
        # What the till counts for Order: the categories that one of its stations makes.
        def categories(till):
            return self.env["pos.category"].browse(self.env["pos.config"]._load_pos_data_read(till, till)[0]["_tecbase_kitchen_categories"])

        self.assertLessEqual(self.food | self.noodles | self.drinks, categories(self.till))
        self.kitchen.write({"takes_other": False, "category_ids": [(6, 0, self.food.ids)]})
        self.assertEqual(categories(self.till), self.food | self.noodles | self.drinks)
        self.kitchen.active = False
        self.assertEqual(categories(self.till), self.drinks)
        self.assertFalse(categories(self.pos_config_eur))  # a shop

    def test_other_company(self):
        self.sync(self.payload([(self.laksa, 1, {})]))
        other = self.env["res.company"].create({"name": "Other Kitchen Company"})
        away = new_test_user(self.env, login="kitchen_away", groups="tecbase_kitchen.group_kitchen", company_id=other.id, company_ids=[(6, 0, other.ids)])
        self.assertEqual(self.tickets(), [("Kitchen", ["Laksa"])])
        self.assertEqual(self.tickets(away), [])
        self.assertFalse(self.env["tecbase.kitchen.ticket"].with_user(away).search([]))
