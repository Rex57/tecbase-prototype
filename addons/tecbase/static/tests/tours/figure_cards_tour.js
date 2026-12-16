import { registry } from "@web/core/registry";

// The figure cards (run 8a T-7). The test makes an opportunity of 100 for the user, and one of 25 for no one.
const CARDS = ".o_tecbase_title_bar ~ .o_action_manager .o_tecbase_figures";
const figure = (key, value) => `${CARDS} [data-figure='${key}'] strong:contains(${value})`;
const open = (xmlid) => ({
    content: `open ${xmlid}`,
    trigger: ".o_main_navbar",
    async run() {
        const menu = odoo.__WOWL_DEBUG__.root.env.services.menu;
        await menu.selectMenu(menu.getAll().find((m) => m.xmlid === xmlid));
    },
});

registry.category("web_tour.tours").add("tecbase_figure_cards", {
    steps: () => [
        open("crm.menu_crm_opportunities"),
        { trigger: ".o_kanban_record:contains(Figure Mine)" },
        { content: "my opportunities", trigger: figure("open", "100.00") },
        { trigger: ".o_searchview_facet:contains(My Opportunities) .o_facet_remove", run: "click" },
        { trigger: ".o_kanban_record:contains(Figure Free)" },
        { content: "everyone's", trigger: figure("open", "125.00") },
        { trigger: ".o_switch_view.o_list", run: "click" },
        { trigger: ".o_list_view .o_data_row:contains(Figure Free)" },
        { content: "the list has them too", trigger: figure("open", "125.00") },
        open("crm.crm_menu_leads"),
        { trigger: ".o_tecbase_title_page:contains(Leads)" },
        { content: "another screen has none", trigger: "body:not(:has(.o_tecbase_figures))" },
    ],
});

// Odoo gives some views no model in their env (the calendar, the activities): the cards show there too.
registry.category("web_tour.tours").add("tecbase_figure_cards_views", {
    steps: () =>
        [
            ["crm.menu_crm_opportunities", ["kanban", "list", "calendar", "pivot", "graph", "activity"]],
            ["sale.res_partner_menu", ["kanban", "list"]],
        ].flatMap(([menu, views]) => [
            open(menu),
            {
                content: `${menu}: the views are ${views.join(", ")}`,
                trigger: `${CARDS}:has([data-figure])`,
                run() {
                    const shown = [...document.querySelectorAll(".o_cp_switch_buttons .o_switch_view")].map((el) => [...el.classList].find((name) => /^o_(?!switch)/.test(name)).slice(2));
                    if (shown.toSorted().join() !== views.toSorted().join()) {
                        throw new Error(`the views are ${shown.join(", ")}`);
                    }
                },
            },
            ...views.flatMap((view) => [
                { trigger: `.o_switch_view.o_${view}`, run: "click" },
                { content: `the cards in ${view}`, trigger: `body:not(:has(.o_error_dialog)) .o_${view}_view .o_tecbase_figures [data-figure]` },
            ]),
        ]),
});

// The cards agree with the board after a change that is no search.
registry.category("web_tour.tours").add("tecbase_figure_cards_changed", {
    steps: () => [
        open("crm.menu_crm_opportunities"),
        { content: "the open one", trigger: figure("open", "100.00") },
        { trigger: ".o_kanban_record:contains(Figure Mine)", run: "drag_and_drop(.o_kanban_group:contains(Won))" },
        { trigger: ".o_kanban_group:contains(Won) .o_kanban_record:contains(Figure Mine)" },
        { content: "won: no open one", trigger: `${figure("open", "0.00")}:not(:contains(100))` },
        { content: "won: the rate", trigger: figure("win_rate", "100%") },
    ],
});

