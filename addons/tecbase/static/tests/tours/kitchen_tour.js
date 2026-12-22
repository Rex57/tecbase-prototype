/* global posmodel */
import * as Dialog from "@point_of_sale/../tests/generic_helpers/dialog_util";
import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import * as ProductScreen from "@point_of_sale/../tests/pos/tours/utils/product_screen_util";
import * as FeedbackScreen from "@point_of_sale/../tests/pos/tours/utils/feedback_screen_util";
import * as PaymentScreen from "@point_of_sale/../tests/pos/tours/utils/payment_screen_util";
import * as FloorScreen from "@pos_restaurant/../tests/tours/utils/floor_screen_util";
import * as SplitBillScreen from "@pos_restaurant/../tests/tours/utils/split_bill_screen_util";
import { registry } from "@web/core/registry";
import { contrastFailures, hoverFailures } from "@tecbase/../tests/contrast";
import { animationsEnd } from "@tecbase/../tests/wait_content";

// The Kitchen Display with the till (v1.0.1): the till sends an order, the chef's board shows it.

registry.category("web_tour.tours").add("tecbase_kitchen_till", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            FloorScreen.clickTable("2"),
            ProductScreen.clickDisplayedProduct("Bruschetta"),
            ProductScreen.clickDisplayedProduct("Coca-Cola"),
            { content: "both wait", trigger: ".submit-order:contains(Order) .till-waiting:contains(/^2$/)" },
            { content: "Order", trigger: ".submit-order", run: "click" },
            FloorScreen.isShown(),
            Chrome.isSynced(),
        ].flat(Infinity),
});

const station = (name) => ({ content: name, trigger: `.tk-stations button:contains(/^${name}$/)`, run: "click" });
const chosen = (name) => ({ content: `${name} is chosen`, trigger: `.tk-stations:not(:has([aria-pressed=true]:not(:contains(${name})))) [aria-pressed=true]:contains(${name})` });
/** The dishes that show in To prepare, and no other. */
const dishes = (...names) => ({
    content: `${names} in To prepare`,
    trigger: `.tk-column.is-prepare:has(h2 b:contains(/^${names.length}$/))`,
    run() {
        const shown = [...this.anchor.querySelectorAll(".tk-ticket")].map((ticket) => ticket.querySelector("ul").innerText.replace(/\s+/g, " ").trim()).sort();
        if (JSON.stringify(shown) !== JSON.stringify(names)) {
            throw new Error(`the tickets show ${JSON.stringify(shown)}, not ${JSON.stringify(names)}`);
        }
    },
});

registry.category("web_tour.tours").add("tecbase_kitchen_stations", {
    steps: () => [
        { content: "the ticket", trigger: ".tk-column.is-prepare .tk-ticket header:contains(Table 2):contains(just now)" },
        chosen("All stations"),
        dishes("1× Bruschetta Kitchen", "1× Coca-Cola Bar"),
        station("Kitchen"),
        chosen("Kitchen"),
        dishes("1× Bruschetta"),
        station("Bar"),
        chosen("Bar"),
        dishes("1× Coca-Cola"),
        station("All stations"),
        dishes("1× Bruschetta Kitchen", "1× Coca-Cola Bar"),
    ],
});

/** The till's printer, which works or does not answer; `printed` gets the names on each ticket that it prints. */
const printed = [];
let printerWorks = true;
const printer = {
    content: "a printer",
    trigger: "body",
    run() {
        const generateIframe = posmodel.ticketPrinter.generateIframe;
        let names;
        Object.assign(posmodel.ticketPrinter, {
            generateIframe(template, ticket) {
                names = ticket.changes.data.map((line) => line.basic_name);
                return generateIframe.call(this, ...arguments);
            },
            async print() {
                if (printerWorks) {
                    printed.push(names);
                }
                return { successful: printerWorks, message: { body: "no answer" } };
            },
        });
    },
};
const setPrinter = (works) => ({ content: `the printer works: ${works}`, trigger: "body", run: () => { printerWorks = works; } });
const isPrinted = (...tickets) => ({
    content: `printed: ${JSON.stringify(tickets)}`,
    trigger: "body",
    async run() {
        for (let tries = 0; printed.length < tickets.length && tries < 50; tries++) {
            await new Promise((resolve) => setTimeout(resolve, 100));
        }
        if (JSON.stringify(printed) !== JSON.stringify(tickets)) {
            throw new Error(`printed: ${JSON.stringify(printed)}, not ${JSON.stringify(tickets)}`);
        }
    },
});
const does = (content, run) => ({ content, trigger: "body", run });
const openTable = [Chrome.startPoS(), Dialog.confirm("Open Register"), printer, FloorScreen.clickTable("2")];
const send = [{ content: "Order", trigger: ".submit-order", run: "click" }, FloorScreen.isShown(), Chrome.isSynced()];

