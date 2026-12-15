import { registry } from "@web/core/registry";

// The top bar (run 8a T-6).
const PAGE = ".o_tecbase_title_page";
const REGISTER = ".o_menu_sections [data-menu-xmlid='tecbase.menu_pos_register']";
const openPos = { trigger: ".o_tecbase_apps_home .ah-tile[data-menu-xmlid='point_of_sale.menu_point_root']", run: "click" };

registry.category("web_tour.tours").add("tecbase_top_bar_search", {
    steps: () => [
        { content: "the first screen is there: when it comes, Odoo closes an open dialog", trigger: ".o_tecbase_apps_home .ah-tile" },
        { trigger: ".o_main_navbar .o_tecbase_search_button", run: "click" },
        { content: "Odoo's search, at its menus", trigger: ".o_command_palette .o_namespace:contains(/)" },
        { trigger: ".o_command_palette input", run: "fill lost reasons" },
        { trigger: ".o_command_palette .o_command:contains(Lost Reasons)", run: "click" },
        { trigger: `${PAGE}:contains(Lost Reasons)` },
        { trigger: ".o_list_view" },
    ],
});

registry.category("web_tour.tours").add("tecbase_register_one_till", {
    steps: () => [openPos, { trigger: REGISTER, run: "click", expectUnloadPage: true }, { content: "the till", trigger: ".pos .pos-topheader, .pos .opening-control" }],
});

registry.category("web_tour.tours").add("tecbase_register_two_tills", {
    steps: () => [
        openPos,
        { trigger: ".o_menu_sections button[data-menu-xmlid='point_of_sale.menu_point_of_sale']", run: "click" },
        { trigger: ".o-dropdown--menu .dropdown-item:contains(Sessions)", run: "click" },
        { trigger: `${PAGE}:contains(Sessions)` },
        { trigger: REGISTER, run: "click" },
        { content: "the dashboard, with its own name", trigger: `${PAGE}:contains(Dashboard)` },
        { trigger: ".o_pos_kanban .o_kanban_record:contains(Second Till)" },
        { content: "the line is on Dashboard", trigger: ".o_menu_sections .o_tecbase_current[data-menu-xmlid='point_of_sale.menu_pos_dashboard']" },
    ],
});

// Failure path: no till rights.
registry.category("web_tour.tours").add("tecbase_register_no_rights", {
    steps: () => [
        { trigger: ".o_tecbase_apps_home .ah-tile[data-menu-xmlid='contacts.menu_contacts']" },
        { trigger: "body:not(:has(.ah-tile[data-menu-xmlid='point_of_sale.menu_point_root']))" },
        { trigger: ".o_main_navbar .o_tecbase_search_button", run: "click" },
        { trigger: ".o_command_palette input", run: "fill Register" },
        { trigger: ".o_command_palette:not(:has(.o_command:contains(Point of Sale)))" },
        { trigger: ".o_command_palette .o_command_palette_listbox_empty" },
    ],
});