// Run 8a F19: a column's ground ends under its last card, and a card can still be dropped on the free space below.
registry.category("web_tour.tours").add("tecbase_drop_under_a_column", {
    steps: () => [
        open("crm.menu_crm_opportunities"),
        {
            content: "the ground ends under the last card, the column at the bottom of the board",
            trigger: ".o_kanban_group:contains(New):has(.o_kanban_record:contains(Figure Mine))",
            run() {
                const card = [...this.anchor.querySelectorAll(".o_kanban_record")].at(-1).getBoundingClientRect();
                const column = this.anchor.getBoundingClientRect();
                const rest = parseFloat(getComputedStyle(this.anchor, "::after").height); // what covers the ground
                const ground = column.bottom - rest + 12 - card.bottom; // its first 12 px hold the round corners
                if (!(Math.abs(ground - 8) <= 5) || column.bottom < window.innerHeight - 60) {
                    throw new Error(`${ground} px of ground under the last card; the column ends at ${column.bottom}`);
                }
            },
        },
        {
            content: "a drop 250 px under the last card of Won",
            trigger: ".o_kanban_record:contains(Figure Mine)",
            async run(helpers) {
                const won = [...document.querySelectorAll(".o_kanban_group")].find((group) => group.innerText.includes("Won"));
                const { top, height } = won.getBoundingClientRect();
                await helpers.drag_and_drop(".o_kanban_group:contains(Won)", { position: { top: height - 20 - Math.max(0, top + height - window.innerHeight), left: 100 }, relative: true });
            },
        },
        { trigger: ".o_kanban_group:contains(Won) .o_kanban_record:contains(Figure Mine)" },
    ],
});

registry.category("web_tour.tours").add("tecbase_figure_cards_popup", {
    steps: () => [
        open("crm.menu_crm_opportunities"),
        { content: "the open one", trigger: figure("open", "100.00") },
        { trigger: ".o_kanban_record:contains(Figure Mine)", run: "click" },
        { trigger: ".o_tecbase_popup [name=expected_revenue] input", run: "edit 70" },
        { trigger: ".modal .btn-close", run: "click" },
        { content: "the new amount", trigger: figure("open", "70.00") },
        { trigger: "body:not(:has(.modal)) .o_kanban_record:contains(Figure Mine)", run: "click" },
        { trigger: ".o_tecbase_popup button[name=action_set_won_rainbowman]", run: "click" },
        { trigger: ".o_tecbase_popup .ribbon:contains(Won)" },
        { trigger: ".modal .btn-close", run: "click" },
        { content: "won by its button", trigger: figure("win_rate", "100%") },
    ],
});

registry.category("web_tour.tours").add("tecbase_figure_cards_screens", {
    steps: () =>
        [
            ["crm.menu_crm_opportunities", ["Open pipeline", "Expected this month", "Win rate", "Overdue activities"]],
            ["crm.res_partner_menu_customer", ["Customers", "Repeat rate", "Sales this year", "Owed to you"]],
            ["sale.res_partner_menu", ["Customers", "Repeat rate", "Sales this year", "Owed to you"]],
            ["point_of_sale.menu_pos_dashboard", ["Today", "Session", "Cash in drawer", "Average basket"]],
            ["stock.stock_picking_type_menu", ["Ready to process", "Late", "Waiting", "Stock value"]],
            ["account.menu_board_journal_1", ["Cash", "Receivable", "Payable", "Net profit"]],
        ].flatMap(([menu, labels]) => [
            open(menu),
            {
                content: labels.join(", "),
                trigger: `${CARDS}:contains(${labels[0]}):contains(${labels[3]})`,
                run() {
                    const shown = [...this.anchor.querySelectorAll(".o_tecbase_figure > span")].map((el) => el.textContent);
                    if (shown.join() !== labels.join()) {
                        throw new Error(`the cards are ${shown.join(", ")}`);
                    }
                    const row = getComputedStyle(this.anchor).gridTemplateColumns.split(" ").filter((width) => width !== "0px").length; // 0 px: an empty column
                    const wanted = window.innerWidth <= 480 ? 1 : window.innerWidth <= 760 ? 2 : 4;
                    if (row !== wanted) {
                        throw new Error(`${row} cards in a row at ${window.innerWidth} px, not ${wanted}`);
                    }
                },
            },
        ]),
});

