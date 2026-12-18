from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools import mute_logger


class PopupCase(HttpCase):
    def setUp(self):
        super().setUp()
        admin = self.env.ref("base.user_admin")
        Partner = self.env["res.partner"]
        self.customer = Partner.create({"name": "Popup Customer"})
        self.fourth = Partner.create({"name": "Popup Fourth"})
        Partner.create([{"name": "Popup Second"}, {"name": "Popup Third"}])
        product = self.env["product.product"].create({"name": "Popup Product", "list_price": 10})
        self.order = self.env["sale.order"].create({
            "partner_id": self.customer.id,
            "user_id": admin.id,
            "order_line": [(0, 0, {"product_id": product.id})],
        })


@tagged("post_install", "-at_install")
class TestPopup(PopupCase):
    def test_list_row(self):
        # More customers than the autocomplete shows, for its "Search More..." list in a dialog.
        self.env["res.partner"].create([{"name": f"Popup Many {n}"} for n in range(10)])
        self.start_tour("/odoo/sales", "tecbase_form_dialog_list", login="admin")
        # X, Escape and Save saved; Discard and the failed saves did not.
        self.assertEqual(self.order.partner_id, self.fourth)

    def test_chatter_and_links(self):
        admin = self.env.ref("base.user_admin")
        admin.email = "owner@example.com"  # the sender of "Send by Email"
        self.env.company.external_report_layout_id = self.env.ref("web.external_layout_standard")
        Partner = self.env["res.partner"]
        goods = self.env["product.product"].create({"name": "Popup Goods", "type": "consu", "list_price": 5})
        order = self.env["sale.order"].create({
            "partner_id": Partner.create({"name": "Chatter Order Customer"}).id,
            "user_id": admin.id,
            "order_line": [(0, 0, {"product_id": goods.id, "product_uom_qty": 2})],
        })
        order.action_confirm()
        # One unit delivered: a backorder for the other, so the Delivery smart button opens a list of two.
        order.picking_ids.move_ids.quantity = 1
        order.picking_ids.move_ids.picked = True
        order.picking_ids._action_done()
        self.assertEqual(len(order.picking_ids), 2)
        self.env["sale.order"].create({
            "partner_id": Partner.create({"name": "Chatter Quote Customer", "email": "quote@example.com"}).id,
            "user_id": admin.id,
            "order_line": [(0, 0, {"product_id": goods.id})],
        })
        self.start_tour("/odoo/sales", "tecbase_form_dialog_parts", login="admin")

    def test_calendar(self):
        # The Sales calendar shows orders on their next activity's deadline (today).
        self.order.activity_schedule("mail.mail_activity_data_todo", user_id=self.env.ref("base.user_admin").id)
        self.start_tour("/odoo/sales?view_type=calendar", "tecbase_form_dialog_calendar", login="admin")

    def test_new_from_list(self):
        self.start_tour("/odoo/action-contacts.action_contacts?view_type=list", "tecbase_form_dialog_new_list", login="admin")
        Partner = self.env["res.partner"]
        self.assertEqual(Partner.search_count([("name", "=", "Popup New Contact")]), 1)
        self.assertEqual(Partner.search_count([("name", "=", "Popup Dropped")]), 0)

    def test_address_and_back(self):
        # The page before the Sales list: the customers list.
        self.start_tour("/odoo/action-base.action_partner_form", "tecbase_form_dialog_address", login="admin")
        # The back button saved; the failed back and Discard did not.
        self.assertEqual(self.order.partner_id.name, "Popup Second")
        for close in ("x", "save"):
            self.start_tour("/odoo/action-base.action_partner_form", f"tecbase_form_dialog_back_after_{close}", login="admin")

    def test_back_forward(self):
        # F1: the forward's load waits for the pop-up's save; a record that cannot save loses nothing.
        self.start_tour("/odoo/action-base.action_partner_form", "tecbase_form_dialog_back_forward", login="admin")
        self.assertEqual(self.order.partner_id.name, "Popup Second")
        self.start_tour("/odoo/action-base.action_partner_form", "tecbase_form_dialog_back_forward_invalid", login="admin")
        self.assertEqual(self.order.partner_id.name, "Popup Second")

    def test_failed_back_forward_address(self):
        # F8: the pop-up stays with Odoo's error and the address has the record once.
        self.start_tour("/odoo/sales", "tecbase_form_dialog_back_forward_failed", login="admin")
        self.assertEqual(self.order.partner_id, self.customer)

    def test_refused_save(self):
        # Run 8 F32: the server refuses the login that another user has.
        user = new_test_user(self.env, login="popup_user", name="Popup User")
        new_test_user(self.env, login="popup_taken")
        with mute_logger("odoo.sql_db"):
            self.start_tour("/odoo/action-base.action_res_users", "tecbase_form_dialog_refused", login="admin")
        self.assertEqual(user.login, "popup_free")

    def test_sale_new(self):
        # F11: New in the Sales quotation list.
        Order = self.env["sale.order"]
        self.start_tour("/odoo/sales", "tecbase_form_dialog_sale_new", login="admin")
        self.assertEqual(Order.search_count([("partner_id.name", "=", "Popup Second")]), 1)
        self.assertEqual(Order.search_count([("partner_id.name", "=", "Popup Third")]), 0)
        self.env["sale.order.template"].create({"name": "Popup Template"})
        self.start_tour("/odoo/sales", "tecbase_form_dialog_sale_new_template", login="admin")

    def test_menu_race(self):
        # F2: a row click and a menu click in the same instant.
        self.start_tour("/odoo/sales", "tecbase_form_dialog_menu_race", login="admin")

    def test_pending_address(self):
        self.start_tour("/odoo/sales", "tecbase_form_dialog_pending_address", login="admin")

    def test_view_gone(self):
        self.start_tour("/odoo/sales", "tecbase_form_dialog_view_gone", login="admin")

    def test_title(self):
        self.start_tour("/odoo/sales", "tecbase_form_dialog_title", login="admin")
        self.start_tour("/odoo/action-contacts.action_contacts?view_type=list", "tecbase_form_dialog_title_new", login="admin")

    def test_title_without_a_number(self):
        partner = self.env["res.partner"].create({"name": "Popup No Number"})  # its Contact cell stays in the list (run 8b T-13 hides the source document)
        self.env["stock.picking"].create({"picking_type_id": self.env.ref("stock.picking_type_out").id, "partner_id": partner.id, "origin": "Popup No Number"}).name = "/"
        self.start_tour("/odoo/action-stock.action_picking_tree_all?view_type=list", "tecbase_form_dialog_title_no_number", login="admin")

    def test_toast_leaves_x_free(self):
        self.start_tour("/odoo/sales", "tecbase_form_dialog_toast", login="admin")
        self.assertEqual(self.order.partner_id, self.customer)

    def test_direct_load(self):
        # A record's address opened directly is Odoo's full page (D7).
        self.start_tour("/odoo/sales", "tecbase_form_dialog_direct", login="admin")
        goods = self.env["product.product"].create({"name": "Popup Goods", "type": "consu", "list_price": 5})
        order = self.env["sale.order"].create({
            "partner_id": self.customer.id,
            "user_id": self.env.ref("base.user_admin").id,  # in the Sales list's "My Quotations"
            "order_line": [(0, 0, {"product_id": goods.id})],
        })
        order.action_confirm()
        self.start_tour(f"/odoo/sales/{order.id}", "tecbase_form_dialog_direct_buttons", login="admin")
        self.start_tour("/odoo/sales", "tecbase_form_dialog_back_after_button", login="admin")

    def test_inline_editable_list(self):
        # An inline-editable list with an open button (D1).
        self.env["account.cash.rounding"].create({"name": "Popup Rounding", "rounding": 0.05})
        self.start_tour("/odoo/action-account.rounding_list_action", "tecbase_form_dialog_editable", login="admin")

    def test_list_open_action(self):
        # A list whose rows run their own action: a channel row opens the chat window (D1).
        self.env["discuss.channel"].create({"name": "Popup Channel"})
        self.start_tour("/odoo/action-mail.discuss_channel_action_view?view_type=list", "tecbase_form_dialog_open_action", login="admin")


