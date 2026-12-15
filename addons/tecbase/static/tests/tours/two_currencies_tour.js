import { registry } from "@web/core/registry";

// Run 8a D13, the failure path: a list with two currencies converts them for its total; it never adds them as one amount.
registry.category("web_tour.tours").add("tecbase_two_currencies", {
    steps: () => [
        {
            content: "open the quotations",
            trigger: ".o_main_navbar",
            run: () => odoo.__WOWL_DEBUG__.root.env.services.menu.selectMenu(window.tecbaseList.menu),
        },
        { trigger: ".o_data_row:contains(Two Currencies) [name=amount_total]:contains(TBX)" },
        { content: "125 in the company's currency", trigger: ".o_list_table tfoot .o_list_number:contains(125.00)" },
        {
            trigger: ".o_list_table tfoot:not(:contains(200.00))",
        },
    ],
});
