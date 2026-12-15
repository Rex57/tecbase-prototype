// The size check of the till tours (run 7, D3): the prototype's sizes, corners and colours per screen, 1 px tolerance.
// Each line: what it is, its selector, its values (pos.css of the prototype, light and dark of styles.css and theme.css).

const CARD = { light: "#ffffff", dark: "#172130" };
const TINT = { light: "#edf2f9", dark: "#1c2d47" };
const ON_TINT = { light: "#205ad2", dark: "#91b6ff" };
const PRIMARY = { light: "#205ad2", dark: "#205ad2" };
const WHITE = { light: "#ffffff", dark: "#ffffff" };
const OK = { light: "#067647", dark: "#6ce9a6" };
const OK_TINT = { light: "#daeae3", dark: "#243f42" }; // 15% of it on the card
const ROUND = "round"; // the corner is at least half the height

const TOP = ["the top bar", ".pos-topheader", { height: 56, background: CARD }]; // pos.css:29
const BAR = [
    ["the back arrow", ".till-back", { border: 0 }],
    TOP,
    ["a tab", ".navbar-menu .btn:not(.active)", { height: 38, radius: 8, font: 13 }], // :36
    ["the current tab", ".navbar-menu .btn.active", { height: 38, radius: 8, background: TINT, color: ON_TINT }], // :38-39
    ["the cashier's initials", ".till-initials", { height: 30, width: 30, radius: ROUND, background: TINT, color: ON_TINT }], // :58-59
];
const CHIP = ["the current order's chip", ".floating-order-container .btn.active", { height: 34, radius: 8, background: PRIMARY, color: WHITE }]; // :43-45
const DIALOG = [["the dialog", ".modal:not(.o_inactive_modal) .modal-content", { radius: 16, background: CARD }]]; // :308
const FOOT = ["the dialog's button", ".modal:not(.o_inactive_modal) .modal-footer .btn", { height: 38, radius: 8, font: 13 }];
const DISCARD = ["Discard", ".modal:not(.o_inactive_modal) .modal-footer .btn-secondary", { background: CARD }]; // styles.css:62
const LAST = { toFooter: 16 }; // a dialog's last content and the line of its footer, :313
const wide = (width) => [["the dialog", ".modal:not(.o_inactive_modal) .modal-content", { width, radius: 16, background: CARD }], FOOT]; // :308-309
const OPTION = ["an option", ".product-configurator-popup .form-check, .product-configurator-popup label.btn", { minHeight: 58, radius: 10, font: 14 }]; // :319
const READY_TEXT = ["a note's ready text", ".modal .toggle-button", { height: 30, radius: ROUND, font: 12.5 }]; // :323
const SWITCH = ["Cash In", ".modal .input-type", { height: 40, radius: 8 }]; // :221
const CUSTOMER = ["a customer", ".partner-list .partner-info", { font: 13 }];
const NUMBER = ["the order's number", ".till-order-head strong", { cut: "no" }]; // a long customer name is cut, not the number
const ORDERS = [
    ["the list of orders", ".ticket-screen .orders", { radius: 12, background: CARD }], // :281
    ["the search field", ".pos-search-bar .input-group", { height: 40, radius: 10 }],
];
const FLOORS = [
    ["a floor", ".button-floor:not(.active)", { height: 34, radius: ROUND, font: 13, background: CARD }], // :117
    ["the chosen floor", ".button-floor.active", { height: 34, radius: ROUND, background: PRIMARY, color: WHITE }],
];
const LOCK = ["the card", ".open-register-btn", { radius: 16, background: CARD, font: 16 }]; // :297
const LOCK_ICON = ["the card's icon", ".open-register-btn .oi", { height: 56, width: 56, font: 26 }]; // :299
const SPLIT = [
    ["Payment", ".pay-split-order", { height: 56, radius: 12, font: 16, background: PRIMARY, color: WHITE }], // :159
    ["Transfer", ".transfer-split-order", { height: 48, radius: 10, font: 14 }],
    ["the part's amount", ".order-info .subtotal", { font: 34 }], // :143
];
const PRODUCTS = [
    ["the search field", ".till-search .input-container", { height: 40, radius: 10, font: 14, background: CARD }], // :112
    ["a category", ".category-button[aria-pressed=false]", { height: 34, radius: ROUND, font: 13, background: CARD }], // :117
    ["the current category", ".category-button[aria-pressed=true]", { height: 34, radius: ROUND, background: PRIMARY, color: WHITE }], // :119
    ["a product's card", "article.product", { radius: 12, background: CARD }], // :122
    ["a product's initials", ".till-art", { radius: 8, font: 20 }], // :125
    ["a product's name", "article.product .product-name", { font: 13 }], // :127
    ["a product's price", "article.product .till-price", { font: 12.5 }], // :128
];
const ORDER = [
    ["the order side", ".product-screen .leftpane", { width: 400, background: CARD }], // :66
    ["an action button", ".control-buttons .set-partner", { height: 50, radius: 9, font: 11.5 }], // :88
    ["Discard", ".till-discard", { height: 50, radius: 9 }],
    ["the total", ".order-summary .total", { font: 21 }], // :83
    ["a line", ".orderline > div:last-child", { roomTop: 10, roomLeft: 14 }], // :73
    ["a line's name", ".orderline .product-name > .text-wrap", { font: 14 }], // :76
    ["a line's quantity", ".orderline .qty", { font: 12.5 }], // :79
    ["a line's unit price", ".orderline .price-per-unit", { font: 12.5 }],
    ["a key", ".numpad-button", { height: 46, radius: 9, font: 17 }], // :95
    ["the pad", ".subpads .numpad", { height: 202, gap: 6 }], // :94, four keys and three gaps
    ["the column beside the pad", ".subpads .actionpad", { height: 202, width: 108 }], // :100
];
const PAYMENT = ["Payment", ".actionpad .pay-order-button", { height: 202, width: 108, radius: 10, font: 15, background: PRIMARY, color: WHITE }]; // :103