/** A tour of the till, and the tour of the board after it, which shows `tickets` and no other, each of `table`. */
function addOrder(name, steps, tickets, table = "Table 2") {
    registry.category("web_tour.tours").add(name, { steps: () => [openTable, steps].flat(Infinity) });
    registry.category("web_tour.tours").add(`${name}_board`, {
        steps: () => [
            dishes(...tickets),
            { content: table, trigger: `.is-prepare:not(:has(.tk-ticket header:not(:contains(/${table}/))))` },
        ],
    });
}

addOrder(
    "tecbase_kitchen_no_print",
    [
        ProductScreen.clickDisplayedProduct("Bruschetta"),
        send,
        FloorScreen.orderCountSyncedInTableIs("2", "0"),
        isPrinted(),
        FloorScreen.clickTable("2"),
        { content: "nothing to print again", trigger: ".product-screen:has(.orderline:contains(Bruschetta)) .actionpad:has(button:contains(New)):not(:has(.reprint-btn))" },
    ],
    ["1× Bruschetta Kitchen"]
);
addOrder(
    "tecbase_kitchen_print",
    [
        ProductScreen.clickDisplayedProduct("Bruschetta"),
        ProductScreen.clickDisplayedProduct("Coca-Cola"),
        send,
        FloorScreen.orderCountSyncedInTableIs("2", "0"),
        isPrinted(["Coca-Cola"]),
    ],
    ["1× Bruschetta Kitchen", "1× Coca-Cola Bar"]
);
addOrder(
    "tecbase_kitchen_break_combo",
    [
        ProductScreen.clickDisplayedProduct("Lunch Set"),
        send,
        FloorScreen.clickTable("2"),
        ProductScreen.clickDisplayedProduct("Water"),
        ProductScreen.clickLine("Lunch Set"),
        ProductScreen.clickControlButton("Break Combo"),
        { content: "the combo is broken", trigger: ".product-screen .leftpane:not(:has(.orderline:contains(Lunch Set))) .orderline:contains(Coca-Cola)" },
        Chrome.clickPlanButton(),
        Chrome.isSynced(),
        FloorScreen.orderCountSyncedInTableIs("2", "1"),
    ],
    ["1× Bruschetta Kitchen", "1× Coca-Cola Bar"]
);

/** Order of a drink with a printer that does not answer, up to the "Printing failed" window. */
const failedPrint = [setPrinter(false), ProductScreen.clickDisplayedProduct("Coca-Cola"), { content: "Order", trigger: ".submit-order", run: "click" }];
const reprint = [
    failedPrint,
    Chrome.closePrintingWarning(),
    FloorScreen.isShown(),
    Chrome.isSynced(),
    FloorScreen.orderCountSyncedInTableIs("2", "0"),
    isPrinted(),
    setPrinter(true),
    FloorScreen.clickTable("2"),
    { content: "Reprint", trigger: ".reprint-btn", run: "click" },
    isPrinted(["Coca-Cola"]),
    FloorScreen.isShown(),
    Chrome.isSynced(),
];
addOrder("tecbase_kitchen_reprint", reprint, ["1× Coca-Cola Bar"]);
addOrder("tecbase_kitchen_reprint_no_station", reprint, []);
addOrder(
    "tecbase_kitchen_retry",
    [
        failedPrint,
        { content: "the window", trigger: ".modal:contains(Printing failed)" },
        setPrinter(true),
        { content: "Retry", trigger: ".modal .modal-footer button:contains(Retry)", run: "click" },
        isPrinted(["Coca-Cola"]),
        Chrome.isSynced(),
    ],
    ["1× Coca-Cola Bar"]
);