// The Invoicing Dashboard (run 8 D8). The test makes a draft invoice for Figure Draft and a late one of 150 for Figure Late.
const JOURNALS = ".o_account_dashboard_kanban_view .o_kanban_record:not(.o_kanban_ghost)";
const back = { content: "Odoo's back button", trigger: ".o_tecbase_title_bar .o_back_button a:contains(Dashboard)", run: "click" };
/** An event of a file over an element. */
const fileEvent = (el, type) => {
    const dataTransfer = new DataTransfer();
    dataTransfer.items.add(new File(["x"], "bill.pdf"));
    const event = new DragEvent(type, { bubbles: true, cancelable: true, dataTransfer });
    el.dispatchEvent(event);
    return event;
};
/** A file is held over a part of the screen: what its drop makes (run 8 F7). */
const dropped = (what, trigger) => [
    {
        content: `a file over ${what}`,
        trigger,
        run() {
            fileEvent(this.anchor, "dragenter");
        },
    },
    { content: "what its drop makes", trigger: ".o_drop_area:contains(Drop a file to make a draft):not(:contains(AI))", run() { this.anchor.dispatchEvent(new DragEvent("dragleave")); } },
    { trigger: "body:not(:has(.o_drop_area))" },
];
registry.category("web_tour.tours").add("tecbase_dashboard", {
    steps: () => [
        open("account.menu_board_journal_1"),
        { trigger: JOURNALS },
        { content: "one row of figures, TecBase's", trigger: "body:not(:has(.o_account_dashboard_kpis_wrapper)) .o_tecbase_figures:has([data-figure=cash]) [data-figure=profit]" },
        {
            content: "the To do strip stands under the cards, as wide as they are",
            trigger: ".o_tecbase_figures + .o_tecbase_todo:has([data-todo=follow_up])",
            run() {
                const shown = [...this.anchor.querySelectorAll("li")].map((el) => el.innerText.split(/\s+/).join(" ").trim());
                const wanted = window.tecbaseTodo;
                if (shown.join() !== wanted.join()) {
                    throw new Error(`the strip shows ${shown.join(", ")}, not ${wanted.join(", ")}`);
                }
                const [first, strip] = [document.querySelector(".o_tecbase_figure"), this.anchor].map((el) => el.getBoundingClientRect());
                if (first.left !== strip.left || strip.right > window.innerWidth - 16) {
                    throw new Error(`the strip goes from ${strip.left} to ${strip.right}`);
                }
            },
        },
        {
            content: "the page scrolls as one: the cards go out of view and the last journal comes in",
            trigger: JOURNALS,
            async run() {
                const action = document.querySelector(".o_action.o_account_kanban");
                action.scrollTop = action.scrollHeight;
                await new Promise((resolve) => requestAnimationFrame(resolve));
                const box = (el) => el.getBoundingClientRect();
                const first = box(document.querySelector(".o_tecbase_figure")), last = box([...document.querySelectorAll(JOURNALS)].at(-1)), bar = box(document.querySelector(".o_tecbase_title_bar"));
                action.scrollTop = 0;
                if (first.bottom > bar.bottom || last.bottom > window.innerHeight || bar.top < 0) {
                    throw new Error(`after a scroll the first figure card ends at ${first.bottom}, the last journal card at ${last.bottom}, the title bar starts at ${bar.top}`);
                }
            },
        },
        { trigger: "[data-todo=check] button:contains(Review)", run: "click" },
        { content: "the drafts", trigger: ".o_action_manager .o_content:contains(Figure Draft):not(:contains(Figure Late))" },
        back,
        { content: "the Dashboard again", trigger: JOURNALS },
        { trigger: "[data-todo=follow_up] button:contains(Follow up)", run: "click" },
        { content: "the late invoices, by customer", trigger: ".o_action_manager .o_content:contains(Figure Late):not(:contains(Figure Draft))" },
        back,
        { content: "the Dashboard once more", trigger: JOURNALS },
        { trigger: ".o_tecbase_todo [data-todo=check]" },
        {
            content: "the last journal, at the end of the page (run 8 F20)",
            trigger: JOURNALS,
            run() {
                const page = document.querySelector(".o_action.o_account_kanban");
                page.scrollTop = page.scrollHeight;
                window.tecbaseScroll = page.scrollTop;
                if (page.scrollTop < 100) {
                    throw new Error(`the Dashboard scrolls only ${page.scrollTop} px`);
                }
                [...document.querySelectorAll(`${JOURNALS} .o_tecbase_operation_name a`)].at(-1).click();
            },
        },
        back,
        {
            content: "back on the Dashboard, at the same place",
            trigger: ".o_tecbase_todo [data-todo=check]",
            async run() {
                await new Promise((resolve) => setTimeout(resolve, 300));
                const { scrollTop } = document.querySelector(".o_action.o_account_kanban");
                if (Math.abs(scrollTop - window.tecbaseScroll) > 1) {
                    throw new Error(`the scroll is ${scrollTop}, not ${window.tecbaseScroll}`);
                }
            },
        },
        open("account.menu_board_journal_1"),
        {
            content: "from the menu it starts at the top",
            trigger: ".o_tecbase_todo [data-todo=check]",
            async run() {
                await new Promise((resolve) => setTimeout(resolve, 300));
                if (document.querySelector(".o_action.o_account_kanban").scrollTop) {
                    throw new Error("the Dashboard does not start at the top");
                }
            },
        },
        ...dropped("a journal card", `${JOURNALS}:contains(Invoiced by month)`),
        open("account.menu_action_move_out_invoice_type"),
        ...dropped("the list or the board of invoices", ".o_action_manager :is(.o_list_renderer, .o_kanban_renderer)"),
        ...(window.innerWidth > 760 ? [ // a phone shows the accounts as cards
            open("account.menu_action_account_form"),
            {
                content: "the accounts by their type, each group open, beside Odoo's side panel",
                trigger: ".o_action_manager:has(.o_search_panel) .o_list_view:has(.o_group_open)",
                run() {
                    const [all, closed] = [".o_group_header", ".o_group_header:not(.o_group_open)"].map((groups) => document.querySelectorAll(groups).length);
                    if (all < 11 || closed) { // Odoo opens the first 10 by itself
                        throw new Error(`${all} groups, ${closed} of them closed`);
                    }
                },
            },
        ] : []),
    ],
});

