from odoo.tests import TransactionCase, tagged
from odoo.tools import BinaryBytes
from odoo.tools.misc import file_open

from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon
from odoo.addons.pos_hr.tests.test_frontend import TestPosHrHttpCommon
from odoo.addons.pos_restaurant.tests.test_frontend import TestFrontendCommon

from .test_screens import appearance, on_each_page

LONG_NAME = "Partner Test 1 Perusahaan Pembinaan dan Perdagangan Antarabangsa Sungai Buloh Sdn Bhd"


class Till:
    """A sale at the till (run 7, D4) in Odoo's own test tills; the tours are tours/till_tour.js."""

    _test_user_groups = None  # as Odoo's till tests
    allow_inherited_tests_method = True  # Odoo's loader runs only a class's own test methods without it
    tour = None

    def till_tour(self, mode):
        """Walks the till, then checks that the sale ended as paid orders in a closed session."""
        self.env["res.partner"].search([("name", "=", "Partner Test 1")], limit=1).name = LONG_NAME
        with file_open("tecbase_theme/static/src/img/logo.png", "rb") as picture:  # the Business's own picture
            self.bank_payment_method.image = BinaryBytes(picture.read())
        self.main_pos_config.write({"iface_tipproduct": True, "tip_product_id": self.env.ref("point_of_sale.product_product_tip").id})
        # The owner: a cashier without the manager's rights has no Cash In/Out.
        with appearance(mode):
            self.start_pos_tour(self.tour, login="pos_admin", cookies={"pos_color_scheme": mode}, timeout=240)
        orders = self.env["pos.order"].search([("config_id", "=", self.main_pos_config.id)])
        self.assertTrue(orders)
        self.assertLessEqual(set(orders.mapped("state")), {"paid", "done"})
        self.assertEqual(orders.session_id.mapped("state"), ["closed"])

    def test_light(self):
        self.till_tour("light")

    def test_dark(self):
        self.till_tour("dark")


class ShopTill(Till):
    tour = "tecbase_till_shop"


class RestaurantTill(Till):
    tour = "tecbase_till_restaurant"


@tagged("post_install", "-at_install")
class TestShopTill1440(ShopTill, TestPointOfSaleHttpCommon):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestShopTill390(ShopTill, TestPointOfSaleHttpCommon):
    browser_size = "390x844"
    touch_enabled = True


@tagged("post_install", "-at_install")
class TestCustomerDisplay(Till, TestPointOfSaleHttpCommon):
    tour = "tecbase_till_display"
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestTillSwitch(TestPointOfSaleHttpCommon):
    """The Light/Dark switch in the till's menu (tours/till_switch_tour.js)."""

    _test_user_groups = None
    browser_size = "1440x900"

    def test_switch_keeps_the_order(self):
        self.start_pos_tour("tecbase_till_switch", login="pos_admin", timeout=240)

    def test_refused_cookie_gives_no_reload_loop(self):
        with on_each_page("""
            const own = Object.getOwnPropertyDescriptor(Document.prototype, "cookie");
            Object.defineProperty(document, "cookie", {
                get: () => own.get.call(document),
                set: (value) => value.includes("color_scheme") || own.set.call(document, value),
            });
            localStorage.setItem("tecbase.appearance", "dark");
            sessionStorage.setItem("tecbase_loads", Number(sessionStorage.getItem("tecbase_loads")) + 1);
        """):
            self.start_pos_tour("tecbase_till_refused_cookie", login="pos_admin", timeout=240)

    def test_system_follows_the_computer(self):
        # The computer's mode is faked and kept over a reload (the till loads again at a change).
        with on_each_page("""
            const query = {matches: sessionStorage.getItem("fake_dark") === "1", media: "(prefers-color-scheme: dark)", fns: []};
            query.addEventListener = (type, fn) => query.fns.push(fn);
            query.removeEventListener = () => {};
            const real = window.matchMedia.bind(window);
            window.matchMedia = (text) => text.includes("prefers-color-scheme") ? query : real(text);
            window.__setDark = (dark) => {
                sessionStorage.setItem("fake_dark", dark ? "1" : "0");
                query.matches = dark;
                query.fns.forEach((fn) => fn({matches: dark}));
            };
            sessionStorage.setItem("tecbase_loads", Number(sessionStorage.getItem("tecbase_loads")) + 1);
        """):
            self.start_pos_tour("tecbase_till_follows_system", login="pos_admin", timeout=240)


@tagged("post_install", "-at_install")
class TestRestaurantTill1440(RestaurantTill, TestFrontendCommon):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestRestaurantTill390(RestaurantTill, TestFrontendCommon):
    browser_size = "390x844"
    touch_enabled = True


@tagged("post_install", "-at_install")
class TestTillNoDiscard(TestPosHrHttpCommon):
    """A cashier without the right to cancel an order has no Discard."""

    browser_size = "1440x900"

    def test_no_discard(self):
        self.start_pos_tour("tecbase_till_no_discard", login="pos_admin")


@tagged("post_install", "-at_install")
class TestEmptyScreenPicture(TransactionCase):
    """The empty screens' picture is TecBase's blue, not Odoo's plum circle (run 7, D9)."""

    def test_faces_are_blue(self):
        css = self.env["ir.qweb"]._get_asset_bundle("web.assets_backend", js=False).css().raw.decode()
        for face in ("smiling_face", "neutral_face"):
            self.assertIn(f"/tecbase_theme/static/src/img/{face}.svg", css)
            with file_open(f"tecbase_theme/static/src/img/{face}.svg") as svg:
                self.assertNotIn("875A7B", svg.read().upper())
