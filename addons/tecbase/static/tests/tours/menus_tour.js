import { registry } from "@web/core/registry";

// D2: Sales > To invoice > Orders to invoice opens the sales orders with Odoo's "To Invoice" filter on.
registry.category("web_tour.tours").add("tecbase_orders_to_invoice", {
    steps: () => [
        {
            content: "open Orders to invoice",
            trigger: ".o_main_navbar",
            async run() {
                const menu = odoo.__WOWL_DEBUG__.root.env.services.menu;
                await menu.selectMenu(menu.getAll().find((m) => m.xmlid === "tecbase.menu_sale_to_invoice_orders").id);
            },
        },
        { content: "the sales orders list", trigger: ".o_list_view .o_list_table" },
        { content: "with the To Invoice facet", trigger: ".o_searchview_facet:contains(To Invoice)" },
        { content: "and no other facet", trigger: ".o_searchview:not(:has(.o_searchview_facet:not(:contains(To Invoice))))" },
    ],
});
