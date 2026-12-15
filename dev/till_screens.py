"""The till's side-by-side page (run 7, D4): 16 till screens, prototype | Odoo, at 1440x900 and 390x844, in Light and Dark.
dev/screens.sh till runs it on its own copy of the demo database. One walk on each side: a sale in a shop, then a table order
in a restaurant; a step that does not work shows "missing" and the walk goes on. Exit 1 when a screen does not show."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from screens import MODES, NO_PROTOTYPE, ODOO, SIZES, browser, finish, new_page, serve, shot

SHOP, RESTAURANT = 1, 4  # the demo's Furniture Shop and Restaurant
PHONE = 820  # the prototype's phone width (pos.css)


class Prototype:
    def __init__(self, page, base):
        self.page, self.base, self.phone = page, base, page.viewport_size["width"] <= PHONE

    def click(self, selector, n=0):
        self.page.locator(selector).nth(n).click(timeout=8000)

    def menu(self, act):
        self.click("[popovertarget=pos-menu]")
        self.click(f"#pos-menu [data-act={act}]")

    def close_dialog(self):
        if self.page.locator("dialog[open]").count():
            self.click("dialog[open] header [data-dclose]")

    def cart(self):
        if self.phone and not self.page.locator(".pos-register.show-cart").count():
            self.click(".pos-mobile-bar")

    # The register opens on a running session: close it, and the page shows the opening form.
    def open_register(self):
        self.page.goto(f"{self.base}pos.html")
        self.page.wait_for_load_state("networkidle")
        self.page.evaluate("""() => { const state = JSON.parse(sessionStorage["tecbase.pos.v2"]);
            state.configs.shop.session = null; sessionStorage["tecbase.pos.v2"] = JSON.stringify(state); }""")
        self.page.reload()
        self.page.wait_for_selector("[data-form=open]", timeout=8000)

    def register(self):
        self.click("[data-form=open] button")
        self.page.wait_for_selector(".pos-prod", timeout=8000)
        if self.phone and self.page.locator(".pos-register.show-cart").count():
            self.click(".pos-cart-head [data-act=mcart]")
        for n in (0, 1, 2):
            self.click(".pos-prod", n)

    def options(self):  # only the restaurant's dishes have options
        self.restaurant()
        self.click("[data-table=T4]")
        self.click("dialog[open] .pos-opt")
        self.click(".pos-prod")
        self.page.wait_for_selector("dialog[open] .pos-optgrid", timeout=8000)

    def customers(self):
        self.shop()
        self.cart()
        self.click("[data-act=customer]")

    def note(self):
        self.close_dialog()
        self.cart()
        self.click(".pos-lines [data-line]")
        self.click("[data-act=note]")

    def payment(self):
        self.close_dialog()
        self.cart()
        self.click("[data-act=pay]")
        self.click(".pos-method")

    def receipt(self):
        self.click("[data-act=validate]")

    def orders(self):
        self.click("[data-screen=orders]")
        self.click("[data-otab]", 1)

    def burger(self):
        self.click("[popovertarget=pos-menu]")

    def cash(self):
        self.page.keyboard.press("Escape")
        self.menu("cash")

    def close(self):
        self.close_dialog()
        self.menu("close")

    def shop(self):
        self.page.goto(f"{self.base}pos.html?config=shop")
        self.page.wait_for_selector(".pos-prod", timeout=8000)

    def restaurant(self):
        self.page.goto(f"{self.base}pos.html")
        self.page.evaluate("TecWorkspace.setModule('kitchen', true)")  # the Restaurant & Kitchen Display extension
        self.page.goto(f"{self.base}pos.html?config=resto")
        self.page.wait_for_selector(".pos-table", timeout=8000)

    def table(self):
        self.click("[data-table=T10]")
        self.page.wait_for_selector(".pos-register", timeout=8000)

    def split(self):
        self.cart()
        self.click("[data-act=split]")


class Till:
    def __init__(self, page, turn):
        self.page, self.turn = page, turn  # turn: the number of this walk, for a free table

    def click(self, selector, n=0):
        self.page.locator(selector).locator("visible=true").nth(n).click(timeout=8000)

    def see(self, selector, timeout=8000):
        self.page.locator(selector).locator("visible=true").first.wait_for(timeout=timeout)

    def close_dialog(self):
        for _ in range(3):
            if not self.page.locator(".modal:visible").count():
                return
            self.page.keyboard.press("Escape")
            self.page.wait_for_timeout(500)

    def phone(self):
        return self.page.locator(".btn-switchpane:visible").count() > 0

    def cart(self):
        if self.page.locator(".btn-switchpane.review-button:visible").count():
            self.click(".btn-switchpane.review-button")

    def products(self):
        if self.page.locator(".actionpad .back-button:visible").count():
            self.click(".actionpad .back-button")
            self.page.wait_for_timeout(500)  # the till draws the products' side again; a click now is lost

    def goto(self, config):
        self.page.goto(f"{ODOO}/pos/ui/{config}", timeout=180000)  # the first visit builds the till's bundles
        self.see(".screen-login .open-register-btn", 60000)

    def lock(self):
        self.goto(SHOP)

    def open_register(self):
        self.click(".screen-login .open-register-btn")
        self.see(".modal .cash-input-sub-section")

    def register(self):
        self.click(".modal .modal-footer .btn-primary")
        self.see("article.product")
        for name in ("Desk Pad", "Monitor Stand"):
            self.click(f"article.product:has-text('{name}')")
            self.page.wait_for_timeout(500)

    def options(self):
        self.products()
        self.click("article.product:has-text('Customizable Desk')")
        self.see(".modal")

    def customers(self):
        self.close_dialog()
        self.cart()
        self.click(".product-screen .set-partner")
        self.see(".modal .partner-list")

    def note(self):
        self.close_dialog()
        self.cart()
        if self.page.locator(".mobile-more-button:visible").count():
            self.click(".mobile-more-button")
            self.click(".modal-body button:has-text('Note')")
        else:
            self.click(".control-buttons button:has-text('Note')")
        self.see(".modal textarea")

    def payment(self):
        self.close_dialog()
        self.products()
        self.click(".product-screen .pay-order-button, .btn-switchpane:has-text('Pay')")
        self.click(".paymentmethods .button.paymentmethod")
        self.see(".paymentline")

    def receipt(self):
        self.click(".payment-screen button.validation-button.next")
        self.see(".feedback-screen .button.validation:not([disabled])", 20000)
        self.page.wait_for_timeout(1500)

    def orders(self):
        self.click(".feedback-screen .button.validation")
        self.click(".pos-leftheader .orders-button")
        self.see(".ticket-screen")

    def burger(self):
        self.click(".pos-rightheader button:has([data-icon='menu'])")
        self.see(".o_pos_burger_menu_buttons")

    def cash(self):
        self.click(".o_pos_burger_menu_buttons button:has-text('Cash In/Out')")
        self.see(".modal .cash-reason")

    def close(self):
        self.close_dialog()
        self.burger()
        self.click(".o_pos_burger_menu_buttons button:has-text('Close Register')")
        self.see(".modal .close-pos-popup")

    def restaurant(self):  # this click closes the shop's session first, so the next walk opens the register again
        self.click(".modal .close-pos-popup .btn-primary:has-text('Close Register')")
        self.page.wait_for_timeout(1500)
        if self.page.locator(".modal button:has-text('Proceed Anyway'):visible").count():
            self.click(".modal button:has-text('Proceed Anyway')")
        self.see(".screen-login", 30000)
        self.goto(RESTAURANT)
        self.click(".screen-login .open-register-btn")
        self.page.wait_for_timeout(2500)
        if self.page.locator(".modal .cash-input-sub-section:visible").count():
            self.click(".modal .modal-footer .btn-primary")
        self.see(".floor-screen .o_fp_table")

    def table(self):
        self.click(".floor-screen .o_fp_table", self.turn)
        self.see("article.product")
        for name in ("Coca-Cola", "Water"):
            self.click(f"article.product:has-text('{name}')")
            self.page.wait_for_timeout(500)

    def split(self):
        self.cart()
        self.click(".mobile-more-button, .more-btn")
        self.click(".control-buttons button:has-text('Split'), .modal-body button:has-text('Split')")
        self.see(".splitbill-screen")

    def display(self):
        token = self.page.evaluate("""async () => { const call = await fetch('/web/dataset/call_kw/pos.config/read', {method: 'POST',
            headers: {'Content-Type': 'application/json'}, body: JSON.stringify({jsonrpc: '2.0', params: {model: 'pos.config', method: 'read',
            args: [[%d], ['access_token']], kwargs: {}}})}); return (await call.json()).result[0].access_token; }""" % RESTAURANT)
        theme = next(c["value"] for c in self.page.context.cookies(ODOO) if c["name"] == "pos_color_scheme")
        self.page.goto(f"{ODOO}/pos_customer_display/{RESTAURANT}/screens?access_token={token}&theme={theme}")
        self.page.wait_for_function("document.body.innerText.trim()", timeout=30000)


# name, what opens it, the step on each side (None: the prototype has no page for it)
ROWS = [
    ("Lock screen", "the till's first page", None, "lock"),
    ("Open register", "Open Register", "open_register", "open_register"),
    ("Register", "the shop's products and order", "register", "register"),
    ("Product options", "a product with attributes", "options", "options"),
    ("Customer list", "the order's customer button", "customers", "customers"),
    ("Note", "the order line's note", "note", "note"),
    ("Payment", "Payment, with one method", "payment", "payment"),
    ("Receipt", "Validate", "receipt", "receipt"),
    ("Orders", "Orders", "orders", "orders"),
    ("Menu", "the menu button", "burger", "burger"),
    ("Cash in or out", "Menu > Cash In/Out", "cash", "cash"),
    ("Close register", "Menu > Close Register", "close", "close"),
    ("Floor plan", "the restaurant's tables", "restaurant", "restaurant"),
    ("Table order", "a table", "table", "table"),
    ("Split", "Split", "split", "split"),
    ("Customer display", "the customer's screen", None, "display"),
]


def step(side, method, out, name):
    """The picture of one side after its step, or None when the step fails."""
    try:
        getattr(side, method)()
        side.page.wait_for_timeout(1000)
        return shot(side.page, out, name)
    except Exception as error:  # the row shows "missing"; the next row tries again
        print(f"{name}: {str(error).splitlines()[0]}", file=sys.stderr)
        side.page.screenshot(path=out / f"failed-{name}")  # what showed instead
        return None


def main(prototype, out, db):
    out.mkdir(parents=True, exist_ok=True)
    base = serve(prototype)
    cells = {}  # (row, size, mode) -> (prototype picture, Odoo picture); None: missing
    with sync_playwright() as pw:
        chrome = browser(pw)
        for turn, (width, height, mode) in enumerate((*size, mode) for size in SIZES for mode in MODES):
            page = new_page(chrome, width, height, mode, db)
            left, right = Prototype(page.context.new_page(), base), Till(page, turn)
            for i, (name, _what, proto, till) in enumerate(ROWS):
                tag = f"{i:02d}-{width}-{mode}"
                pair = (step(left, proto, out, f"{tag}-prototype.png") if proto else NO_PROTOTYPE, step(right, till, out, f"{tag}-odoo.png"))
                cells[name, width, mode] = pair
                print(f"{name} at {width}x{height} in {mode}: prototype {'missing' if pair[0] is None else 'ok' if proto else 'has none'}, Odoo {'ok' if pair[1] else 'missing'}")
            page.context.close()
        chrome.close()
    return finish("till", [(name, "", what) for name, what, *_ in ROWS], cells, out)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], Path(sys.argv[2]), sys.argv[3]))
