/* global posmodel */
import * as Dialog from "@point_of_sale/../tests/generic_helpers/dialog_util";
import * as TextInputPopup from "@point_of_sale/../tests/generic_helpers/text_input_popup_util";
import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import { inLeftSide } from "@point_of_sale/../tests/pos/tours/utils/common";
import * as FeedbackScreen from "@point_of_sale/../tests/pos/tours/utils/feedback_screen_util";
import * as PaymentScreen from "@point_of_sale/../tests/pos/tours/utils/payment_screen_util";
import * as ProductScreen from "@point_of_sale/../tests/pos/tours/utils/product_screen_util";
import * as TicketScreen from "@point_of_sale/../tests/pos/tours/utils/ticket_screen_util";
import * as FloorScreen from "@pos_restaurant/../tests/tours/utils/floor_screen_util";
import * as SplitBillScreen from "@pos_restaurant/../tests/tours/utils/split_bill_screen_util";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { cookie } from "@web/core/browser/cookie";
import { registry } from "@web/core/registry";
import { contrastFailures, hoverFailures } from "@tecbase/../tests/contrast";
import { animationsEnd } from "@tecbase/../tests/wait_content";
import { DESKTOP, PHONE, sidewaysFailures, sizeFailures } from "@tecbase/../tests/till_sizes";

// The till tours (run 7, D4): a sale in a shop and a table order in a restaurant, with Odoo's own tour helpers. On each
// screen: no error dialog, no visible text under the contrast bar and the prototype's sizes, at the width and in the mode of the test.

/** The checks on a screen that shows in `doc`, the till's page or the customer display's. */
async function check(screen, doc) {
    const mode = getComputedStyle(doc.body).color === "rgb(231, 237, 246)" ? "dark" : "light"; // the dark text colour
    const where = `${screen} at ${window.innerWidth}x${window.innerHeight} in ${mode === "dark" ? "Dark" : "Light"}`;
    if (mode !== (cookie.get("pos_color_scheme") || "light")) {
        throw new Error(`${where}: not the mode of the till's cookie`);
    }
    // Let the screen finish its first paint and its fades (the lock screen's takes 2.5 s).
    await new Promise((resolve) => requestAnimationFrame(() => setTimeout(resolve, 300)));
    await animationsEnd(doc);
    const dialog = doc.querySelector(".o_error_dialog")?.innerText.slice(0, 300);
    if (dialog) {
        throw new Error(`${where}: an error dialog: ${dialog}`);
    }
    const failures = [...contrastFailures(doc.body), ...hoverFailures(doc.body)];
    if (failures.length) {
        throw new Error(`${where}: ${failures.length} texts under the contrast bar:\n${failures.slice(0, 20).join("\n")}`);
    }
    const phone = window.innerWidth < 768;
    const sizes = sizeFailures((phone ? PHONE : DESKTOP)[screen] || [], mode, doc);
    if (sizes.length) {
        throw new Error(`${where}: ${sizes.length} values are not the prototype's:\n${sizes.join("\n")}`);
    }
    const sideways = phone && doc === document ? sidewaysFailures(doc) : [];
    if (sideways.length) {
        throw new Error(`${where}: scrolls sideways:\n${sideways.join("\n")}`);
    }
}
/** The checks on the till screen that shows `trigger`. */
const look = (screen, trigger) => ({
    content: `the till's ${screen} is readable`,
    trigger,
    timeout: 20000,
    run: () => check(screen, document),
});
/** The checks on the customer display, in its frame, when it shows `selector`. */
const lookDisplay = (screen, selector) => ({
    content: `the customer display's ${screen} is readable`,
    trigger: `.test-display:iframe ${selector}`,
    timeout: 30000,
    run: () => check(`Customer display, ${screen}`, document.querySelector(".test-display").contentDocument),
});
const DIALOG = ".modal:not(.o_inactive_modal)";
const onPhone = (step) => ({ ...step, isActive: ["mobile"] });
/** Opens the payment of a table's order: on a phone its Pay button can be in the order only, behind "Cart". */
const payTable = [
    onPhone({ trigger: ".product-screen", run: () => document.querySelector(".product-screen .review-button")?.click() }),
    { content: "pay the table", trigger: ".product-screen .actionpad .pay-order-button", run: "click" },
];

const payKey = (key) => ({ content: `the payment pad's ${key}`, trigger: `.till-pay-pad .numpad-button:contains(/^${key}$/)`, run: "click" });

