/* global posmodel */
import * as Dialog from "@point_of_sale/../tests/generic_helpers/dialog_util";
import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import * as ProductScreen from "@point_of_sale/../tests/pos/tours/utils/product_screen_util";
import * as FeedbackScreen from "@point_of_sale/../tests/pos/tours/utils/feedback_screen_util";
import * as PaymentScreen from "@point_of_sale/../tests/pos/tours/utils/payment_screen_util";
import * as FloorScreen from "@pos_restaurant/../tests/tours/utils/floor_screen_util";
import * as SplitBillScreen from "@pos_restaurant/../tests/tours/utils/split_bill_screen_util";
import { ConnectionLostError, rpc } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";
import { contrastFailures, hoverFailures } from "@tecbase/../tests/contrast";
import { animationsEnd, cutFailures } from "@tecbase/../tests/wait_content";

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
const papers = []; // the title and the table of each of them
let printerWorks = true;
let deadPrinter; // the name of a printer that does not work
let answer; // a promise that holds the answer of the printer back
const printer = {
    content: "a printer",
    trigger: "body",
    run() {
        const generateIframe = posmodel.ticketPrinter.generateIframe;
        let names, head;
        Object.assign(posmodel.ticketPrinter, {
            generateIframe(template, ticket) {
                names = ticket.changes.data.map((line) => line.basic_name);
                head = `${ticket.changes.title}, table ${ticket.extra_data.table_name}`;
                return generateIframe.call(this, ...arguments);
            },
            async print({ printer }) {
                const [paper, title, works] = [names, head, printerWorks && printer.name !== deadPrinter];
                await answer;
                if (works) {
                    printed.push(paper);
                    papers.push(title);
                }
                return { successful: works, message: { body: "no answer" } };
            },
        });
    },
};
const setPrinter = (works) => ({ content: `the printer works: ${works}`, trigger: "body", run: () => { printerWorks = works; } });
const isPrinted = (...tickets) => ({
    content: `printed: ${JSON.stringify(tickets)}`,
    trigger: "body",
    async run() {
        for (let tries = 0; printed.length < tickets.length && tries < 150; tries++) {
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
                for (let tries = 0; !isSent() && tries < 150; tries++) {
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

// A slow or dead printer holds no dish back (F3).
let answerNow;
const holdPrinter = does("the printer does not answer yet", () => { answer = new Promise((resolve) => { answerNow = resolve; }); });
const printerAnswers = does("the printer answers", () => answerNow());
/** The server has these dishes to prepare, in tickets that do not wait for Fire, while no paper came out. */
const kitchenHas = (...names) => does(`the kitchen has ${names}, and the print still waits`, async () => {
    let found;
    for (let tries = 0; tries < 150; tries++) {
        const { tickets } = await rpc("/web/dataset/call_kw", { model: "tecbase.kitchen.ticket", method: "get_board", args: [], kwargs: {} });
        found = tickets.filter((ticket) => !ticket.waits).flatMap((ticket) => ticket.dishes.map((dish) => dish.name)).sort().join();
        if (found === names.join()) {
            break;
        }
        await new Promise((resolve) => setTimeout(resolve, 100));
    }
    if (found !== names.join() || printed.length) {
        throw new Error(`the kitchen has ${found}, printed: ${JSON.stringify(printed)}`);
    }
});
const orderDrink = [ProductScreen.clickDisplayedProduct("Coca-Cola"), { content: "Order", trigger: ".submit-order", run: "click" }, FloorScreen.isShown()];
addOrder("tecbase_kitchen_slow_printer", [holdPrinter, orderDrink, kitchenHas("Coca-Cola"), printerAnswers, isPrinted(["Coca-Cola"]), Chrome.isSynced()], ["1× Coca-Cola Bar"]);
addOrder(
    "tecbase_kitchen_slow_printer_two",
    [
        holdPrinter,
        orderDrink,
        kitchenHas("Coca-Cola"),
        Chrome.isSynced(),
        FloorScreen.clickTable("2"),
        orderDrink,
        kitchenHas("Coca-Cola", "Coca-Cola"),
        printerAnswers,
        isPrinted(["Coca-Cola"], ["Coca-Cola"]),
        Chrome.isSynced(),
    ],
    ["1× Coca-Cola Bar", "1× Coca-Cola Bar"]
);
addOrder(
    "tecbase_kitchen_no_answer",
    [
        does("the server takes the order, and its answer gets lost", () => {
            const { data } = posmodel;
            const call = data.call;
            data.call = async function (model, method) {
                const result = await call.apply(this, arguments);
                if (method === "sync_from_ui") {
                    await new Promise((resolve) => { window.loseAnswer = resolve; });
                    data.call = call;
                    throw new ConnectionLostError();
                }
                return result;
            };
        }),
        orderDrink,
        isPrinted(["Coca-Cola"]),
        { content: "the sync still waits", trigger: "body", async run() {
            for (let tries = 0; !window.loseAnswer && tries < 150; tries++) {
                await new Promise((resolve) => setTimeout(resolve, 100));
            }
            window.loseAnswer();
            await new Promise((resolve) => setTimeout(resolve, 500));
            await posmodel.syncAllOrders();
        } },
        Chrome.isSynced(),
        isPrinted(["Coca-Cola"]),
    ],
    ["1× Coca-Cola Bar"]
);
addOrder(
    "tecbase_kitchen_two_printers",
    [
        does("the printer of the drinks is dead", () => { deadPrinter = posmodel.config.preparation_printer_ids[0].name; }),
        ProductScreen.clickDisplayedProduct("Bruschetta"),
        ProductScreen.clickDisplayedProduct("Coca-Cola"),
        { content: "Order", trigger: ".submit-order", run: "click" },
        { content: "the window", trigger: ".modal:contains(Printing failed)" },
        isPrinted(["Bruschetta"]),
        does("the printer works again", () => { deadPrinter = undefined; }),
        { content: "Retry", trigger: ".modal .modal-footer button:contains(Retry)", run: "click" },
        isPrinted(["Bruschetta"], ["Coca-Cola"]),
        Chrome.isSynced(),
    ],
    ["1× Bruschetta Kitchen", "1× Coca-Cola Bar"]
);
registry.category("web_tour.tours").add("tecbase_kitchen_fire_slow", {
    steps: () =>
        [
            Chrome.startPoS(),
            printer,
            FloorScreen.clickTable("2"),
            { content: "course 2", trigger: ".order-course-name:contains(Course 2)", run: "click" },
            holdPrinter,
            { content: "Fire", trigger: ".actionpad .fire-btn:contains(Fire Course 2)", run: "click" },
            kitchenHas("Bruschetta", "Coca-Cola"),
            printerAnswers,
            FloorScreen.isShown(),
            isPrinted([]), // the paper of Fire has only the name of the course
            Chrome.isSynced(),
        ].flat(Infinity),
});

// The cashier merges or cancels the order while its printer waits (R1).
const lastPaperIs = (title) => does(`the last paper: ${title}`, () => {
    if (papers.at(-1) !== title) {
        throw new Error(`the last paper: ${papers.at(-1)}, not ${title}`);
    }
});
let gone; // an order that the cashier merges or cancels
const theWindow = { content: "the window", trigger: ".modal:contains(Printing failed)" };
const retry = [
    theWindow,
    { content: "Retry", trigger: ".modal .modal-footer button:contains(Retry)", run: "click" },
    does("a moment for an error", () => new Promise((resolve) => setTimeout(resolve, 500))),
    { content: "no error", trigger: "body:not(:has(.modal))" },
];
const reprintMerged = [{ content: "Reprint", trigger: ".product-screen:has(.orderline:contains(Wholemeal)) .reprint-btn", run: "click" }, FloorScreen.isShown(), Chrome.isSynced()];
const transferTo = (table, dish) => [
    ProductScreen.clickControlButton("Transfer"),
    FloorScreen.clickTable(table),
    { content: "one order with both", trigger: `.product-screen .leftpane:has(.orderline:contains(${dish})) .orderline:contains(Coca-Cola)` },
];
/** Table 2 has a sent dish. Table 4 sends `order`, and goes to table 2 while its paper waits. */
const mergeWhilePrinting = (order, ...names) => [
    ProductScreen.clickDisplayedProduct("Wholemeal loaf"),
    send,
    FloorScreen.clickTable("4"),
    order,
    kitchenHas(...names, "Wholemeal loaf"),
    Chrome.isSynced(),
    transferTo("2", "Wholemeal"),
    setPrinter(true),
    printerAnswers,
];
const mergeADrink = mergeWhilePrinting([holdPrinter, setPrinter(false), orderDrink, FloorScreen.clickTable("4")], "Coca-Cola");
const mergedDrink = ["1× Coca-Cola Bar", "1× Wholemeal loaf Kitchen"];
addOrder("tecbase_kitchen_merge_retry", [mergeADrink, retry, isPrinted(["Coca-Cola"]), lastPaperIs("NEW, table 2"), reprintMerged, isPrinted(["Coca-Cola"], ["Coca-Cola"])], mergedDrink);
addOrder(
    "tecbase_kitchen_merge_continue",
    [mergeADrink, Chrome.closePrintingWarning(), reprintMerged, isPrinted(["Coca-Cola"]), lastPaperIs("NEW, table 2")],
    mergedDrink
);
addOrder(
    "tecbase_kitchen_merge_twice",
    [
        ProductScreen.clickDisplayedProduct("Wholemeal loaf"),
        send,
        FloorScreen.clickTable("5"),
        ProductScreen.clickDisplayedProduct("Bruschetta"),
        send,
        FloorScreen.clickTable("4"),
        holdPrinter,
        setPrinter(false),
        orderDrink,
        kitchenHas("Bruschetta", "Coca-Cola", "Wholemeal loaf"),
        Chrome.isSynced(),
        FloorScreen.clickTable("4"),
        transferTo("2", "Wholemeal"),
        transferTo("5", "Bruschetta"),
        setPrinter(true),
        printerAnswers,
        Chrome.closePrintingWarning(),
        reprintMerged,
        isPrinted(["Coca-Cola"]),
        lastPaperIs("NEW, table 5"),
    ],
    ["1× Bruschetta Kitchen", ...mergedDrink],
    "Table 5"
);
registry.category("web_tour.tours").add("tecbase_kitchen_merge_not_deleted", {
    steps: () => [
        openTable,
        ProductScreen.clickDisplayedProduct("Wholemeal loaf"),
        send,
        FloorScreen.clickTable("4"),
        orderDrink,
        isPrinted(["Coca-Cola"]),
        Chrome.isSynced(),
        does("the connection is lost before the server deletes the merged order", async () => {
            const { data } = posmodel;
            const call = data.call;
            data.call = function (model, method) {
                if (method === "cancel_order_from_pos") {
                    throw new ConnectionLostError();
                }
                return call.apply(this, arguments);
            };
            const [table2, table4] = [2, 4].map((number) => posmodel.models["pos.order"].find((order) => order.table_id?.table_number === number));
            let error;
            await posmodel.mergeOrders(table4, table2).catch((e) => { error = e; });
            data.call = call;
            const { order } = posmodel.ticketPrinter.getGenerator({ models: posmodel.models, order: table4 });
            if (!error || order.table_id.table_number !== 4) {
                throw new Error(`the merge failed: ${error}; a paper of table 4 names table ${order.table_id.table_number}`);
            }
        }),
        Chrome.isSynced(),
    ].flat(Infinity),
});
addOrder(
    "tecbase_kitchen_merge_two_printers",
    [
        does("the printer of the drinks is dead", () => { deadPrinter = posmodel.config.preparation_printer_ids[0].name; }),
        mergeWhilePrinting([holdPrinter, ProductScreen.clickDisplayedProduct("Bruschetta"), orderDrink, FloorScreen.clickTable("4")], "Bruschetta", "Coca-Cola"),
        theWindow,
        isPrinted(["Bruschetta"]),
        lastPaperIs("NEW, table 2"),
        does("the printer works again", () => { deadPrinter = undefined; }),
        retry,
        isPrinted(["Bruschetta"], ["Coca-Cola"]),
        Chrome.isSynced(),
    ],
    ["1× Bruschetta Kitchen", ...mergedDrink]
);
addOrder(
    "tecbase_kitchen_merge_fire",
    [
        mergeWhilePrinting(
            [
                { content: "a first course", trigger: ".course-btn", run: "click" },
                ProductScreen.clickDisplayedProduct("Bruschetta"),
                { content: "a second course", trigger: ".course-btn", run: "click" },
                ProductScreen.clickDisplayedProduct("Coca-Cola"),
                send,
                isPrinted(["Coca-Cola"]),
                does("forget the paper of Order", () => { printed.length = 0; }),
                FloorScreen.clickTable("4"),
                { content: "course 2", trigger: ".order-course-name:contains(Course 2)", run: "click" },
                does("keep the order that goes away", () => { gone = posmodel.getOrder(); }),
                holdPrinter,
                setPrinter(false),
                { content: "Fire", trigger: ".actionpad .fire-btn:contains(Fire Course 2)", run: "click" },
            ],
            "Bruschetta",
            "Coca-Cola"
        ),
        retry,
        isPrinted([]), // the paper of Fire has only the name of the course
        lastPaperIs("Course 2 fired, table 2"),
        does("the history of the merged order is that of table 2", () => {
            const paper = { addedQuantity: [], removedQuantity: [], noteUpdate: [{ basic_name: "a late paper" }] };
            gone.pushLastPrints(paper);
            const { lastPrints } = posmodel.models["pos.order"].find((order) => order.table_id?.table_number === 2);
            if (lastPrints.at(-1).noteUpdate[0]?.basic_name !== "a late paper") {
                throw new Error(`the last paper of table 2: ${JSON.stringify(lastPrints.at(-1))}`);
            }
        }),
        Chrome.isSynced(),
    ],
    ["1× Bruschetta Kitchen", ...mergedDrink]
);
addOrder(
    "tecbase_kitchen_cancel_retry",
    [
        holdPrinter,
        setPrinter(false),
        orderDrink,
        kitchenHas("Coca-Cola"),
        Chrome.isSynced(),
        FloorScreen.clickTable("2"),
        does("the printer works for the next papers", () => {
            [gone, printerWorks, answer] = [posmodel.getOrder(), true, undefined];
        }),
        ProductScreen.cancelOrder(),
        FloorScreen.isShown(),
        isPrinted(["Coca-Cola"]),
        lastPaperIs("CANCELLED, table 2"),
        does("the order is gone", async () => {
            const isThere = () => posmodel.models["pos.order"].getBy("uuid", gone.uuid);
            for (let tries = 0; isThere() && tries < 150; tries++) {
                await new Promise((resolve) => setTimeout(resolve, 100));
            }
            if (isThere()) {
                throw new Error("the order is still there");
            }
        }),
        printerAnswers,
        retry,
        isPrinted(["Coca-Cola"]),
        does("a CANCELLED paper that failed still shows Odoo's error", async () => {
            const [lost] = posmodel.config.preparation_printer_ids;
            const change = { addedQuantity: [], removedQuantity: [{ product_id: 1, basic_name: "Coca-Cola" }], noteUpdate: [] };
            let error;
            await posmodel.ticketPrinter.printOrderChanges({ order: gone, opts: { cancelled: true, forcePrint: true }, printers: [lost], retryChanges: new Map([[lost, change]]) }).catch((e) => { error = e; });
            if (!error) {
                throw new Error("no error");
            }
        }),
    ],
    ["1× Coca-Cola Cancelled Bar"]
);

/** The server closes the order itself, as after an online payment: the till gets the paid order, then runs its last step of a payment. */
const paidByTheServer = does("the server closes the order, then the till's step after a payment", async () => {
    const order = posmodel.models["pos.order"].find((found) => found.table_id?.table_number === 2);
    const call = (method, ...args) => rpc("/web/dataset/call_kw", { model: "pos.order", method, args: [[order.id], ...args], kwargs: {} });
    await call("add_payment", { amount: order.amount_total, payment_method_id: posmodel.config.payment_method_ids[0].id, pos_order_id: order.id });
    await call("action_pos_order_paid");
    await posmodel.deviceSync.readDataFromServer();
    if (order.state !== "paid") {
        throw new Error(`the till has the order as ${order.state}`);
    }
    await posmodel.checkPreparationStateAndSentOrderInPreparation(order, { orderDone: true });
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
    "tecbase_kitchen_pay_server",
    [twoDishes, Chrome.clickPlanButton(), FloorScreen.isShown(), Chrome.isSynced(), paidByTheServer],
    ["1× Bruschetta Kitchen", "1× Coca-Cola Bar"]
);
addOrder(
    "tecbase_kitchen_pay_later",
    [twoDishes, send, FloorScreen.clickTable("2"), pay],
    ["1× Bruschetta Kitchen", "1× Coca-Cola Bar"]
);
addOrder(
    "tecbase_kitchen_plan",
    [twoDishes, send, FloorScreen.clickTable("2"), ProductScreen.clickDisplayedProduct("Water"), Chrome.clickPlanButton(), FloorScreen.isShown(), Chrome.isSynced()],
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
/** Table 2 with two presses goes to table 4, which has one of its dishes already (v1.0.1 F1). */
const mergeTwoPresses = [
    ProductScreen.clickDisplayedProduct("Wholemeal loaf"),
    send,
    FloorScreen.clickTable("2"),
    twoDishes,
    send,
    FloorScreen.clickTable("4"),
    ProductScreen.clickDisplayedProduct("Coca-Cola"),
    send,
    FloorScreen.clickTable("2"),
    ProductScreen.clickControlButton("Transfer"),
    FloorScreen.clickTable("4"),
    { content: "one order with each dish", trigger: ".product-screen .leftpane:has(.orderline:contains(Bruschetta)):has(.orderline:contains(Wholemeal)) .orderline:contains(Coca-Cola)" },
];
const mergedTickets = ["1× Bruschetta Kitchen", "1× Coca-Cola Bar", "1× Coca-Cola Bar", "1× Wholemeal loaf Kitchen"];
addOrder("tecbase_kitchen_merge_order", [mergeTwoPresses, ProductScreen.clickDisplayedProduct("Bruschetta"), send, isPrinted(["Coca-Cola"], ["Coca-Cola"])], ["1× Bruschetta Kitchen", ...mergedTickets], "Table 4");
addOrder("tecbase_kitchen_merge_pay", [mergeTwoPresses, payAfter(isPrinted(["Coca-Cola"], ["Coca-Cola"]))], mergedTickets, "Table 4");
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
            content: "course 2 waits, with no time and not late, and its buttons do nothing",
            trigger: ".is-prepare .tk-ticket.is-waiting:not(.is-late):not(:has(button:enabled)):not(:has(time)):contains(Coca-Cola) header:contains(Course 2):contains(Wait)",
        },
        readable,
    ],
});
registry.category("web_tour.tours").add("tecbase_kitchen_course_fired", {
    steps: () => [courseOf("Bruschetta", "Course 1", "20 min"), courseOf("Coca-Cola", "Course 2", "just now")],
});

// A board that is open when things change. window.kitchen… is the clock of the test (tests/test_kitchen.py, CLOCK).
/** The next 30-second read, of each board on the page. */
const nextRead = does("30 seconds later", () => {
    if (!window.kitchenReads.length) {
        throw new Error("the board reads nothing after 30 seconds");
    }
    window.kitchenReads.forEach((run) => run());
});
const later = (minutes) => does(`${minutes} min later`, () => { window.kitchenLater += minutes * 60000; });
const sendOrder = (number) => does(`order ${number} comes in`, () => rpc("/web/dataset/call_kw", { model: "pos.order", method: "sync_from_ui", args: [[window.kitchenOrders[number]]], kwargs: {} }));
const noTicket = (name) => ({
    content: `no ticket ${name}, also one second later`,
    trigger: `.tk-columns:not(:contains(${name}))`,
    async run() {
        await new Promise((resolve) => setTimeout(resolve, 1000));
        if (this.anchor.innerText.includes(name)) {
            throw new Error(`the ticket ${name} is on the board`);
        }
    },
});
const ticketOf = (name) => ({ content: `the ticket ${name}`, trigger: `.is-prepare .tk-ticket header:contains(${name})` });
const connected = { content: "connected", trigger: ".o_tecbase_kitchen:not(:has(.tk-offline))" };
const notConnected = { content: "no connection", trigger: ".tk-offline:contains(/^No connection. The tickets can be old.$/)" };
/** The calls of the board: they fail, get no answer, or work again. */
const { open, send: sendRequest } = XMLHttpRequest.prototype;
const network = (state) =>
    does(`the server calls: ${state}`, () => {
        XMLHttpRequest.prototype.open = function (method, url) {
            this.isKitchen = String(url).includes("tecbase.kitchen.ticket");
            return open.apply(this, arguments);
        };
        XMLHttpRequest.prototype.send = function () {
            if (!this.isKitchen || state === "work") {
                return sendRequest.apply(this, arguments);
            }
            if (state === "fail") {
                this.dispatchEvent(new Event("error"));
            }
        };
    });

const onBoard = (number, selector) => `.test-board-${number}:iframe ${selector}`;
registry.category("web_tour.tours").add("tecbase_kitchen_live", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            does("two boards beside the till", () => {
                for (const number of [1, 2]) {
                    const board = document.createElement("iframe");
                    board.className = `test-board-${number}`;
                    board.src = "/odoo/kitchen";
                    board.style = `position: fixed; bottom: 0; right: ${number === 1 ? 0 : 420}px; width: 400px; height: 300px; z-index: 1;`;
                    document.body.append(board);
                }
            }),
            [1, 2].map((number) => ({
                content: `board ${number} is open, with no ticket`,
                trigger: onBoard(number, ".is-prepare .tk-none"),
                run() {
                    this.anchor.ownerDocument.defaultView.notLoadedAgain = true;
                },
            })),
            FloorScreen.clickTable("2"),
            ProductScreen.clickDisplayedProduct("Bruschetta"),
            ProductScreen.clickDisplayedProduct("Wholemeal loaf"),
            { content: "Order", trigger: ".submit-order", run: "click" },
            [1, 2].map((number) => ({ content: `the ticket is on board ${number}`, trigger: onBoard(number, ".is-prepare .tk-ticket:contains(Bruschetta)") })),
            { content: "a tap on board 1", trigger: onBoard(1, ".tk-ticket li button:contains(Bruschetta)"), run: "click" },
            {
                content: "it shows on board 2, which did not load again",
                trigger: onBoard(2, ".is-prepare .tk-ticket li button[aria-pressed=true]:contains(Bruschetta)"),
                run() {
                    if (!this.anchor.ownerDocument.defaultView.notLoadedAgain) {
                        throw new Error("the board loaded again");
                    }
                },
            },
            FloorScreen.isShown(),
            Chrome.isSynced(),
        ].flat(Infinity),
});

// The floor plan of the till: the kitchen state of a table (T-7).
/** Nothing of the state hides or moves the table's number or the count of its open dishes, and it is not wider than the table. */
function stateFailures(state) {
    const table = state.closest(".o_fp_table");
    const box = (el) => el.getBoundingClientRect();
    const others = [...table.querySelectorAll(".o_fp_table_number, .order-count, .table-timer-badge")];
    const places = () => JSON.stringify(others.map((el) => box(el)));
    const [pill, room] = [box(state), box(table)];
    const failures = others.filter((el) => box(el).left < pill.right && box(el).right > pill.left && box(el).top < pill.bottom && box(el).bottom > pill.top).map((el) => `the state lies over "${el.innerText}"`);
    if (pill.left < room.left || pill.right > room.right || state.scrollWidth > state.clientWidth) {
        failures.push(`the state goes from ${pill.left} to ${pill.right}, the table from ${room.left} to ${room.right}`);
    }
    if (table.closest(".floor-kanban") && pill.bottom > room.bottom) { // the next row of the list is close
        failures.push(`the state ends ${pill.bottom - room.bottom} px under the table`);
    }
    const shown = places();
    state.style.display = "none";
    if (places() !== shown) {
        failures.push(`the table without the state: ${places()}, with it: ${shown}`);
    }
    state.style.display = "";
    return failures;
}
const tableShows = (state, text) => ({
    content: `table 2 shows ${text}`,
    trigger: `.o_fp_table:has(.o_fp_table_number:contains(/^2$/)) .tk-state.is-${state}:contains(/^${text}$/)`,
    timeout: 20000,
    async run() {
        await animationsEnd();
        const mode = getComputedStyle(document.body).color === "rgb(231, 237, 246)" ? "dark" : "light"; // the dark text colour
        const plan = document.querySelector(".floor-screen");
        const failures = [...stateFailures(this.anchor), ...contrastFailures(plan), ...hoverFailures(plan)];
        const [red, green, blue] = getComputedStyle(this.anchor).backgroundColor.match(/\d+/g).map(Number);
        if ((state === "late") !== (red > green + 50 && red > blue + 50)) {
            failures.push(`the state is ${[red, green, blue]}`);
        }
        if (mode !== localStorage.getItem("tecbase.appearance") || failures.length) {
            throw new Error(`${mode} at ${window.innerWidth}: ${failures.join("\n")}`);
        }
    },
});
const tableShowsNothing = { content: "table 2 has no kitchen state", trigger: ".floor-screen .o_fp_table:has(.o_fp_table_number:contains(/^2$/)):not(:has(.tk-state))" };
const onPhone = (step) => ({ ...step, isActive: ["mobile"] });
const openCart = onPhone({ content: "the phone's cart", trigger: ".product-screen", run: () => document.querySelector(".product-screen .review-button")?.click() });
registry.category("web_tour.tours").add("tecbase_kitchen_flow", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            does("a board under the till", () => {
                const board = document.createElement("iframe");
                board.className = "test-board-1";
                board.src = "/odoo/kitchen";
                board.style = "position: fixed; inset: 0; width: 100%; height: 100%; z-index: -1;";
                document.body.append(board);
            }),
            { content: "the board is open", trigger: onBoard(1, ".is-prepare .tk-none"), timeout: 30000 },
            tableShowsNothing,
            FloorScreen.clickTable("2"),
            twoDishes,
            openCart,
            { content: "Order", trigger: ".submit-order", run: "click" },
            FloorScreen.isShown(),
            tableShows("cooking", "Cooking"),
            { content: "All done at the Bar", trigger: onBoard(1, ".is-prepare .tk-ticket:contains(Coca-Cola) footer button:contains(All done)"), run: "click" },
            tableShows("ready", "Ready"),
            { content: "Served", trigger: onBoard(1, ".is-ready .tk-ticket:contains(Coca-Cola) footer button:contains(Served)"), run: "click" },
            tableShows("cooking", "Cooking"),
            FloorScreen.clickTable("2"),
            openCart,
            { content: "pay the table", trigger: ".product-screen .actionpad .pay-order-button", run: "click" },
            payAfter().slice(1), // a phone shows Pay in the cart only
            tableShowsNothing,
            { content: "the kitchen still cooks the food", trigger: onBoard(1, ".is-prepare .tk-ticket:contains(Bruschetta)") },
        ].flat(Infinity),
});

