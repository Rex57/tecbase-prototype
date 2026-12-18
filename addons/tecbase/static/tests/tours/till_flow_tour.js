import * as Dialog from "@point_of_sale/../tests/generic_helpers/dialog_util";
import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import * as FeedbackScreen from "@point_of_sale/../tests/pos/tours/utils/feedback_screen_util";
import * as PaymentScreen from "@point_of_sale/../tests/pos/tours/utils/payment_screen_util";
import * as ProductScreen from "@point_of_sale/../tests/pos/tours/utils/product_screen_util";
import { registry } from "@web/core/registry";

// A day at the Shop till as a cashier (run 9 D5, KEEP-3): open with 100 in the drawer, sell two products, take cash, close with
// the drawer counted (100 + Desk Pad 1.98 + Whiteboard Pen 3.20: 1.20 and its attribute's 2.00 in Odoo's test data), then the Session Report of that session (tests/test_till.py TestTillFlow).
registry.category("web_tour.tours").add("tecbase_till_flow", {
    steps: () =>
        [
            Chrome.startPoS(),
            ProductScreen.enterOpeningAmount("100"),
            ProductScreen.clickDisplayedProduct("Desk Pad"),
            ProductScreen.clickDisplayedProduct("Whiteboard Pen"),
            ProductScreen.clickPayButton(),
            PaymentScreen.clickPaymentMethod("Cash"),
            PaymentScreen.clickValidate(),
            FeedbackScreen.isShown(),
            FeedbackScreen.clickNextOrder(),
            Chrome.clickMenuOption("Close Register"),
            ProductScreen.closeWithCashAmount("105.18"),
            Dialog.confirm("Close Register", ".btn-primary", true),
            { content: "the till is locked again", trigger: ".screen-login", timeout: 30000 },
        ].flat(),
});

registry.category("web_tour.tours").add("tecbase_till_flow_report", {
    steps: () => [
        { content: "the Session Report of the Shop's closed session", trigger: ".o_tecbase_panel:contains(Payments) th:contains(Shop)" },
        { content: "its Total: the order's 5.18", trigger: ".o_tecbase_panel tr.o_tecbase_total:contains(5.18)" },
    ],
});