// The journal cards (run 8 T-5). The test makes the journals "Card ..." and puts 1,250,000.50 in each amount.
const journal = (name) => `${JOURNALS}:has(.o_tecbase_operation_name a:contains(/^Card ${name}$/))`;
const onCard = (name, run) => ({ content: `the card of ${name}`, trigger: journal(name), run() { run(this.anchor); } });
const same = (what, shown, wanted) => {
    if (shown.join(" | ") !== wanted.join(" | ")) {
        throw new Error(`${what}: ${shown.join(" | ")}, not ${wanted.join(" | ")}`);
    }
};
const words = (el) => el.innerText.split(/\s+/).join(" ").trim();
/** The card's second line, buttons, lines and caption; each line is whole, its amount beside its label and inside the card. */
const card = (name, kind, buttons, lines, caption) => onCard(name, (el) => {
    const visible = (selector) => [...el.querySelectorAll(selector)].filter((part) => part.checkVisibility());
    same(`${name}, its kind`, visible(".o_tecbase_operation_name small").map(words), [kind]);
    const own = visible(".btn:not(.o_dropdown_kanban .btn)");
    same(`${name}, its buttons`, own.map(words), buttons);
    const rows = visible(".row .row");
    same(`${name}, its lines`, rows.map((row) => words(row).replace(/[^\w. ]*1,250,000.50[^\w. ]*/, "M").replace(/\b(RM|USD) ?M|M ?(RM|USD)\b/, "M")), lines);
    const { left, right } = el.getBoundingClientRect();
    for (const part of [...own, ...rows.flatMap((row) => [...row.children])]) {
        const box = part.getBoundingClientRect();
        if (box.left < left + 15 || box.right > right - 12 || part.scrollWidth > Math.ceil(box.width)) {
            throw new Error(`${name}: "${words(part)}" is cut or past the card's side`);
        }
    }
    for (const row of rows.filter((row) => row.children.length > 1)) {
        if (row.children[0].getBoundingClientRect().right > row.children[1].getBoundingClientRect().left) {
            throw new Error(`${name}: "${words(row)}" overlaps`);
        }
    }
    same(`${name}, its graph`, visible("canvas").map(() => "graph").concat(visible(".o_tecbase_graph_note").map(words)), caption ? ["graph", caption] : []);
    for (const canvas of visible("canvas")) {
        const [{ backgroundColor, borderColor }] = window.Chart.getChart(canvas).data.datasets;
        same(`${name}, the graph's colour`, [borderColor ?? backgroundColor], [getComputedStyle(canvas).color]);
    }
});
const dashboard = [open("account.menu_board_journal_1"), { trigger: JOURNALS }];
const list = (wanted, other) => ({ content: `the list with ${wanted}`, trigger: `.o_action_manager .o_content:contains(Card ${wanted}):not(:contains(Card ${other}))` });
registry.category("web_tour.tours").add("tecbase_journal_cards", {
    steps: () => [
        ...dashboard,
        card("Sales", "Sales journal · CRD0", ["New invoice", "Upload"], ["To check 1 M", "Unpaid 1 M", "Late 1 M"], "Invoiced by month"),
        card("Purchases", "Purchase journal · CRD1", ["Upload bills", "New bill"], ["To validate 1 M", "To pay 1 M", "Late 1 M"], "Billed by month"),
        card("Bank", "Bank · CRD2", ["Transactions"], ["Balance M", "Misc. Operations M"], "Balance, last 30 days"),
        card("Cash", "Cash · CRD3", ["Transactions"], ["Balance M"], "Balance, last 30 days"),
        card("Entries", "General · CRD4", ["New entry", "Entries to review"], ["To validate 1"]),
        // Failure path: journals with no entry keep their buttons, and have no graph; a bank without an account asks for its setup.
        card("New Sales", "Sales journal · CRD5", ["New invoice", "Upload"], []),
        card("New Purchases", "Purchase journal · CRD6", ["Upload bills", "New bill"], []),
        card("New Bank", "Bank · CRD7", ["Bank Setup", "Transactions"], []),

        { trigger: `${journal("Sales")} button:contains(New invoice)`, run: "click" },
        { content: "a new invoice in that journal", trigger: ".o_form_view .o_field_widget[name=journal_id] input:value(/Card Sales/)" },
        ...dashboard,
        { trigger: `${journal("Sales")} a:contains(Late)`, run: "click" },
        { ...list("Late", "Draft") },
        ...dashboard,
        { trigger: `${journal("Sales")} .o_dropdown_kanban button`, run: "click" },
        { trigger: ".o-dropdown--menu a:contains(Credit Notes)", run: "click" },
        { ...list("Credit", "Late") },
        ...dashboard,
        { trigger: `${journal("Entries")} button:contains(Entries to review)`, run: "click" },
        { content: "the entries of that journal", trigger: ".o_action_manager .o_content:contains(1,250,000.50)" },
    ],
});