/** The Bar's ticket of table 2: Ready, by a person at another screen. */
const barIsReady = does("the Bar's ticket is ready", async () => {
    const call = (method, ...args) => rpc("/web/dataset/call_kw", { model: "tecbase.kitchen.ticket", method, args, kwargs: {} });
    const { tickets } = await call("get_board");
    await call("set_state", [tickets.find((ticket) => ticket.station.name === "Bar").id], "ready");
});
const switchView = Chrome.clickMenuOption("Switch Floor View");
registry.category("web_tour.tours").add("tecbase_kitchen_plan_late", {
    steps: () =>
        [
            Chrome.startPoS(),
            FloorScreen.orderCountSyncedInTableIs("2", "1"),
            tableShows("late", "71\\d min"),
            switchView,
            { content: "the list of tables", trigger: ".floor-kanban" },
            tableShows("late", "71\\d min"),
            barIsReady,
            tableShows("ready", "Ready"),
            switchView,
            { content: "the plan", trigger: ".floor-screen:not(:has(.floor-kanban))" },
            tableShows("ready", "Ready"),
        ].flat(Infinity),
});
registry.category("web_tour.tours").add("tecbase_kitchen_plan_read", {
    steps: () =>
        [
            Chrome.startPoS(),
            tableShows("cooking", "Cooking"),
            barIsReady,
            does("one second later", () => new Promise((resolve) => setTimeout(resolve, 1000))),
            tableShows("cooking", "Cooking"), // the live messages are blocked
            nextRead,
            tableShows("ready", "Ready"),
        ].flat(Infinity),
});