@tagged("post_install", "-at_install")
class TestPopupWide(PopupCase):
    # F3: the review's size; Odoo puts the chatter at the side from its xxl size.
    browser_size = "1440x900"

    def test_width(self):
        self.start_tour("/odoo/sales", "tecbase_form_dialog_width", login="admin")


    def test_smart_buttons(self):
        # Run 8a F27: the product has the most smart buttons.
        admin = self.env.ref("base.user_admin")
        admin.group_ids += (self.env.ref("stock.group_stock_manager") + self.env.ref("stock.group_stock_multi_locations") + self.env.ref("sales_team.group_sale_manager")
                            + self.env.ref("purchase.group_purchase_manager"))
        cabinet = self.env["product.product"].create({"name": "Popup Cabinet", "is_storable": True})
        self.env["stock.quant"].with_context(inventory_mode=True).create({
            "product_id": cabinet.id, "location_id": self.env.ref("stock.stock_location_stock").id, "inventory_quantity": 12500,
        }).action_apply_inventory()
        for size in ("1440x900", "1024x768", "800x900"):
            with self.subTest(size):
                self.browser_size = size
                self.start_tour("/odoo/action-sale.product_template_action?view_type=list", "tecbase_form_dialog_smart_buttons", login="admin")
        self.start_tour(f"/odoo/action-sale.product_template_action/{cabinet.product_tmpl_id.id}", "tecbase_form_dialog_smart_buttons_page", login="admin")  # F37: at 800 px


@tagged("post_install", "-at_install")
class TestPopupLaptop(PopupCase):
    browser_size = "1366x768"

    def test_width(self):
        self.start_tour("/odoo/sales", "tecbase_form_dialog_width_laptop", login="admin")


@tagged("post_install", "-at_install")
class TestPopupPhone(PopupCase):
    browser_size = "390x844"
    touch_enabled = True

    def test_list_row_full_screen(self):
        # The list, not the kanban that Odoo shows first on a phone.
        self.start_tour("/odoo/sales?view_type=list", "tecbase_form_dialog_phone", login="admin")