/** Waits until the server has answered the calls of the Dashboard's parts. */
const answered = {
    content: "the figures and the lines to do have answered",
    trigger: JOURNALS,
    async run() {
        const calls = ["tecbase_figures", "tecbase_todo"];
        while (!calls.every((call) => performance.getEntriesByType("resource").some((entry) => entry.name.includes(call) && entry.responseEnd))) {
            await new Promise((resolve) => setTimeout(resolve, 50));
        }
        await new Promise((resolve) => setTimeout(resolve, 300)); // an error dialog would show by now
    },
};
registry.category("web_tour.tours").add("tecbase_dashboard_nothing_to_do", {
    steps: () => [
        open("account.menu_board_journal_1"),
        answered,
        { content: "the cards, and no strip", trigger: "body:not(:has(.o_tecbase_todo)) .o_tecbase_figures [data-figure=cash]" },
    ],
});
registry.category("web_tour.tours").add("tecbase_dashboard_failed", {
    steps: () => [
        open("account.menu_board_journal_1"),
        answered,
        { content: "the journal cards, and no error dialog", trigger: `body:not(:has(.o_tecbase_figures, .o_tecbase_todo, .o_error_dialog, .modal)) ${JOURNALS}` },
    ],
});

// My Expenses (run 8 D9): Odoo's three amounts as cards; a click sets Odoo's filter in place of the one before. The test makes 42, 180, 300 approved and 500 posted, and 700 of a company card.
const expenses = (shown, ...others) => ({ content: `only ${shown}`, trigger: `.o_action_manager .o_content:contains(${shown})${others.map((name) => `:not(:contains(${name}))`).join("")}` });
const amount = (key, value) => ({ content: `${key}: ${value}`, trigger: `button[data-figure=${key}] strong:contains(/\\b${value}\\.00/)` });
/** "New expense" is the first and the only blue button; a phone has the second one in its menu (run 8 F9). */
const newExpense = {
    content: "New expense, then Upload",
    trigger: ".o_control_panel_main_buttons:contains(New expense)",
    run() {
        const buttons = [...this.anchor.querySelectorAll("button")].filter((el) => el.checkVisibility() && words(el));
        same("the buttons", buttons.map((el) => `${words(el)}${el.matches(".btn-primary") ? ", blue" : ""}`), window.innerWidth > 760 ? ["New expense, blue", "Upload"] : ["New expense, blue"]);
    },
};
registry.category("web_tour.tours").add("tecbase_expense_cards", {
    steps: () => [
        open("hr_expense.menu_hr_expense_my_expenses_all"),
        amount("draft", 42),
        amount("submitted", 180),
        amount("approved", 800),
        {
            content: "three cards with Odoo's names, and not Odoo's own bar",
            trigger: "body:not(:has(.o_expense_container)) .o_tecbase_figures",
            run() {
                same("the cards", [...this.anchor.querySelectorAll(".o_tecbase_figure > span")].map(words), ["To Submit", "Waiting Approval", "Waiting Reimbursement"]);
                if (window.innerWidth > 760) { // a phone shows the expenses as cards
                    same("the columns", [...document.querySelectorAll("th.o_column_sortable[data-name]")].map(words), ["Description", "Date", "Category", "Paid by", "Status", "Total"]);
                }
            },
        },
        newExpense,
        { content: "a file over the own expenses", trigger: ".o_action_manager .o_content:contains(Card Taxi):contains(Card Hotel):contains(Card Flight)", run() { fileEvent(this.anchor, "dragover"); } },
        { content: "its drop makes an expense", trigger: ".o_dropzone", run() { fileEvent(document.querySelector(".o_action_manager .o_content"), "dragleave"); } },
        { trigger: "body:not(:has(.o_dropzone))" },
        { trigger: "button[data-figure=draft]", run: "click" },
        expenses("Card Taxi", "Card Hotel", "Card Flight"),
        { trigger: "button[data-figure=submitted]", run: "click" },
        expenses("Card Hotel", "Card Taxi", "Card Flight"),
        amount("submitted", 180),
        {
            content: "the other cards keep their full amounts (run 8 D17)",
            trigger: "button[data-figure=draft]",
            async run() {
                await new Promise((resolve) => setTimeout(resolve, 700)); // the figures of the search would be there by now
                same("the cards", [...document.querySelectorAll(".o_tecbase_figure strong")].map((el) => el.innerText.match(/[\d,.]+/)[0]), ["42.00", "180.00", "800.00"]);
            },
        },
        { trigger: "button[data-figure=approved]", run: "click" },
        expenses("Card Flight", "Card Taxi", "Card Hotel", "Card Lunch"),
        { content: "the posted one too", trigger: ".o_action_manager .o_content:contains(Card Dinner)" },
        ...(window.innerWidth > 760 ? [{ content: "the list's total is the card's amount", trigger: ".o_list_view tfoot .o_list_number:contains(/\\b800\\.00/)" }] : []), // a phone shows cards
        // A managers' list takes no file (run 8 F19): the test counts the expenses.
        open("tecbase.menu_expenses_to_approve"),
        {
            content: "a file over an expense to approve, and its drop: nothing",
            trigger: `.o_action_manager ${window.innerWidth > 760 ? ".o_data_row" : ".o_kanban_record"}:contains(Card Hotel)`,
            async run() {
                fileEvent(this.anchor, "dragover");
                await new Promise((resolve) => setTimeout(resolve, 200));
                const sheet = document.querySelector(".o_dropzone");
                const { defaultPrevented } = fileEvent(this.anchor, "drop");
                await new Promise((resolve) => setTimeout(resolve, 1500)); // an upload would open its new expense by now
                if (sheet || !defaultPrevented) {
                    throw new Error(sheet ? "the sheet for a drop shows on To Approve" : "the browser opens the file");
                }
            },
        },
        { content: "still the list", trigger: ".o_tecbase_title_page:contains(To Approve)" },
        // Odoo's amounts are the user's own, and this list has everyone's (run 8 F1).
        open("tecbase.menu_account_employee_expenses"),
        { trigger: ".o_tecbase_title_page:contains(Employee Expenses)" },
        { content: "the list", trigger: ".o_action_manager .o_content:contains(Card Flight)" },
        { content: "no cards, and not Odoo's bar", trigger: "body:not(:has(.o_tecbase_figures, .o_expense_container))" },
        newExpense,
        ...(window.innerWidth > 760 ? [
            open("tecbase.menu_expenses_all"),
            {
                content: "a category, without its code",
                trigger: ".o_list_view:has(th[data-name=product_id]:contains(Category)) .o_data_row:contains(Card Taxi) [name=product_id]",
                run() { same("the category", [words(this.anchor)], ["Card Travel"]); },
            },
            { trigger: ".o_searchview_dropdown_toggler", run: "click" },
            { trigger: ".o_group_by_menu .o_menu_item:contains(/^Category$/)", run: "click" },
            { content: "by category, without its code", trigger: ".o_group_header:contains(Card Travel):not(:contains(XTRV))" },
            { trigger: ".o_group_header:contains(Card Travel)", run: "click" },
            { trigger: ".o_data_row:contains(Card Taxi) [name=name]", run: "click" },
            { content: "the form too", trigger: ".o_form_view .o_form_label[for^=product_id]:contains(Category)" },
            { trigger: ".o_form_view [name=product_id] input:value(/^Card Travel$/)" },
        ] : []),
    ],
});