addOrder(
    "tecbase_kitchen_window",
    [
        failedPrint,
        { content: "the window", trigger: ".modal:contains(Printing failed)" },
        {
            content: "the order is on the server, with the window still open",
            trigger: ".modal:contains(Printing failed)",
            async run() {
                const isSent = () => posmodel.models["pos.prep.line"].getAll().some((line) => line.isSynced);
                for (let tries = 0; !isSent() && tries < 50; tries++) {
                    await new Promise((resolve) => setTimeout(resolve, 100));
                }
                if (!isSent() || !document.querySelector(".modal")) {
                    throw new Error(`sent: ${isSent()}, the window: ${Boolean(document.querySelector(".modal"))}`);
                }
            },
        },
    ],
    ["1× Coca-Cola Bar"]
);

addOrder(
    "tecbase_kitchen_courses",
    [
        { content: "a first course", trigger: ".course-btn", run: "click" },
        ProductScreen.clickDisplayedProduct("Bruschetta"),
        { content: "a second course", trigger: ".course-btn", run: "click" },
        ProductScreen.clickDisplayedProduct("Coca-Cola"),
        send,
    ],
    ["1× Bruschetta Kitchen", "1× Coca-Cola Bar"]
);
registry.category("web_tour.tours").add("tecbase_kitchen_fire", {
    steps: () =>
        [
            Chrome.startPoS(),
            FloorScreen.clickTable("2"),
            { content: "course 2", trigger: ".order-course-name:contains(Course 2)", run: "click" },
            { content: "Fire", trigger: ".actionpad .fire-btn:contains(Fire Course 2)", run: "click" },
            FloorScreen.isShown(),
            Chrome.isSynced(),
        ].flat(Infinity),
});

const payAfter = (...print) => [
    ProductScreen.clickPayButton(),
    PaymentScreen.clickPaymentMethod("Bank"),
    PaymentScreen.clickValidate(),
    ...print,
    FeedbackScreen.isShown(),
    FeedbackScreen.clickNextOrder(),
    FloorScreen.isShown(),
    Chrome.isSynced(),
];
const pay = payAfter(isPrinted(["Coca-Cola"]));
const twoDishes = [ProductScreen.clickDisplayedProduct("Bruschetta"), ProductScreen.clickDisplayedProduct("Coca-Cola")];
addOrder("tecbase_kitchen_pay", [twoDishes, pay], ["1× Bruschetta Kitchen", "1× Coca-Cola Bar"]);
addOrder("tecbase_kitchen_pay_no_printer", [twoDishes, payAfter(isPrinted())], ["1× Bruschetta Kitchen", "1× Coca-Cola Bar"]);
addOrder(
    "tecbase_kitchen_pay_dead_printer",
    [setPrinter(false), twoDishes, payAfter(Chrome.closePrintingWarning())],
    ["1× Bruschetta Kitchen", "1× Coca-Cola Bar"]
);
addOrder(
    "tecbase_kitchen_pay_later",
    [twoDishes, send, FloorScreen.clickTable("2"), pay],
    ["1× Bruschetta Kitchen", "1× Coca-Cola Bar"]
);
addOrder(
    "tecbase_kitchen_split",
    [
        ProductScreen.clickDisplayedProduct("Bruschetta"),
        ProductScreen.clickDisplayedProduct("Bruschetta"),
        send,
        FloorScreen.clickTable("2"),
        ProductScreen.clickControlButton("Split"),
        SplitBillScreen.clickOrderline("Bruschetta"),
        SplitBillScreen.clickButton("Split"),
        ProductScreen.isShown(),
        Chrome.clickPlanButton(),
        FloorScreen.isShown(),
        Chrome.isSynced(),
    ],
    ["1× Bruschetta Kitchen", "1× Bruschetta Kitchen"],
    "Table 2|2B" // Odoo's name of the new order
);
/** Table 2 with a sent dish goes to table 4 with a drink; `leave` is what the cashier does with that drink before. */
const merge = (...leave) => [
    ProductScreen.clickDisplayedProduct("Bruschetta"),
    send,
    FloorScreen.clickTable("4"),
    ProductScreen.clickDisplayedProduct("Coca-Cola"),
    leave,
    FloorScreen.clickTable("2"),
    ProductScreen.clickControlButton("Transfer"),
    FloorScreen.clickTable("4"),
    { content: "one order with both", trigger: ".product-screen .leftpane:has(.orderline:contains(Bruschetta)) .orderline:contains(Coca-Cola)" },
];
const leaveTable = [Chrome.clickPlanButton(), FloorScreen.isShown(), Chrome.isSynced()];
addOrder("tecbase_kitchen_merge", [merge(send), leaveTable], ["1× Bruschetta Kitchen", "1× Coca-Cola Bar"], "Table 4");
addOrder("tecbase_kitchen_merge_unsent", [merge(leaveTable), leaveTable], ["1× Bruschetta Kitchen"], "Table 4");
addOrder(
    "tecbase_kitchen_merge_offline_order",
    [
        ProductScreen.clickDisplayedProduct("Bruschetta"),
        send,
        does("the server does not get the order of table 4", () => {
            const syncAllOrders = posmodel.syncAllOrders;
            posmodel.syncAllOrders = () => {};
            window.connectAgain = () => { posmodel.syncAllOrders = syncAllOrders; };
        }),
        FloorScreen.clickTable("4"),
        ProductScreen.clickDisplayedProduct("Coca-Cola"),
        Chrome.clickPlanButton(),
        FloorScreen.clickTable("2"),
        does("the server answers again", () => {
            if (typeof posmodel.models["pos.order"].find((order) => order.table_id?.table_number === 4).id === "number") {
                throw new Error("the server has the order of table 4");
            }
            window.connectAgain();
        }),
        ProductScreen.clickControlButton("Transfer"),
        FloorScreen.clickTable("4"),
        { content: "one order with both", trigger: ".product-screen .leftpane:has(.orderline:contains(Bruschetta)) .orderline:contains(Coca-Cola)" },
        send,
    ],
    ["1× Bruschetta Kitchen", "1× Coca-Cola Bar"],
    "Table 4"
);