/** Pays the order on the payment screen by card, up to the receipt message. */
const payByCard = () => [
    look("Payment", ".payment-screen"),
    PaymentScreen.clickPaymentMethod("Bank"),
    look("Payment with a line", ".payment-screen .paymentline"),
    PaymentScreen.clickValidate(),
    FeedbackScreen.isShown(),
    look("Receipt", ".feedback-screen .button.validation:not([disabled])"),
    FeedbackScreen.clickNextOrder(),
];

const isDark = () => cookie.get("pos_color_scheme") === "dark";
/** The payment pictures: in Dark only Odoo's own dark drawings turn light, not the picture of the Business. */
const methodPictures = {
    content: "the methods' pictures",
    trigger: ".paymentmethods .payment-method-icon",
    run() {
        const filter = (src) => getComputedStyle(document.querySelector(`.payment-method-icon[src^="${src}"]`)).filter;
        const [own, odoo] = [filter("/web/image/pos.payment.method/"), filter("/point_of_sale/static/")];
        if (own !== "none" || odoo.includes("invert") !== isDark()) {
            throw new Error(`the Business's picture has the filter ${own}, Odoo's drawing ${odoo}`);
        }
    },
};
/** A tip of 1.00, whose button then shows it. */
const tip = [
    PaymentScreen.clickTipButton(),
    look("Tip", `${DIALOG} .numpad`),
    { content: "1.00", trigger: `${DIALOG} .numpad-button:contains(/^1$/)`, run: "click" },
    { content: "the popup shows it", trigger: `${DIALOG} .popup-input:contains(1.00)` },
    Dialog.confirm(),
    look("Payment with a tip", ".payment-screen [name=tip-order] .text-action:contains(1.00)"),
];
/** Odoo's alert dialog, which a lost connection shows, and a notification. */
const messages = [
    { content: "an alert", trigger: ".product-screen", run: () => posmodel.dialog.add(AlertDialog, { title: "Connection Lost", body: "Some features are off." }) },
    look("Alert", `${DIALOG} .modal-title:contains(Connection Lost)`),
    Dialog.confirm(),
    { content: "a notification", trigger: "body:not(:has(.modal))", run: () => posmodel.notification.add("Saved", { sticky: true }) },
    {
        content: "its X is white in Dark",
        trigger: ".o_notification:contains(Saved) .btn-close",
        run() {
            const { filter } = getComputedStyle(this.anchor);
            if (filter.includes("invert(1)") !== isDark()) {
                throw new Error(`the X has the filter ${filter}`);
            }
            this.anchor.click();
        },
    },
];

/** Two methods: a part by card, then cash above the rest. The pad's keys change the chosen payment, on a phone too. */
const payTwoMethods = [
    { content: "invoice on", trigger: ".js_invoice:has(.oi[data-icon=square])", run: "click" },
    { content: "invoice off", trigger: ".js_invoice:has(.oi[data-icon=check_box])", run: "click" },
    { content: "the invoice box is empty", trigger: ".js_invoice .oi[data-icon=square]" },
    { content: "the arrow of Back to order", trigger: ".payment-screen .back-button .oi", run() { if (this.anchor.dataset.icon !== "arrow_back") { throw new Error(`Back to order shows ${this.anchor.dataset.icon}`); } } },
    methodPictures,
    look("Payment", ".payment-screen"),
    tip,
    PaymentScreen.clickPaymentMethod("Bank"),
    payKey("2"),
    PaymentScreen.selectedPaymentlineHas("Bank", "2.00"),
    PaymentScreen.remainingIs("11.98"),
    { content: "a part of the amount cannot be validated", trigger: ".payment-screen .validation-button.next.disabled:contains(Validate)", run: () => document.querySelector(".payment-screen .validation-button.next").click() },
    { content: "the order is not paid", trigger: ".payment-screen .paymentline.selected:contains(Bank)" },
    PaymentScreen.clickPaymentMethod("Cash"),
    { content: "paid in full", trigger: ".till-due:contains(Fully paid)" },
    payKey("5"),
    payKey("0"),
    PaymentScreen.selectedPaymentlineHas("Cash", "50.00"),
    { content: "the change, with no minus", trigger: ".till-due .payment-status-amount:contains(Change) .amount:contains(38.02):not(:contains(-))" },
    look("Payment, two methods", ".payment-screen .till-due:contains(Change)"),
    PaymentScreen.clickValidate(),
    FeedbackScreen.isShown(),
    { content: "the change on the receipt", trigger: ".feedback-screen .till-change:contains(38.02)" },
    look("Receipt with change", ".feedback-screen .button.validation:not([disabled])"),
    { content: "the bar's tab keeps the receipt", trigger: ".register-label.active", run: "click" },
    FeedbackScreen.clickNextOrder(),
];

