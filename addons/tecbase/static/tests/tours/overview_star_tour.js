import { registry } from "@web/core/registry";

// Run 7 D7: a click on an Overview card's star marks the operation type as the user's favourite; it stays after a reload;
// a second click takes it off.
const STAR = ".o_stock_kanban .o_kanban_record:contains(Screen Receipts) .o_field_boolean_favorite .o_favorite";
const open = {
    content: "open Inventory > Overview",
    trigger: ".o_main_navbar",
    async run() {
        const { menu } = odoo.__WOWL_DEBUG__.root.env.services;
        await menu.selectMenu(menu.getAll().find((m) => m.xmlid === "stock.stock_picking_type_menu").id);
    },
};

registry.category("web_tour.tours").add("tecbase_overview_star", {
    steps: () => [
        open,
        { content: "mark the favourite", trigger: `${STAR}:has(i:not(.oi-filled))`, run: "click" },
        { trigger: `${STAR}:has(i.oi-filled)` },
        { content: "load the page again", trigger: "body", run: () => location.reload(), expectUnloadPage: true },
        open,
        { content: "take the favourite off", trigger: `${STAR}:has(i.oi-filled)`, run: "click" },
        { trigger: `${STAR}:has(i:not(.oi-filled))` },
    ],
});
