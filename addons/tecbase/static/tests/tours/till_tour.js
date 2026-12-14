import * as Dialog from "@point_of_sale/../tests/generic_helpers/dialog_util";
import * as TextInputPopup from "@point_of_sale/../tests/generic_helpers/text_input_popup_util";
import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import { inLeftSide } from "@point_of_sale/../tests/pos/tours/utils/common";
import * as FeedbackScreen from "@point_of_sale/../tests/pos/tours/utils/feedback_screen_util";
import * as PartnerList from "@point_of_sale/../tests/pos/tours/utils/partner_list_util";
import * as PaymentScreen from "@point_of_sale/../tests/pos/tours/utils/payment_screen_util";
import * as ProductScreen from "@point_of_sale/../tests/pos/tours/utils/product_screen_util";
import * as TicketScreen from "@point_of_sale/../tests/pos/tours/utils/ticket_screen_util";
import * as FloorScreen from "@pos_restaurant/../tests/tours/utils/floor_screen_util";
import * as SplitBillScreen from "@pos_restaurant/../tests/tours/utils/split_bill_screen_util";
import { registry } from "@web/core/registry";
import { contrastFailures } from "@tecbase/../tests/contrast";

// The till tours (run 7, D4): a sale in a shop and a table order in a restaurant, with Odoo's own tour helpers. On each
// screen: no error dialog and no visible text under the contrast bar, at the width and in the mode of the test.

/** The checks on the till screen that shows `trigger`. */
const look = (screen, trigger) => ({
    content: `the till's ${screen} is readable`,
    trigger,
    timeout: 20000,
    async run() {
        const dark = document.querySelector("[href*='assets_prod_dark'], [src*='assets_prod_dark']");
        const where = `${screen} at ${window.innerWidth}x${window.innerHeight} in ${dark ? "Dark" : "Light"}`;
        // Let the screen finish its first paint and its fades (the lock screen's takes 2.5 s); an endless animation has no end to wait for.
        await new Promise((resolve) => requestAnimationFrame(() => setTimeout(resolve, 300)));
        const fades = document.getAnimations().filter((a) => a.effect.getComputedTiming().endTime !== Infinity);
        await Promise.allSettled(fades.map((a) => a.finished));
        const dialog = document.querySelector(".o_error_dialog")?.innerText.slice(0, 300);
        if (dialog) {
            throw new Error(`${where}: an error dialog: ${dialog}`);
        }
        const failures = contrastFailures(document.body);
        if (failures.length) {
            throw new Error(`${where}: ${failures.length} texts under the contrast bar:\n${failures.slice(0, 20).join("\n")}`);
        }
    },
});
const DIALOG = ".modal:not(.o_inactive_modal)";
const onPhone = (step) => ({ ...step, isActive: ["mobile"] });
/** Opens the payment of a table's order: on a phone its Pay button can be in the order only, behind "Cart". */
const payTable = [
    onPhone({ trigger: ".product-screen", run: () => document.querySelector(".product-screen .review-button")?.click() }),
    { content: "pay the table", trigger: ".product-screen .actionpad .pay-order-button", run: "click" },
];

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
            Chrome.startPoS(),
            look("Open register", `${DIALOG} .cash-input-sub-section`),
            ProductScreen.enterOpeningAmount("100"),
            look("Register with no order", ".product-screen article.product"),
            ProductScreen.clickDisplayedProduct("Desk Pad"),
            ProductScreen.clickDisplayedProduct("Configurable Chair"),
            look("Product options", `${DIALOG} .attribute-name-cell, ${DIALOG} [class*='attribute']`),
            Dialog.confirm(),
            look("Register", ".product-screen article.product"),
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
            payByCard(),
            ProductScreen.isShown(),
            Chrome.clickOrders(),
            look("Orders", ".ticket-screen"),
            TicketScreen.selectFilter("Paid"),
            TicketScreen.selectOrder("001"),
            look("Orders, a paid order", ".ticket-screen .order-row.highlight, .ticket-screen .order-row"),
            Chrome.clickMenuButton(),
            look("Menu", `${DIALOG} .o_pos_burger_menu_buttons`),
            Chrome.clickMenuDialogOption("Cash In/Out"),
            look("Cash in or out", `${DIALOG} .cash-reason`),
            Dialog.discard(),
            closeRegister("100"),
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
            onPhone(ProductScreen.clickReview()),
            look("Table order", ".product-screen .orderline"),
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