// The stations and the list of tickets (T-8).
/** Nothing of the screen is cut, and each text has its contrast; a list wider than a phone scrolls in its frame. */
const wholeScreen = (content, trigger) => ({
    content,
    trigger,
    async run() {
        await animationsEnd();
        const dark = Boolean(document.querySelector("[href*='web.assets_web_dark'], [src*='web.assets_web_dark']"));
        const failures = [...cutFailures(), ...contrastFailures(document.body), ...hoverFailures(document.body)];
        const cells = [...document.querySelectorAll(".modal, .o_list_view")].at(-1).querySelectorAll(".o_list_view .o_data_cell, .o_list_view thead th *, .o_form_view .o_tag");
        failures.push(...[...cells].filter((el) => el.scrollWidth > el.clientWidth + 1).map((el) => `"${el.innerText.trim()}" is cut`));
        if (dark !== (localStorage.getItem("tecbase.appearance") === "dark") || failures.length) {
            throw new Error(`${content}, dark ${dark}, at ${window.innerWidth}: ${failures.join("\n")}`);
        }
    },
});
const menusAre = (...names) => ({ content: `the app's menus: ${names}`, trigger: ".o_main_navbar", run() {
    const { menu } = odoo.__WOWL_DEBUG__.root.env.services;
    const app = menu.getApps().find(({ xmlid }) => xmlid === "tecbase_kitchen.menu_root");
    const found = (id) => menu.getMenu(id).children.flatMap((child) => [menu.getMenu(child).name, ...found(child)]);
    if (found(app.id).join() !== names.join()) {
        throw new Error(`the menus are ${found(app.id)}`);
    }
} });
const LONG_STATION = "Kitchen of the Second Storey";
const field = (name, tag = "input") => `.o_dialog .o_field_widget[name=${name}] ${tag}`;
const pick = (name, value) => [
    { isActive: ["desktop"], content: `${name}: ${value}`, trigger: field(name), run: `edit ${value}` },
    { isActive: ["desktop"], content: value, trigger: `.o-autocomplete--dropdown-item:contains(${value})`, run: "click" },
    { isActive: ["mobile"], content: `${name}: a phone opens the records`, trigger: field(name), run: "click" },
    { isActive: ["mobile"], content: value, trigger: `.o_dialog .o_kanban_record:contains(${value})`, run: "click" },
    { content: `${value} is chosen`, trigger: `.o_dialog .o_field_widget[name=${name}] .o_tag:contains(${value})` },
];
registry.category("web_tour.tours").add("tecbase_kitchen_new_station", {
    steps: () =>
        [
            menusAre("Tickets", "Configuration", "Stations"),
            { content: "New station", trigger: ".o_list_button_add:contains(New station)", run: "click" },
            { content: "what a product with no category does", trigger: ".o_dialog .o_form_view:contains(A product with no category goes to no station.)" },
            { content: "the name", trigger: field("name"), run: `edit ${LONG_STATION}` },
            ...pick("category_ids", "Breads and Pastries"),
            { content: "the late time", trigger: field("late_minutes"), run: "edit 1000" },
            wholeScreen("the form of a station", ".o_dialog .o_form_view"),
            { content: "Save", trigger: ".o_dialog .o_form_button_save", run: "click" },
            { content: "the pop-up is closed", trigger: "body:not(:has(.o_dialog))" },
            wholeScreen("the list of stations", `.o_list_view .o_data_row:contains(${LONG_STATION}):contains(Breads):contains(/1,?000/)`),
        ].flat(Infinity),
});
registry.category("web_tour.tours").add("tecbase_kitchen_tickets", {
    steps: () =>
        [
            menusAre("Tickets"),
            { content: "a ticket that is not Ready has no minutes", trigger: ".o_list_view .o_data_row:contains(To prepare) td[name=minutes_to_ready]:not(:contains(/\\d/))" },
            wholeScreen("the list of tickets", ".o_list_view .o_data_row:contains(Ready to serve):contains(Bar of the Second Storey):contains(Main Floor) td[name=minutes_to_ready]:contains(/^12$/)"),
            { content: "a tap on a ticket", trigger: ".o_list_view .o_data_row:contains(Bar) td[name=order_name]", run: "click" },
            does("a moment for a screen that must not open", () => new Promise((resolve) => setTimeout(resolve, 500))),
            { content: "the list is still there, and no form", trigger: "body:not(:has(.o_form_view, .o_dialog, .o_error_dialog)) .o_list_view:not(:has(.o_list_button_add))" },
        ].flat(Infinity),
});