// The managers' lists with nothing to do (run 8 F9, F12): what waits, and no button that makes an expense.
registry.category("web_tour.tours").add("tecbase_expense_steps", {
    steps: () =>
        [["to_approve", "Nothing to approve"], ["to_post", "Nothing to post"], ["to_pay", "Nothing to pay"], ["all", "No expenses found"]].flatMap(([step, text]) => [
            open(`tecbase.menu_expenses_${step}`),
            { content: text, trigger: `.o_view_nocontent:contains(/^${text}$/)` },
            { content: "no New, Upload or Scan", trigger: "body:not(:has(.o_button_upload_expense, .o_list_button_add, .o-kanban-button-new))" },
        ]),
});

registry.category("web_tour.tours").add("tecbase_figure_cards_failed", {
    steps: () => [
        open("crm.menu_crm_opportunities"),
        { trigger: ".o_kanban_record:contains(Figure Mine)" },
        {
            content: "the figures have failed",
            trigger: "body",
            async run() {
                while (!performance.getEntriesByType("resource").some((entry) => entry.name.includes("tecbase_figures") && entry.responseEnd)) {
                    await new Promise((resolve) => setTimeout(resolve, 50));
                }
                await new Promise((resolve) => setTimeout(resolve, 300)); // an error dialog would show by now
            },
        },
        { content: "no cards, no error dialog", trigger: "body:not(:has(.o_tecbase_figures, .o_error_dialog, .modal)) .o_kanban_view" },
        { content: "the screen works", trigger: ".o_searchview_facet:contains(My Opportunities) .o_facet_remove", run: "click" },
        { trigger: "body:not(:has(.o_error_dialog)) .o_kanban_record:contains(Figure Free)" },
    ],
});