/** Steps for a wide screen only, without the phone steps of Odoo's helpers. */
const onDesktop = (steps) =>
    steps.flat(Infinity).filter((step) => !step.isActive?.includes("mobile")).map((step) => ({ ...step, isActive: ["desktop"] }));
/** The product side at 1440: the search field above the pills, what a search shows, and "All". */
const products = [
    {
        content: "the search field is in the product side, above the categories",
        trigger: ".till-search input",
        run() {
            const [search, side, pills, grid] = [".till-search", ".rightpane", ".category-list", "article.product"].map((s) =>
                document.querySelector(s).getBoundingClientRect()
            );
            if (search.left < side.left || search.right > side.right || search.top < side.top || search.bottom > pills.top || pills.bottom > grid.top + 1) {
                throw new Error(`search ${search.top}-${search.bottom}, categories ${pills.top}-${pills.bottom}, products from ${grid.top}`);
            }
        },
    },
    { content: "All is chosen", trigger: ".category-button[aria-pressed=true]:contains(All)" },
    { content: "search", trigger: ".till-search input", run: "edit Desk Pad" },
    { content: "only the product that matches", trigger: "body:not(:has(article.product:not(:contains(Desk Pad)))) article.product:contains(Desk Pad)" },
    { content: "an empty search", trigger: ".till-search i[data-icon=close]", run: "click" },
    { content: "every product again", trigger: "article.product:contains(Whiteboard Pen)" },
    { content: "a category", trigger: ".category-button[aria-pressed=false]:contains(Chair test)", run: "click" },
    { content: "only its products", trigger: "body:not(:has(article.product:contains(Whiteboard Pen))) .category-button[aria-pressed=true]:contains(Chair test)" },
    { content: "All", trigger: ".category-button[aria-pressed=false]:contains(All)", run: "click" },
    { content: "every product again", trigger: ".category-list:has([aria-pressed=true]:contains(All)) + * article.product:contains(Whiteboard Pen)" },
];
/** The top bar's names and the current order's number of items. */
const topBar = [
    { content: "the till's name", trigger: ".till-brand:contains(Shop)" },
    { content: "the cashier's name", trigger: ".cashier-name:contains(A powerful PoS man!)" },
    { content: "the order has 2 items", trigger: ".floating-order-container .btn.active .till-count:contains(/^2$/)" },
];

/** Odoo holds a key back for a moment: it can be the first of a barcode. */
const keysDone = { content: "the keys are handled", trigger: ".numpad", run: () => new Promise((resolve) => setTimeout(resolve, 500)) };
const noDialog = { content: "no question and no error", trigger: "body:not(:has(.modal))" };
/** The order side at 1440: an empty order, the pad with and without a chosen line, and Discard. */
const order = [
    { content: "an empty order", trigger: ".till-empty:contains(Scan a barcode or tap a product.)" },
    { content: "nothing to pay", trigger: ".product-screen .pay-order-button:disabled" },
    {
        content: "nothing to discard, and the button shows its name",
        trigger: ".control-buttons:has(.till-discard:disabled)",
        run() {
            const label = getComputedStyle(this.anchor.querySelector(".till-discard"), "::after").content;
            if (label !== '"Discard"') {
                throw new Error(`Discard shows ${label}`);
            }
        },
    },
    ProductScreen.clickNumpad("+/-", "5"),
    keysDone,
    noDialog,
    { content: "the order is still empty", trigger: ".leftpane:not(:has(.orderline)) .till-empty" },
    ProductScreen.clickDisplayedProduct("Desk Pad"),
    { content: "one of a product shows its unit price", trigger: ".orderline:contains(Desk Pad):has(.qty:contains(/^1$/)) .till-unit:contains(/× .*1.98/)" },
    ProductScreen.clickNumpad("3", "Price", "1", "0", "%", "5", "0", "Qty"),
    ProductScreen.selectedOrderlineHas("Desk Pad", "3", "15.0"),
    { content: "a discount: the price of one after it", trigger: ".orderline:has(.info-list:contains(/50% discount off on .*30.00/)) .till-unit:contains(/× .*5.00/)" },
    ProductScreen.clickSelectedLine("Desk Pad", "3"),
    ProductScreen.clickNumpad("+/-", "7"),
    keysDone,
    noDialog,
    ProductScreen.orderLineHas("Desk Pad", "3", "15.0"),
    { content: "Discard", trigger: ".till-discard", run: "click" },
    Dialog.cancel(),
    ProductScreen.orderLineHas("Desk Pad", "3", "15.0"),
    { content: "Discard", trigger: ".till-discard", run: "click" },
    Dialog.confirm(),
    { content: "the order is gone", trigger: ".leftpane:not(:has(.orderline)) .till-empty" },
];
/** Two drinks for the bar's printer: Order shows how many wait, and sends them. */
const sendOrder = [
    Chrome.fakePrintChange(),
    ProductScreen.clickDisplayedProduct("Coca-Cola"),
    ProductScreen.clickDisplayedProduct("Coca-Cola"),
    { content: "2 wait", trigger: ".submit-order:contains(Order) .till-waiting:contains(/^2$/)" },
    look("Table order, to send", ".product-screen .submit-order"),
    { content: "Order", trigger: ".submit-order", run: "click" },
    FloorScreen.clickTable("2"),
    { content: "nothing waits", trigger: ".leftpane:not(:has(.submit-order, .has-change)) .orderline:contains(Coca-Cola)" },
];

