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
