import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("tecbase_kitchen_empty", {
    steps: () => [
        { content: "the tile", trigger: ".ah-group:has(h2:contains(Sales)) .ah-tile[data-menu-xmlid='tecbase_kitchen.menu_root']:has(img.ah-icon)", run: "click" },
        { content: "the app in the top bar", trigger: ".o_main_navbar .o_menu_brand:contains(Kitchen Display)" },
        { content: "To prepare", trigger: ".tk-column:has(h2:contains(/^To prepare/)):contains(Nothing to prepare.)" },
        { content: "Ready to serve", trigger: ".tk-column:has(h2:contains(/^Ready to serve/)):contains(Nothing waiting at the pass.)" },
        { content: "Served", trigger: ".tk-column:has(h2:contains(/^Served/)):contains(Nothing served yet.)" },
    ],
});