const PAY = [
    ["Back to order", ".payment-screen .back-button", { height: 32, radius: 8, font: 12.5 }], // :13
    ["a method", ".paymentmethods .paymentmethod", { height: 52, radius: 10, font: 14 }], // :138
    ["Validate", ".validation-button.next", { height: 56, radius: 12, font: 16, background: PRIMARY, color: WHITE }], // :159
];
const DUE = ["the amount due", ".till-due .total", { font: 34 }]; // :143
const PAY_LINE = [
    ["the rest or the change", ".till-due .amount", { font: 34 }],
    ["the chosen payment", ".paymentline.selected", { height: 48, radius: 10, background: TINT }], // :154-155, with its border
];
const PAY_CARDS = [ // :134-135, with the 14 px between them
    ["the methods", ".till-methods", { width: 240, radius: 14, background: CARD }],
    ["the sums", ".till-sum", { left: 268, width: 1440 - 2 * 14 - 2 * 14 - 240 - 300, radius: 14, background: CARD }],
    ["the pad's card", ".till-pay-pad", { width: 300, radius: 14, background: CARD }],
    ["a key", ".till-pay-pad .numpad-button", { height: 58, radius: 9, font: 17 }], // :163
];
const PHONE_KEY = ["a key", ".till-pay-pad .numpad-button", { height: 48, radius: 9 }]; // :383
const DONE = [
    ["the top bar", ".pos-topheader", { top: 0, background: CARD }],
    ["the receipt's card", ".feedback-screen", { radius: 14, background: CARD }], // :167
    ["the mark", ".feedback-screen .checkmark-wrapper", { height: 64, width: 64 }], // :169
    ["the mark's circle", ".feedback-screen .filled-circle", { fill: OK_TINT }],
    ["the circle that uncovers it", ".feedback-screen .white-circle", { fill: CARD }],
    ["the mark's check", ".feedback-screen .check", { stroke: OK }],
    ["Back", ".feedback-screen .edit-order-payment", { background: CARD }], // styles.css:62
    ["Paid", ".feedback-screen .amount-paid", { font: 28 }], // :168
    ["the amount", ".feedback-screen .amount", { font: 28 }],
    ["the change", ".till-change strong", { font: 22 }], // :175
];