registry.category("web_tour.tours").add("tecbase_kitchen_read", {
    steps: () => [{ content: "the empty board", trigger: ".is-prepare .tk-none" }, sendOrder(0), noTicket("One"), nextRead, ticketOf("One"), connected],
});

registry.category("web_tour.tours").add("tecbase_kitchen_offline", {
    steps: () => [
        { content: "the empty board", trigger: ".is-prepare .tk-none" },
        connected,
        network("fail"),
        sendOrder(0),
        connected,
        nextRead,
        notConnected,
        noTicket("One"),
        network("work"),
        nextRead,
        ticketOf("One"),
        connected,
        network("no answer"),
        sendOrder(1),
        nextRead,
        connected,
        does("20 seconds later", () => window.kitchenLimits.forEach((run) => run())),
        notConnected,
        noTicket("Two"),
        network("work"),
        nextRead,
        ticketOf("Two"),
        connected,
        network("fail"),
        { content: "a tap with no connection", trigger: ".tk-ticket li button", run: "click" },
        notConnected,
        { content: "the dish is not done", trigger: ".is-prepare .tk-ticket li button[aria-pressed=false]" },
        network("work"),
        nextRead,
        connected,
    ],
});

/** The sounds that a chef can hear, since the page is open. */
const heard = (count) =>
    does(`${count} sounds`, () => {
        const sounds = window.kitchenSounds.filter((volume) => volume > 0.5).length;
        if (sounds !== count) {
            throw new Error(`${sounds} sounds, not ${count}`);
        }
    });
