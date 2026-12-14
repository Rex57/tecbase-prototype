// The size check of the till tours (run 7, D3): the prototype's sizes, corners and colours per screen, 1 px tolerance.
// Each line: what it is, its selector, its values (pos.css of the prototype, light and dark of styles.css and theme.css).

const CARD = { light: "#ffffff", dark: "#172130" };
const TINT = { light: "#edf2f9", dark: "#1c2d47" };
const ON_TINT = { light: "#205ad2", dark: "#91b6ff" };
const PRIMARY = { light: "#205ad2", dark: "#205ad2" };
const WHITE = { light: "#ffffff", dark: "#ffffff" };
const ROUND = "round"; // the corner is at least half the height

const BAR = [
    ["the top bar", ".pos-topheader", { minHeight: 56, background: CARD }], // pos.css:29
    ["a tab", ".navbar-menu .btn:not(.active)", { height: 38, radius: 8, font: 13 }], // :36
    ["the current tab", ".navbar-menu .btn.active", { height: 38, radius: 8, background: TINT, color: ON_TINT }], // :38-39
    ["the cashier's initials", ".till-initials", { height: 30, width: 30, radius: ROUND, background: TINT, color: ON_TINT }], // :58-59
];
const CHIP = ["the current order's chip", ".floating-order-container .btn.active", { height: 34, radius: 8, background: PRIMARY, color: WHITE }]; // :43-45
const DIALOG = [["the dialog", ".modal:not(.o_inactive_modal) .modal-content", { radius: 16, background: CARD }]]; // :308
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
    ["a key", ".numpad-button", { height: 46, radius: 9, font: 17 }], // :95
    ["the pad", ".subpads .numpad", { height: 202, gap: 6 }], // :94, four keys and three gaps
    ["the column beside the pad", ".subpads .actionpad", { height: 202, width: 108 }], // :100
];
const PAYMENT = ["Payment", ".actionpad .pay-order-button", { height: 202, width: 108, radius: 10, font: 15, background: PRIMARY, color: WHITE }]; // :103

/** The tours' screens at 1440x900. */
export const DESKTOP = {
    "Open register": DIALOG,
    Register: [...BAR, CHIP, ...PRODUCTS, ...ORDER, PAYMENT],
    "Table order, to send": [ // pos.css:99-103: a third and two thirds of the pad's height, 6 px between them
        ["Order", ".actionpad .submit-order", { height: 65, width: 108, radius: 10, font: 13 }],
        ["Payment under Order", ".actionpad .pay-order-button", { height: 131, width: 108, radius: 10, font: 15 }],
    ],
    "Customer list": DIALOG,
    Note: DIALOG,
    Orders: BAR,
    Menu: [["the menu", ".modal:not(.o_inactive_modal) .modal-content", { width: 300, top: 60, radius: 12, background: CARD }]], // :60
    "Cash in or out": DIALOG,
    "Close register": DIALOG,
    "Table order, the menu": [...BAR, ...PRODUCTS, ...ORDER],
};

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
            height: box.height, minHeight: box.height, width: box.width, top: box.top, radius, font: parseFloat(style.fontSize), gap: parseFloat(style.columnGap),
            background: hex(style.backgroundColor), color: hex(style.color),
        };
        for (const [key, value] of Object.entries(wanted)) {
            const is = shown[key];
            const right = value === ROUND ? is >= box.height / 2 - 1 : value[mode] ? is === value[mode]
                : key === "minHeight" ? is >= value : Math.abs(is - value) <= (key === "font" ? 0.1 : 1);
            if (!right) {
                failures.push(`${name}: ${key} is ${is}, the prototype has ${value[mode] || value}`);
            }
        }
    }
    return failures;
}