/** The tours' screens at 1440x900. */
export const DESKTOP = {
    "Lock screen": [["the card", LOCK[1], { ...LOCK[2], width: 420 }], LOCK_ICON],
    "Open register": wide(520),
    "Product options": [...wide(520), OPTION],
    Register: [...BAR, CHIP, ...PRODUCTS, ...ORDER, PAYMENT],
    "Table order, to send": [ // pos.css:99-103: a third and two thirds of the pad's height, 6 px between them
        ["Order", ".actionpad .submit-order", { height: 65, width: 108, radius: 10, font: 13 }],
        ["Payment under Order", ".actionpad .pay-order-button", { height: 131, width: 108, radius: 10, font: 15 }],
    ],
    "Order with a note": [NUMBER],
    "Table order": [NUMBER],
    Payment: [TOP, ...PAY, ...PAY_CARDS, DUE],
    Tip: [["the pad", ".modal .numpad", LAST]],
    "Payment, two methods": [...PAY, ...PAY_CARDS, ...PAY_LINE],
    Receipt: [TOP],
    "Receipt with change": [TOP, ...DONE],
    "Customer list": [...DIALOG, FOOT, CUSTOMER],
    Note: [...wide(520), DISCARD, ["the text", ".modal textarea", LAST], READY_TEXT],
    Orders: [...BAR, ...ORDERS, ["the order side", ".ticket-screen .leftpane", { width: 400, background: CARD }]],
    "Orders, a paid order": [["an order's cell", ".orders td", { roomTop: 11, roomLeft: 12, font: 13 }], ["a key of the refund", ".ticket-screen .numpad-button", { height: 46, radius: 9, font: 17 }]], // :284, :95
    Menu: [["the menu", ".modal:not(.o_inactive_modal) .modal-content", { width: 300, top: 60, radius: 12, background: CARD }]], // :60
    "Cash in or out": [...wide(420), DISCARD, ["the reason", ".modal .cash-reason", LAST], SWITCH], // :309
    "Close register": [...wide(520), ["a method's tile", ".payment-methods-overview > div", { roomTop: 10, roomLeft: 12, radius: 10 }]], // :347
    "Floor plan": [...BAR, ...FLOORS],
    Split: SPLIT,
    "Table order, the menu": [...BAR, ...PRODUCTS, ...ORDER],
};

/** The tours' screens at 390x844 (pos.css:363-388). */
export const PHONE = {
    Register: [
        ["a tab", ".navbar-menu .btn", { left: 8, height: 38, radius: 8 }], // :365
        CHIP, // :367
        ["the products", ".product-list:not(.category-list)", { columns: 2 }], // :376
        ["the categories, under the top bar", ".category-list", { roomTop: 12 }],
        ["the bar", ".review-button", { left: 10, bottom: 10, height: 54, radius: 12, background: PRIMARY, color: WHITE }], // :379
        ["Pay beside it", ".pay-button", { bottom: 10, height: 54, radius: 12 }],
    ],
    "Lock screen": [["the card", LOCK[1], { ...LOCK[2], left: 24, right: 24 }], LOCK_ICON],
    "Open register": [...DIALOG, FOOT],
    "Product options": [...DIALOG, FOOT, OPTION],
    "Customer list": [...DIALOG, FOOT],
    Note: [...DIALOG, FOOT, DISCARD, ["the text", ".modal textarea", LAST], READY_TEXT],
    Orders: ORDERS,
    "Cash in or out": [...DIALOG, FOOT, DISCARD, ["the reason", ".modal .cash-reason", LAST], SWITCH],
    "Close register": [...DIALOG, FOOT],
    "Floor plan": FLOORS,
    Split: SPLIT,
    Order: ORDER.filter(([name]) => name.startsWith("a line")),
    "Table order": [NUMBER],
    "Order with a note": [NUMBER, ["a key", ".product-screen .numpad-button", { height: 46, radius: 9, font: 17 }]], // :95, Odoo shows the pad for a chosen line
    Payment: [...PAY, ["the methods", ".till-methods", { left: 14, radius: 14 }], DUE, PHONE_KEY],
    Tip: [["the pad", ".modal .numpad", LAST]],
    "Payment, two methods": [...PAY, ...PAY_LINE, ["a long customer name", ".payment-screen .partner-name", { cut: "ellipsis" }], PHONE_KEY],
    "Receipt with change": DONE,
};