const soundIs = (state) => ({ content: `the sound is ${state}`, trigger: `.tk-sound[role=switch][aria-checked=${state === "On"}]:contains(/^Sound ${state}$/)` });
const noButton = { content: "no button for the sound", trigger: ".tk-tools:not(:contains(Turn on the sound))" };
registry.category("web_tour.tours").add("tecbase_kitchen_sound", {
    steps: () => [
        soundIs("On"),
        { content: "the browser refuses the sound", trigger: ".tk-tools button:contains(Turn on the sound)" },
        { ...readable, trigger: ".tk-tools" },
        { content: "turn it on", trigger: ".tk-tools button:contains(Turn on the sound)", run: "click" },
        noButton,
        heard(1),
        sendOrder(0),
        ticketOf("One"),
        heard(2),
        press("All done"),
        { content: "it is ready", trigger: ".is-ready .tk-ticket" },
        press("Recall"),
        ticketOf("One"),
        heard(2),
        { content: "the sound off", trigger: ".tk-sound", run: "click" },
        soundIs("Off"),
        sendOrder(1),
        ticketOf("Two"),
        heard(2),
        { content: "load the page again", trigger: "body", run: () => location.reload(), expectUnloadPage: true },
        ticketOf("Two"),
        soundIs("Off"),
        noButton,
        sendOrder(2),
        ticketOf("Three"),
        heard(0),
        { content: "the sound on", trigger: ".tk-sound", run: "click" },
        soundIs("On"),
        heard(1),
    ],
});

