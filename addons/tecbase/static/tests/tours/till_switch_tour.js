import { cookie } from "@web/core/browser/cookie";
import { registry } from "@web/core/registry";

// The Light/Dark switch in the till's menu (run 7, T-5). No import of Odoo's till helpers: the tour goes on in the web
// client, which does not have the till's code.

const DARK_TEXT = "rgb(231, 237, 246)";
const inMode = (mode, where, trigger) => ({
    content: `${where} is in ${mode}`,
    trigger,
    timeout: 60000,
    run() {
        const shown = getComputedStyle(document.body).color === DARK_TEXT ? "dark" : "light";
        if (shown !== mode) {
            throw new Error(`${where} is in ${shown}, not in ${mode}; cookies: ${document.cookie.match(/\w*color_scheme=\w+/g)}`);
        }
    },
});
/** The computer changes its mode; the till has had time to save the order, as when a person does it. */
const computerGoes = (dark) => ({
    content: `the computer goes ${dark ? "dark" : "light"}`,
    trigger: ".product-screen",
    async run() {
        await new Promise((resolve) => setTimeout(resolve, 2000));
        window.__setDark(dark);
    },
    expectUnloadPage: true,
});
const unlock = { content: "unlock the till", trigger: ".screen-login .open-register-btn", timeout: 60000, run: "click" };
const product = (name) => ({ content: name, trigger: `article.product:contains(${name})`, run: "click" });
const openTill = [
    unlock,
    { content: "open the register", trigger: ".modal .modal-footer .btn-primary:contains(Open Register)", run: "click" },
    { trigger: "body:not(:has(.modal))" },
    product("Desk Pad"),
    product("Whiteboard Pen"),
    {
        content: "two lines",
        trigger: ".product-screen .orderline:count(2)",
        run: () => sessionStorage.setItem("tecbase_order", window.posmodel.getOrder().uuid),
    },
];
/** The menu's switch; the till loads again. */
const choose = (label) => [
    { content: "the menu", trigger: ".pos-rightheader button:has([data-icon=menu])", run: "click" },
    { content: label, trigger: `.o_pos_burger_menu_buttons .o_tecbase_appearance button:contains(${label})`, run: "click", expectUnloadPage: true },
];
const bothLines = [
    { content: "the first line", trigger: ".product-screen .orderline:contains(Desk Pad)", timeout: 60000 },
    { content: "the second line", trigger: ".product-screen .orderline:contains(Whiteboard Pen)" },
    {
        content: "no other line, and the same order",
        trigger: ".product-screen .orderline:count(2)",
        run() {
            if (window.posmodel.getOrder().uuid !== sessionStorage.getItem("tecbase_order")) {
                throw new Error("another order is open");
            }
        },
    },
];

registry.category("web_tour.tours").add("tecbase_till_switch", {
    steps: () => [
        ...openTill,
        {
            content: "keep the till's address",
            trigger: ".product-screen",
            run: () => sessionStorage.setItem("tecbase_till", location.pathname.match(/\/pos\/ui\/\d+/)[0]),
        },
        ...choose("Dark"),
        ...bothLines,
        inMode("dark", "the till", ".product-screen"),
        { content: "the back arrow", trigger: ".till-back", run: "click", expectUnloadPage: true },
        inMode("dark", "the web client", ".o_web_client .o_action_manager .o_view_controller"),
        {
            content: "back to the till",
            trigger: ".o_web_client",
            run: () => location.assign(sessionStorage.getItem("tecbase_till")),
            expectUnloadPage: true,
        },
        unlock,
        ...bothLines,
        inMode("dark", "the till", ".product-screen"),
        ...choose("Light"),
        ...bothLines,
        inMode("light", "the till", ".product-screen"),
    ],
});

// The browser refuses the Appearance cookies (the test's script) and counts the till's loads.
const loads = (count) => ({
    content: `${count} loads of the till`,
    trigger: ".product-screen .orderline:count(2)",
    timeout: 60000,
    async run() {
        await new Promise((resolve) => setTimeout(resolve, 3000)); // time for a loop to show
        if (Number(sessionStorage.getItem("tecbase_loads")) !== count || cookie.get("pos_color_scheme")) {
            throw new Error(`${sessionStorage.getItem("tecbase_loads")} loads, not ${count}; cookie ${cookie.get("pos_color_scheme")}`);
        }
    },
});
registry.category("web_tour.tours").add("tecbase_till_refused_cookie", {
    steps: () => [...openTill, loads(1), ...choose("Dark"), loads(2), inMode("light", "the till", ".product-screen")],
});

// With System the till follows the computer's mode at once; Light stays Light. The test's script fakes the computer's mode
// (window.__setDark) and keeps it over a reload.
registry.category("web_tour.tours").add("tecbase_till_follows_system", {
    steps: () => [
        ...openTill,
        inMode("light", "the till", ".product-screen"),
        computerGoes(true),
        ...bothLines,
        inMode("dark", "the till", ".product-screen"),
        computerGoes(false),
        ...bothLines,
        inMode("light", "the till", ".product-screen"),
        ...choose("Light"),
        ...bothLines,
        {
            content: "the computer goes dark: the till stays light, with no load",
            trigger: ".product-screen",
            async run() {
                const loads = sessionStorage.getItem("tecbase_loads");
                window.__setDark(true);
                await new Promise((resolve) => setTimeout(resolve, 3000));
                if (sessionStorage.getItem("tecbase_loads") !== loads || getComputedStyle(document.body).color === DARK_TEXT) {
                    throw new Error("the Light till changed with the computer");
                }
            },
        },
    ],
});