/** What can be moved sideways on a phone, but the rows of chips and pills and the floor plan. */
export function sidewaysFailures(root = document) {
    return [root.scrollingElement, ...root.body.querySelectorAll("*")]
        .filter((el) => el.scrollWidth > el.clientWidth + 1 && el.clientWidth && (el === root.scrollingElement || /auto|scroll/.test(getComputedStyle(el).overflowX)))
        .filter((el) => el.checkVisibility() && !el.closest(".category-list, .till-phone-orders, .floor-selector, .o_fp_canvas, .o_fp_container") && !el.querySelector(":scope > .o_fp_canvas"))
        .map((el) => `${el.tagName.toLowerCase()}.${[...el.classList].join(".")}: ${el.scrollWidth} px in ${el.clientWidth}`);
}

const hex = (css) => "#" + css.match(/\d+/g).slice(0, 3).map((n) => Number(n).toString(16).padStart(2, "0")).join("");

/** One line for each value of the screen that is not the prototype's; a missing element is a failure. */
export function sizeFailures(lines, mode, root = document) {
    const failures = [];
    for (const [name, selector, wanted] of lines) {
        const el = [...root.querySelectorAll(selector)].find((e) => e.checkVisibility());
        if (!el) {
            failures.push(`${name}: nothing shows at ${selector}`);
            continue;
        }
        const box = el.getBoundingClientRect();
        const style = getComputedStyle(el);
        const radius = parseFloat(style.borderTopLeftRadius) * (style.borderTopLeftRadius.endsWith("%") ? box.height / 100 : 1);
        const shown = {
            height: box.height, minHeight: box.height, width: box.width, top: box.top, left: box.left, right: window.innerWidth - box.right, bottom: window.innerHeight - box.bottom, radius,
            border: /, 0\)$/.test(style.borderTopColor) ? 0 : parseFloat(style.borderTopWidth), font: parseFloat(style.fontSize), gap: parseFloat(style.columnGap),
            columns: style.gridTemplateColumns.split(" ").length, roomTop: parseFloat(style.paddingTop), roomLeft: parseFloat(style.paddingLeft),
            background: hex(style.backgroundColor), color: hex(style.color),
            fill: wanted.fill && hex(style.fill), stroke: wanted.stroke && hex(style.stroke),
            cut: el.clientWidth && el.scrollWidth <= el.clientWidth ? "no" : style.textOverflow, // an inline element has no width of its own
            toFooter: el.closest(".modal-content")?.querySelector(".modal-footer")?.getBoundingClientRect().top - box.bottom,
        };
        for (const [key, value] of Object.entries(wanted)) {
            const is = shown[key];
            const right = value === ROUND ? is >= box.height / 2 - 1 : value[mode] || typeof value === "string" ? is === (value[mode] || value)
                : key === "minHeight" ? is >= value : Math.abs(is - value) <= (["font", "border"].includes(key) ? 0.1 : 1);
            if (!right) {
                failures.push(`${name}: ${key} is ${is}, the prototype has ${value[mode] || value}`);
            }
        }
    }
    return failures;
}