/** The texts of the tickets that do not show in full: outside their ticket, or a ticket outside its column. */
function cut() {
    const failures = [];
    for (const ticket of document.querySelectorAll(".tk-ticket")) {
        const column = ticket.closest(".tk-column");
        const outer = ticket.getBoundingClientRect();
        if (column.scrollWidth > column.clientWidth || ticket.scrollWidth > ticket.clientWidth || ticket.scrollHeight > ticket.clientHeight) {
            failures.push(`the ticket is ${ticket.scrollWidth}x${ticket.scrollHeight} in ${ticket.clientWidth}x${ticket.clientHeight}, the column ${column.scrollWidth} in ${column.clientWidth}`);
        }
        for (const el of ticket.querySelectorAll("*")) {
            const box = el.getBoundingClientRect();
            if (box.left < outer.left || box.right > outer.right || (el.clientWidth && el.scrollWidth > el.clientWidth + 1)) {
                failures.push(`${el.className || el.tagName} "${el.innerText.slice(0, 40)}": ${box.left}-${box.right} in ${outer.left}-${outer.right}`);
            }
        }
    }
    return failures;
}

const readable = {
    content: "the ticket shows in full, readable, in the mode of the test",
    trigger: ".tk-ticket",
    async run() {
        await animationsEnd();
        const mode = getComputedStyle(document.body).color === "rgb(231, 237, 246)" ? "dark" : "light"; // the dark text colour
        if (mode !== localStorage.getItem("tecbase.appearance")) {
            throw new Error(`the board is ${mode}`);
        }
        const failures = [...cut(), ...contrastFailures(document.body), ...hoverFailures(document.body)];
        const page = document.scrollingElement;
        if (page.scrollWidth > page.clientWidth) {
            failures.push(`the page scrolls sideways: ${page.scrollWidth} in ${page.clientWidth}`);
        }
        if (failures.length) {
            throw new Error(`${mode} at ${window.innerWidth}: ${failures.join("\n")}`);
        }
    },
};

registry.category("web_tour.tours").add("tecbase_kitchen_look", {
    steps: () => [
        { content: "the dish", trigger: ".tk-ticket .tk-name:contains(Virtual Interior Design)" },
        { content: "its options", trigger: ".tk-ticket:has(.tk-option:contains(Belgian fresh homemade fries)) .tk-option:contains(Smashed sweet potatoes)" },
        { content: "its notes", trigger: ".tk-ticket:has(.tk-note:contains(Emergency, No Dressing)) .tk-note:contains(peanuts)" },
        { content: "no price", trigger: ".tk-columns:not(:contains(7.31))" },
        readable,
    ],
});