/** The Kitchen's ticket and the Bar's: late or not, at this time. */
const lateIs = (time, kitchen, bar) => ({
    content: `${time}: Kitchen late ${kitchen}, Bar late ${bar}`,
    trigger: `.is-prepare:has(.tk-ticket${kitchen ? ".is-late" : ":not(.is-late)"}:contains(Bruschetta):contains(${time})) .tk-ticket${bar ? ".is-late" : ":not(.is-late)"}:contains(Coca-Cola):contains(${time}) header`,
    run() {
        const { color } = getComputedStyle(this.anchor.querySelector("time"));
        const [red, green, blue] = color.match(/\d+/g).map(Number);
        if (bar !== (red > green + 50 && red > blue + 50)) {
            throw new Error(`the time of the Bar's ticket is ${color}`);
        }
    },
});
registry.category("web_tour.tours").add("tecbase_kitchen_late", {
    steps: () => [
        lateIs("10 min", false, true),
        { content: "two late times: no hint", trigger: ".tk-tools:not(:contains(turn red))" },
        station("Kitchen"),
        { content: "the Kitchen's hint", trigger: ".tk-tools p:contains(Tickets turn red after 15 minutes.)" },
        station("All stations"),
        network("fail"), // the clock goes on with no connection; a read gives the server's time again
        later(4),
        nextRead,
        notConnected,
        lateIs("14 min", false, true),
        later(1),
        nextRead,
        lateIs("15 min", true, true),
        readable,
    ],
});