const closeRegister = (cash) => [
    Chrome.clickMenuOption("Close Register"),
    ProductScreen.closeWithCashAmount(cash),
    look("Close register", `${DIALOG} .close-pos-popup`),
    Dialog.confirm("Close Register", ".btn-primary", true),
    { content: "the till is locked again", trigger: ".screen-login", timeout: 30000 },
];

registry.category("web_tour.tours").add("tecbase_till_shop", {
    steps: () =>
        [
            look("Lock screen", ".screen-login .open-register-btn"),
            { content: "the app's name is not Odoo's", trigger: "body", run: () => { const names = [...window.owl.App.apps].map((app) => app.name); if (!names.includes("TecBase Point of Sale") || names.some((name) => /odoo/i.test(name))) { throw new Error(`apps: ${names}`); } } },
            Chrome.startPoS(),
            look("Open register", `${DIALOG} .cash-input-sub-section`),
            ProductScreen.enterOpeningAmount("100"),
            look("Register with no order", ".product-screen article.product"),
            onDesktop(products),
            onDesktop(order),
            ProductScreen.clickDisplayedProduct("Desk Pad"),
            onPhone({ content: "1 item in the bar", trigger: ".review-button:contains(/1 item\\b/):contains(1.98)" }),
            ProductScreen.clickDisplayedProduct("Configurable Chair"),
            look("Product options", `${DIALOG} .attribute-name-cell, ${DIALOG} [class*='attribute']`),
            Dialog.confirm(),
            onPhone({ content: "2 items in the bar", trigger: ".review-button:contains(2 items):contains(Review order)" }),
            look("Register", ".product-screen article.product"),
            onDesktop(topBar),
            messages,
            ProductScreen.clickPartnerButton(),
            look("Customer list", `${DIALOG} .partner-list`),
            ProductScreen.clickCustomer("Partner Test 1"),
            inLeftSide([
                look("Order", ".product-screen .orderline"),
                // A phone's order has no chosen line, and the note would go to the order.
                ProductScreen.clickLine("Configurable Chair").map(onPhone),
                ProductScreen.clickInternalNoteButton("Note"),
                look("Note", `${DIALOG} textarea`),
                TextInputPopup.inputText("Keep for pickup"),
                Dialog.confirm(),
                look("Order with a note", ".product-screen .orderline:contains(Keep for pickup)"),
            ]),
            ProductScreen.clickPayButton(),
            payTwoMethods,
            ProductScreen.isShown(),
            Chrome.clickOrders(),
            look("Orders", ".ticket-screen"),
            { content: "open the orders filter", trigger: ".pos-search-bar .filter", run: "click" },
            look("Orders, the filter", ".pos-search-bar .filter ul li:contains(Ongoing)"),
            { content: "close it", trigger: ".pos-search-bar .filter", run: "click" },
            TicketScreen.selectFilter("Paid"),
            TicketScreen.selectOrder("001"),
            look("Orders, a paid order", ".ticket-screen .order-row.highlight, .ticket-screen .order-row"),
            Chrome.clickMenuButton(),
            look("Menu", `${DIALOG} .o_pos_burger_menu_buttons`),
            {
                // Run 8b T-15 (D10): the till's menu is a dialog of actions and buttons, with no tick: no item of a list is chosen there, and
                // the one choice (Appearance) shows by its filled button.
                content: "the menu shows no tick",
                trigger: `${DIALOG} .o_pos_burger_menu_buttons`,
                run() {
                    const menu = document.querySelector(DIALOG);
                    const items = [...menu.querySelectorAll(".dropdown-item, .selected, .active, [aria-current]")]; // where the menus' tick goes
                    const marks = [...menu.querySelectorAll("[aria-checked=true]")].filter((el) => !el.matches(".btn-primary") || ["::before", "::after"].some((part) => !["none", "normal"].includes(getComputedStyle(el, part).content)));
                    if (items.length || marks.length) {
                        throw new Error(`the till's menu has a tick to measure: ${[...items, ...marks].map((el) => el.innerText.trim())}`);
                    }
                },
            },
            Chrome.clickMenuDialogOption("Cash In/Out"),
            look("Cash in or out", `${DIALOG} .cash-reason`),
            Dialog.discard(),
            closeRegister("111.98"),
        ].flat(Infinity),
});

