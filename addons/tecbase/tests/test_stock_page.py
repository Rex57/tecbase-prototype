from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestStockPage(TransactionCase):
    """Run 8b T-11 (D8): the stock page's three tabs, Items, Locations and Movements, as panels of the Dashboard view."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        Location = env["stock.location"]
        cls.warehouse = env["stock.warehouse"].search([("company_id", "=", env.company.id)], limit=1)
        root = Location.create({"name": "Page Root", "usage": "view", "location_id": cls.warehouse.view_location_id.id})  # in the warehouse: its stock on hand
        cls.prefix = "Page Root"  # Odoo names a view location without its parent's name
        cls.places = Location.create([{"name": f"Page {n}", "location_id": root.id} for n in range(1, 7)])
        cls.shelf = Location.create({"name": "Shelf", "location_id": cls.places[0].id})
        Product = env["product.product"]
        cls.bolt = Product.create({"name": "Page Bolt", "default_code": "PB", "is_storable": True, "standard_price": 2})
        cls.nut = Product.create({"name": "Page Nut", "is_storable": True, "standard_price": 0.5})
        Quant = env["stock.quant"]
        # The bolt: 1 to 6 in Page 1 to 6 and 20 on Page 1's shelf; the nut: 10 in Page 3. By location (with its shelf): Page 1 21, Page 3 13,
        # Page 6 6, Page 5 5, Page 4 4, Page 2 2: the five biggest are columns, Page 2 is "Other".
        for quantity, place in enumerate(cls.places, start=1):
            Quant._update_available_quantity(cls.bolt, place, quantity)
        Quant._update_available_quantity(cls.bolt, cls.shelf, 20)
        Quant._update_available_quantity(cls.nut, cls.places[2], 10)
        warehouse = cls.warehouse
        env["stock.warehouse.orderpoint"].create({"product_id": cls.bolt.id, "warehouse_id": warehouse.id, "location_id": warehouse.lot_stock_id.id, "product_min_qty": 7, "product_max_qty": 20})
        cls.page = [("id", "in", (cls.bolt + cls.nut).ids)]
        cls.manager = new_test_user(env, "page.manager", groups="stock.group_stock_manager")
        cls.user = new_test_user(env, "page.user", groups="stock.group_stock_user")

    def items(self, user):
        [table] = self.env["product.product"].with_user(user).tecbase_panels(self.page, "items")
        return [column["label"] for column in table["columns"]], table["rows"]

    def test_items(self):
        # A column per internal location with stock, with what its sublocations hold, the five biggest; the rest in "Other"; each row's
        # locations and Other add up to the product's quantity on hand.
        money = self.env.company.currency_id.format
        columns, rows = self.items(self.manager)
        self.assertEqual(columns, ["Item", "Units", *(f"{self.prefix}/Page {n}" for n in (1, 3, 6, 5, 4)), "Other",
                                   "Reorder level", "Avg. cost", "Stock value"])
        item = {"res_model": "product.product"}  # the item's name opens the product; its code on a second line (review F8)
        self.assertEqual(rows, [
            [{"text": "Page Bolt", "code": "PB", "res_id": self.bolt.id, **item}, "Units", "21", "3", "6", "5", "4", "2", "7", money(2), money(82)],
            [{"text": "Page Nut", "code": "", "res_id": self.nut.id, **item}, "Units", "0", "10", "0", "0", "0", "0", "0", money(0.5), money(5)],
        ])
        for product, row in zip(self.bolt + self.nut, rows):
            self.assertEqual(sum(float(cell) for cell in row[2:8]), product.qty_available)

    def test_lot_cost(self):
        # A lot-valuated product's cost is its lot's, as the Inventory card's stock value (figures.py, tecbase_stock_value): 2 of a lot at 10 and
        # 3 of a lot at 20 are worth 80, 16 on average, whatever the product's own cost; Locations agrees.
        wine = self.env["product.product"].create({"name": "Page Wine", "is_storable": True, "tracking": "lot", "lot_valuated": True})
        old, new = self.env["stock.lot"].create([{"name": name, "product_id": wine.id} for name in ("Page Old", "Page New")])
        wine.standard_price = 1
        old.standard_price, new.standard_price = 10, 20
        self.assertEqual((wine.standard_price, old.standard_price, new.standard_price), (1, 10, 20))
        Quant = self.env["stock.quant"]
        Quant._update_available_quantity(wine, self.places[0], 2, lot_id=old)
        Quant._update_available_quantity(wine, self.places[1], 3, lot_id=new)
        money = self.env.company.currency_id.format
        [table] = self.env["product.product"].with_user(self.manager).tecbase_panels([("id", "=", wine.id)], "items")
        self.assertEqual(table["rows"][0][-2:], [money(16), money(80)])
        panels = self.env["stock.quant"].with_user(self.manager).tecbase_panels([("product_id", "=", wine.id)], "locations")
        self.assertEqual([[row["text"] for row in panel["rows"] if row["label"] == "Stock value"] for panel in panels], [[money(20)], [money(60)]])

    def test_consignment(self):
        # Review F10 (F24): the stock page values only the stock that Odoo values, as the Inventory card: 2 own units at 5 are worth 10; the 3
        # units held for a vendor (consignment) count in the quantity, not in the value nor in the average cost.
        crate = self.env["product.product"].create({"name": "Page Crate", "is_storable": True, "standard_price": 5})
        vendor = self.env["res.partner"].create({"name": "Page Vendor"})
        Quant = self.env["stock.quant"]
        Quant._update_available_quantity(crate, self.places[0], 2)
        Quant._update_available_quantity(crate, self.places[0], 3, owner_id=vendor)
        money = self.env.company.currency_id.format
        [table] = self.env["product.product"].with_user(self.manager).tecbase_panels([("id", "=", crate.id)], "items")
        self.assertEqual(table["rows"][0][2], "5")
        self.assertEqual(table["rows"][0][-2:], [money(5), money(10)])
        [panel] = self.env["stock.quant"].with_user(self.manager).tecbase_panels([("product_id", "=", crate.id)], "locations")
        self.assertEqual([row["text"] for row in panel["rows"] if row["label"] == "Stock value"], [money(10)])

    def test_more_than_a_page(self):
        # A page shows ROWS (80) rows at most: with one more, it says how many it shows of how many and points to Odoo's list; with ROWS
        # rows or fewer, no such line.
        products = self.env["product.product"].create([{"name": f"Page Many {n}", "is_storable": True} for n in range(81)])
        Items = self.env["product.product"].with_user(self.manager)
        [table] = Items.tecbase_panels([("name", "like", "Page Many")], "items")
        self.assertEqual((len(table["rows"]), table.get("note")), (80, "80 of 81 products: the List view shows them all."))
        [table] = Items.tecbase_panels([("id", "in", products[:80].ids)], "items")
        self.assertFalse(table.get("note"))
        stock, customers = self.places[0], self.env.ref("stock.stock_location_customers")
        place = {"location_id": stock.id, "location_dest_id": customers.id}
        self.env["stock.move"].create([{"product_id": self.nut.id, "product_uom_qty": 1, **place, "move_line_ids": [Command.create({"product_id": self.nut.id, "quantity": 1, **place})]}
                                       for _ in range(81)])
        Lines = self.env["stock.move.line"].with_user(self.manager)
        [table] = Lines.tecbase_panels([("product_id", "=", self.nut.id)], "movements")
        self.assertEqual((len(table["rows"]), table.get("note")), (80, "80 of 81 moves: the List view shows them all."))
        [table] = Lines.tecbase_panels([("product_id", "=", self.bolt.id)], "movements")
        self.assertFalse(table.get("note"))

    def test_tab_counts(self):
        # Each tab's count (P/erp-modules.js:46): the search's for the page shown: 2 products; 7 locations with stock of them (Page 1 to 6
        # and Page 1's shelf); no moves of the nut. A user without stock rights gets an access error.
        Product = self.env["product.product"].with_user(self.manager)
        self.assertEqual(Product.tecbase_tab_counts(self.page, "items")["items"], 2)
        self.assertEqual(Product.tecbase_tab_counts([("product_id", "in", (self.bolt + self.nut).ids)], "locations")["locations"], 7)
        self.assertEqual(Product.tecbase_tab_counts([("product_id", "=", self.nut.id)], "movements")["movements"], 0)
        for login, groups in (("tabs.employee", "base.group_user"), ("tabs.seller", "sales_team.group_sale_salesman"), ("tabs.accountant", "account.group_account_invoice")):
            with self.subTest(login=login), self.assertRaises(AccessError):
                self.env["product.product"].with_user(new_test_user(self.env, login, groups=groups)).tecbase_tab_counts([], "items")

    def test_below_reorder_level(self):
        # A product whose units are below its reorder level gets the prototype's note under the level (P/erp-modules.js:58-59: total <
        # reorder): 2 units for a level of 5; at its level (5 of 5) and with no level (0 of 0): no note.
        Product, Quant = self.env["product.product"], self.env["stock.quant"]
        low, even, free = Product.create([{"name": f"Page {name}", "is_storable": True} for name in ("Low", "Even", "Free")])
        for product, quantity in ((low, 2), (even, 5)):
            Quant._update_available_quantity(product, self.places[0], quantity)
            self.env["stock.warehouse.orderpoint"].create({"product_id": product.id, "warehouse_id": self.warehouse.id, "location_id": self.warehouse.lot_stock_id.id,
                                                           "product_min_qty": 5, "product_max_qty": 10})
        [table] = Product.with_user(self.user).tecbase_panels([("id", "in", (low + even + free).ids)], "items")
        level = [column["label"] for column in table["columns"]].index("Reorder level")
        self.assertEqual({row[0]["text"]: row[level] for row in table["rows"]},
                         {"Page Low": {"text": "5", "note": "Below reorder level"}, "Page Even": "5", "Page Free": "0"})

    def test_items_rights(self):
        # A stock user who is no manager gets no cost and no value, and may not read Odoo's value of the stock; a user without stock rights
        # gets an access error on each page.
        columns, rows = self.items(self.user)
        self.assertEqual(columns[-3:], [f"{self.prefix}/Page 4", "Other", "Reorder level"])
        self.assertEqual(len(rows[0]), len(columns))
        with self.assertRaises(AccessError):
            self.env["stock.quant"].with_user(self.user).search([("product_id", "=", self.bolt.id)], limit=1).read(["value"])
        locations = self.env["stock.quant"].with_user(self.user).tecbase_panels([("product_id", "in", (self.bolt + self.nut).ids)], "locations")
        self.assertNotIn("Stock value", [row["label"] for panel in locations for row in panel["rows"]])
        for login, groups in (("page.employee", "base.group_user"), ("page.seller", "sales_team.group_sale_salesman"), ("page.accountant", "account.group_account_invoice")):
            outsider = new_test_user(self.env, login, groups=groups)
            for model, page in (("product.product", "items"), ("stock.quant", "locations"), ("stock.move.line", "movements")):
                with self.subTest(login=login, page=page), self.assertRaises(AccessError):
                    self.env[model].with_user(outsider).tecbase_panels([], page)

    def dock(self):
        """An archived internal location right under the warehouse (no active internal location on its path) that held 2 nuts, now 0."""
        dock = self.env["stock.location"].create({"name": "Page Dock", "location_id": self.warehouse.view_location_id.id})
        Quant = self.env["stock.quant"]
        Quant._update_available_quantity(self.nut, dock, 2)
        Quant._update_available_quantity(self.nut, dock, -2)
        dock.active = False
        return dock

    def test_archived_location(self):
        # Review F3 (F17): a quant at 0 in an archived internal location under the warehouse leaves the Items page as it was; a quant that
        # is not 0 there (its path has no active internal location) counts in "Other".
        dock = self.dock()
        columns, rows = self.items(self.manager)
        self.assertEqual([rows[1][0]["text"], *rows[1][1:8]], ["Page Nut", "Units", "0", "10", "0", "0", "0", "0"])
        self.env["stock.quant"]._update_available_quantity(self.nut, dock, 4)
        [table] = self.env["product.product"].with_user(self.manager).tecbase_panels([("id", "=", self.nut.id)], "items")
        self.assertEqual([column["label"] for column in table["columns"]][:4], ["Item", "Units", f"{self.prefix}/Page 3", "Other"])
        self.assertEqual([table["rows"][0][0]["text"], *table["rows"][0][1:4]], ["Page Nut", "Units", "10", "4"])

    def test_locations_without_stock(self):
        # Review F4 (F18): a location whose quants are at 0 is no card of Locations, and its tab does not count it.
        self.dock()
        search = [("product_id", "in", (self.bolt + self.nut).ids)]
        panels = self.env["stock.quant"].with_user(self.manager).tecbase_panels(search, "locations")
        self.assertEqual([panel["title"] for panel in panels if panel["title"].endswith("Page Dock")], [])
        self.assertEqual(self.env["product.product"].with_user(self.manager).tecbase_tab_counts(search, "locations")["locations"], 7)

    def test_locations(self):
        # A card per internal location with stock of the search, three a row: "type · address" (review F8), its warehouse, and for a manager
        # the value of its stock.
        self.warehouse.partner_id.write({"street": "1 Page Road", "city": "Shah Alam"})
        panels = self.env["stock.quant"].with_user(self.manager).tecbase_panels([("product_id", "in", (self.bolt + self.nut).ids)], "locations")
        self.assertEqual([panel["title"] for panel in panels], [f"{self.prefix}/Page 1", f"{self.prefix}/Page 1/Shelf", *(f"{self.prefix}/Page {n}" for n in range(2, 7))])
        money = self.env.company.currency_id.format
        third = {row["label"]: row["text"] for row in panels[3]["rows"]}  # Page 3
        self.assertEqual(third, {"Warehouse": self.warehouse.name, "Stock value": money(3 * 2 + 10 * 0.5)})
        self.assertEqual((panels[3]["meta"], panels[3]["card"]), ("Internal · 1 Page Road, Shah Alam", True))

    def test_movements(self):
        # The done moves, the newest first: the product, from where, to where, the quantity (+ into stock, - out of it) and the document.
        stock = self.places[0]
        vendors, customers = self.env.ref("stock.stock_location_suppliers"), self.env.ref("stock.stock_location_customers")
        warehouse = self.warehouse
        pickings = []
        for kind, source, dest, quantity in (("in_type_id", vendors, stock, 5), ("out_type_id", stock, customers, 2), ("int_type_id", stock, self.places[1], 1)):
            picking = self.env["stock.picking"].create({"picking_type_id": warehouse[kind].id, "location_id": source.id, "location_dest_id": dest.id,
                                                        "move_ids": [Command.create({"product_id": self.nut.id, "product_uom_qty": quantity, "location_id": source.id, "location_dest_id": dest.id})]})
            picking.action_confirm()
            picking.move_ids.quantity = quantity
            picking.button_validate()
            pickings.append(picking)
        [table] = self.env["stock.move.line"].with_user(self.manager).tecbase_panels([("product_id", "=", self.nut.id), ("state", "=", "done")], "movements")
        self.assertEqual([column["label"] for column in table["columns"]], ["When", "Item", "From", "To", "Quantity", "Source document"])
        # into stock green, out of it red (review F8: erp-in, erp-out); a move of today says "Today 08:10"
        self.assertEqual([row[1:] for row in table["rows"]], [
            ["Page Nut", f"{self.prefix}/Page 1", f"{self.prefix}/Page 2", {"text": "1", "tone": ""}, pickings[2].name],
            ["Page Nut", f"{self.prefix}/Page 1", "Customers", {"text": "-2", "tone": "out"}, pickings[1].name],
            ["Page Nut", "Vendors", f"{self.prefix}/Page 1", {"text": "+5", "tone": "in"}, pickings[0].name],
        ])
        self.assertTrue(all(row[0].startswith("Today ") for row in table["rows"]), table["rows"])