/** The one ticket is in this column, its count is 1 and the others' 0, and these dishes are done. */
const inColumn = (state, ...done) => ({
    content: `the ticket is in ${state}, done: ${done}`,
    trigger: `.tk-columns:not(:has(.tk-column:not(.is-${state}) .tk-ticket)) .tk-column.is-${state}:has(h2 b:contains(/^1$/)) .tk-ticket:not(:has([aria-pressed=${done.length ? "false]:contains(" + done[0] + ")" : "true]"}))`,
    run() {
        const shown = [...this.anchor.querySelectorAll("[aria-pressed=true] .tk-name")].map((name) => name.innerText);
        const counts = [...document.querySelectorAll(".tk-column h2 b")].map((count) => Number(count.innerText)).reduce((sum, count) => sum + count);
        if (JSON.stringify(shown) !== JSON.stringify(done) || counts !== 1) {
            throw new Error(`done: ${shown}, not ${done}; ${counts} tickets`);
        }
    },
});
const tap = (dish) => ({ content: `tap ${dish}`, trigger: `.tk-ticket li button:enabled:contains(${dish})`, run: "click" });
const press = (name) => ({ content: name, trigger: `.tk-ticket footer button:contains(/^${name}$/)`, run: "click" });
const both = ["Bruschetta", "Wholemeal loaf"];

// The chef works one ticket of two dishes through the three columns.
registry.category("web_tour.tours").add("tecbase_kitchen_work", {
    steps: () => [
        inColumn("prepare"),
        tap("Bruschetta"),
        inColumn("prepare", "Bruschetta"),
        readable,
        tap("Bruschetta"),
        inColumn("prepare"),
        tap("Bruschetta"),
        inColumn("prepare", "Bruschetta"),
        tap("Wholemeal loaf"),
        inColumn("ready", ...both),
        { content: "a dish of a Ready ticket takes no tap", trigger: ".is-ready .tk-ticket:not(:has(li button:enabled))" },
        readable,
        press("Recall"),
        inColumn("prepare"),
        press("All done"),
        inColumn("ready", ...both),
        press("Served"),
        inColumn("served", ...both),
        readable,
        press("Recall"),
        inColumn("prepare"),
    ],
});

// One dish of the ticket is cancelled, the note of the other one changed.
registry.category("web_tour.tours").add("tecbase_kitchen_changes", {
    steps: () => [
        { content: "a cancelled dish takes no tap", trigger: ".is-prepare .tk-ticket li button.is-cancelled:disabled:contains(Bruschetta):contains(Cancelled)" },
        { content: "a changed note", trigger: ".is-prepare .tk-ticket li button:enabled:contains(Wholemeal loaf):contains(Changed):contains(No butter)" },
        {
            content: "the cancelled dish is struck through",
            trigger: ".tk-ticket .is-cancelled .tk-name",
            run() {
                if (!getComputedStyle(this.anchor).textDecorationLine.includes("line-through")) {
                    throw new Error("the name has no line through it");
                }
            },
        },
        readable,
        tap("Wholemeal loaf"),
        { content: "the chef saw the note", trigger: ".is-ready .tk-ticket:has(.is-cancelled) li:contains(No butter):not(:contains(Changed))" },
        readable,
    ],
});

const courseOf = (dish, course, time) => ({
    content: `${dish}: ${course}, ${time}`,
    trigger: `.is-prepare .tk-ticket:not(.is-waiting):has(li button:enabled:contains(${dish})):has(footer button:enabled) header:contains(${course}):contains(${time}):not(:contains(Wait))`,
});
registry.category("web_tour.tours").add("tecbase_kitchen_course_waits", {
    steps: () => [
        courseOf("Bruschetta", "Course 1", "20 min"),
        {
            content: "course 2 waits, with no time, and its buttons do nothing",
            trigger: ".is-prepare .tk-ticket.is-waiting:not(:has(button:enabled)):not(:has(time)):contains(Coca-Cola) header:contains(Course 2):contains(Wait)",
        },
        readable,
    ],
});
registry.category("web_tour.tours").add("tecbase_kitchen_course_fired", {
    steps: () => [courseOf("Bruschetta", "Course 1", "20 min"), courseOf("Coca-Cola", "Course 2", "just now")],
});