registry.category("web_tour.tours").add("tecbase_till_restaurant", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            look("Floor plan", ".floor-screen .o_fp_table"),
            FloorScreen.clickTable("2"),
            ProductScreen.clickDisplayedProduct("Bruschetta"),
            ProductScreen.clickDisplayedProduct("Wholemeal loaf"),
            look("Table order, the menu", ".product-screen article.product"),
            ProductScreen.clickPartnerButton(),
            ProductScreen.clickCustomer("Partner Test 1"),
            onPhone(ProductScreen.clickReview()),
            look("Table order", ".product-screen:has(.orderline) .till-order-head:contains(Partner Test 1)"),
            onDesktop(sendOrder),
            ProductScreen.clickControlButton("Split"),
            SplitBillScreen.clickOrderline("Bruschetta"),
            look("Split", ".splitbill-screen"),
            SplitBillScreen.clickButton("Split"),
            // Each part is paid, so the session can close; after the first, "next" opens the rest of the order again.
            payTable,
            payByCard(),
            ProductScreen.isShown(),
            payTable,
            payByCard(),
            FloorScreen.isShown(),
            closeRegister("0"),
        ].flat(Infinity),
});

// The customer display beside a sale: the menu's "This device" opens it, here in a frame under the till.
registry.category("web_tour.tours").add("tecbase_till_display", {
    steps: () =>
        [
            Chrome.startPoS(),
            ProductScreen.enterOpeningAmount("100"),
            ProductScreen.clickDisplayedProduct("Desk Pad"),
            {
                content: "window.open shows the display in a frame",
                trigger: ".product-screen",
                run: () => {
                    window.open = (url) => {
                        const frame = document.createElement("iframe");
                        frame.className = "test-display";
                        frame.src = url;
                        frame.style = "position: fixed; inset: 0; width: 100%; height: 100%; z-index: -1";
                        document.body.append(frame);
                    };
                },
            },
            Chrome.clickMenuOption("Customer Display"),
            { content: "open it here", trigger: `${DIALOG} .btn-primary:contains(This device)`, run: "click" },
            lookDisplay("Welcome", "h1:contains(Welcome)"),
            ProductScreen.clickDisplayedProduct("Desk Pad"),
            ProductScreen.clickInternalNoteButton("Note"),
            TextInputPopup.inputText("Keep for pickup"),
            Dialog.confirm(),
            lookDisplay("an order", ".o_customer_display_orderline:contains(Keep for pickup)"),
            ProductScreen.clickPayButton(),
            PaymentScreen.clickPaymentMethod("Bank"),
            lookDisplay("a payment", ".o_customer_display_payment_line"),
            PaymentScreen.clickValidate(),
            FeedbackScreen.isShown(),
            lookDisplay("after the payment", ".feedback-summary .amount"),
            FeedbackScreen.clickNextOrder(),
            closeRegister("100"),
        ].flat(Infinity),
});

// A cashier with the few rights of Odoo's "restrictive" role cannot cancel an order.
registry.category("web_tour.tours").add("tecbase_till_no_discard", {
    steps: () =>
        [
            { content: "open the register", trigger: ".screen-login .open-register-btn", run: "click" },
            { content: "choose the cashier", trigger: ".login-overlay .select-cashier", run: "click" },
            { content: "the manager", trigger: ".cashier-selection-item:contains(Mitchell Admin)", run: "click" },
            Dialog.confirm("Open Register"),
            ProductScreen.clickDisplayedProduct("Desk Pad"),
            { content: "the manager can discard", trigger: ".till-discard:enabled" },
            { content: "change the cashier", trigger: ".cashier-name", run: "click" },
            { content: "the cashier", trigger: ".cashier-selection-item:contains(Test Employee 4)", run: "click" },
            { content: "no Discard", trigger: ".cashier-name:contains(Test Employee 4)" },
            { content: "no Discard", trigger: ".product-screen:not(:has(.till-discard)) .orderline:contains(Desk Pad)" },
        ].flat(Infinity),
});
