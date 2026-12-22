import copy

from odoo import fields
from odoo.tests import new_test_user

from odoo.addons.point_of_sale.tests.common import CommonPosTest


class KitchenSync:
    """The till's part of an order for the kitchen, with no browser; the test class has self.till."""

    def payload(self, dishes, key="one", till=None, **values):
        """What the till sends at Order (its sync_from_ui): the order's lines, and one press with a preparation line for each.
        dishes: (product, quantity, values of the line; "combo" is the number of the combo's line)."""
        till = till or self.till
        lines, prep_lines, links, combos = [], [], {}, {}
        for number, (product, quantity, extra) in enumerate(dishes):
            extra = dict(extra)
            uuid, prep_uuid = f"{key}-line-{number}", f"{key}-prep-{number}"
            if (parent := extra.pop("combo", None)) is not None:
                combos[uuid] = {"combo_parent_id": f"{key}-line-{parent}"}
            lines.append([0, 0, {"uuid": uuid, "product_id": product.id, "qty": quantity, "price_unit": 7.31, "price_subtotal": 7.31 * quantity,
                                 "price_subtotal_incl": 7.31 * quantity, "discount": 0, "tax_ids": [[6, False, []]], **extra}])
            prep_lines.append([0, 0, {"uuid": prep_uuid, "product_id": product.id, "quantity": quantity, "cancelled": 0,
                                      "attribute_value_ids": extra.get("attribute_value_ids", [])}])
            links[prep_uuid] = {"pos_order_line_id": uuid}
        return {
            "uuid": f"{key}-order", "state": "draft", "session_id": till.current_session_id.id, "user_id": self.env.uid, "company_id": till.company_id.id,
            "date_order": fields.Datetime.to_string(fields.Datetime.now()), "amount_total": 0, "amount_paid": 0, "amount_tax": 0, "amount_return": 0,
            "lines": lines, "payment_ids": [], "prep_order_ids": [[0, 0, {"uuid": f"{key}-press", "prep_line_ids": prep_lines}]],
            "relations_uuid_mapping": {"pos.order.line": combos, "pos.prep.line": links}, **values,
        }

    def sync(self, payload):
        """The till's sync; the new order, or the one that was there."""
        self.env["pos.order"].sync_from_ui([copy.deepcopy(payload)])
        return self.env["pos.order"].search([("uuid", "=", payload["uuid"])])


class KitchenCommon(KitchenSync, CommonPosTest):
    """A restaurant till with a table, Food (with a subcategory) for the Kitchen and Drinks for the Bar."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kitchen = cls.env.ref("tecbase_kitchen.station_kitchen")
        cls.bar = cls.env.ref("tecbase_kitchen.station_bar")
        cls.food, cls.drinks = cls.env["pos.category"].create([{"name": "Food"}, {"name": "Drinks"}])
        cls.noodles = cls.env["pos.category"].create({"name": "Noodles", "parent_id": cls.food.id})
        cls.bar.category_ids = cls.drinks
        cls.laksa = cls.dish("Laksa", cls.noodles)
        cls.satay = cls.dish("Satay", cls.food)
        cls.teh = cls.dish("Teh Tarik", cls.drinks)
        cls.till = cls.pos_config_usd
        cls.till.module_pos_restaurant = True
        cls.till.open_ui()
        cls.table = cls.till.floor_ids.table_ids[:1]
        cls.chef = new_test_user(cls.env, login="kitchen_chef", groups="tecbase_kitchen.group_kitchen", company_id=cls.till.company_id.id, company_ids=[(6, 0, cls.till.company_id.ids)])

    @classmethod
    def dish(cls, name, categories, **values):
        return cls.env["product.product"].create({"name": name, "available_in_pos": True, "list_price": 7.31, "taxes_id": False, "pos_categ_ids": [(6, 0, categories.ids)], **values})

    def tickets(self, user=None):
        """The board of a user with only the Kitchen right, as {station: [dish names]} for each ticket."""
        board = self.env["tecbase.kitchen.ticket"].with_user(user or self.chef).get_board()
        return [(ticket["station"]["name"], [dish["name"] for dish in ticket["dishes"]]) for ticket in board["tickets"]]
