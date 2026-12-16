import { registry } from "@web/core/registry";

// Run 8a T-8: the cards of the Point of Sale dashboard and of the Inventory overview (tests/test_cards.py).
const open = (xmlid) => ({
    content: `open ${xmlid}`,
    trigger: ".o_main_navbar",
    async run() {
        const { menu } = odoo.__WOWL_DEBUG__.root.env.services;
        await menu.selectMenu(menu.getAll().find((m) => m.xmlid === xmlid));
    },
});
const shown = (...parts) => ({ content: parts.join(" "), trigger: `body:not(:has(.o_error_dialog)) ${parts.join(" ")}` });
const click = (trigger) => ({ trigger, run: "click" });

registry.category("web_tour.tours").add("tecbase_till_card", {
    steps: () => [
        open("point_of_sale.menu_pos_dashboard"),
        shown(".o_pos_kanban .o_kanban_record:contains(Card Till)", "[data-line=status]:contains(Closed)"),
        shown("[data-figure=session]"),
        { ...click(".o_kanban_record:contains(Card Till) button:contains(/^Open register$/)"), expectUnloadPage: true },
        { content: "the till opens", trigger: ".pos .modal:contains(Opening control)" },
    ],
});

const OVERVIEW = "stock.stock_picking_type_menu";
const CARD = ".o_stock_kanban .o_kanban_record:contains(Card Receipts)";
/** A click on a link of the card opens the list with its transfer, and without the other one. */
const opens = (link, transfer, other) => [
    open(OVERVIEW),
    click(`${CARD} ${link}`),
    shown(`.o_list_view:not(:has(.o_data_row:contains(${other})))`, `.o_data_row:contains(${transfer})`),
];
const warehouse = (name) => `.o_tecbase_overview_filters [role=group] button:contains(${name})`;
const ready = (value) => shown(`.o_tecbase_figures [data-figure=ready] strong:contains(/^${value}$/)`);

registry.category("web_tour.tours").add("tecbase_overview_cards", {
    steps: () => [
        ...opens("button:contains(3 To process)", "CARD/READY", "CARD/WAITING"),
        ...opens("a:contains(1 Waiting)", "CARD/WAITING", "CARD/READY"),
        ...opens("a:contains(1 Late)", "CARD/LATE", "CARD/READY"),
        ...opens("a:contains(1 Back orders)", "CARD/BACK", "CARD/READY"),
        ...opens("a:contains(1 Batches)", "Card Batch", "CARD/READY"),

        open(OVERVIEW),
        shown(`${warehouse("All")}[aria-pressed=true]`),
        click(warehouse("Card Van")),
        shown(`${warehouse("Card Van")}[aria-pressed=true]`),
        shown(".o_searchview_facet:contains(Card Van)"),
        shown(".o_stock_kanban:not(:has(.o_kanban_record:contains(Card Receipts)))", ".o_kanban_record:contains(Card Van):contains(Nothing to do):contains(No exceptions)"),
        ready(0),
        click(warehouse("Card House")), // in place of the other one
        shown(`${warehouse("Card Van")}[aria-pressed=false]`),
        shown(".o_stock_kanban:not(:has(.o_kanban_record:contains(Card Van)))", ".o_kanban_record:contains(Card Receipts)"),
        ready(3),
        click(".o_tecbase_favourites"),
        shown(".o_tecbase_favourites[aria-pressed=true]"),
        shown(".o_stock_kanban:not(:has(.o_kanban_record:contains(Card Receipts)))", ".o_kanban_record:contains(Card Deliveries)"),
        ready(0),
        click(".o_tecbase_favourites"),
        shown(CARD),
        click(warehouse("All")),
        shown(".o_action:not(:has(.o_searchview_facet))", ".o_kanban_record:contains(Card Van)"),

        click(".o_kanban_record:contains(Card Deliveries) button:contains(New)"),
        shown(".o_form_view [name=picking_type_id] input:value(/Card Deliveries/)"),
        open(OVERVIEW),
        click(".o_tecbase_new_operation_type"),
        shown(".o_form_view [name=sequence_code]"),
    ],
});

registry.category("web_tour.tours").add("tecbase_overview_one_warehouse", {
    steps: () => [
        open(OVERVIEW),
        shown(".o_stock_kanban .o_kanban_record:contains(Nothing to do)"),
        shown("[data-figure=waiting]"),
        {
            content: "the buttons have their answers from the server",
            trigger: ".o_tecbase_favourites",
            async run() {
                while (!performance.getEntriesByType("resource").some((entry) => entry.name.includes("stock.warehouse/search_read") && entry.responseEnd)) {
                    await new Promise((resolve) => setTimeout(resolve, 50));
                }
                await new Promise((resolve) => setTimeout(resolve, 300));
            },
        },
        shown(".o_tecbase_overview_filters:not(:has([role=group], .o_tecbase_new_operation_type))"),
    ],
});
