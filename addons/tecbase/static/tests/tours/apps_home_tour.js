import { registry } from "@web/core/registry";

// The Apps home (T-1): the greeting, one heading per group with its number of apps, a tile per app.
registry.category("web_tour.tours").add("tecbase_apps_home", {
    steps: () => [
        { content: "the greeting with the first name", trigger: ".o_tecbase_apps_home .ah-hero h2:contains(Aisha)" },
        { content: "Sales: 3 apps", trigger: ".ah-group:has(h2:contains(Sales)) header small:contains(3 apps)" },
        { content: "Customers: 1 app", trigger: ".ah-group:has(h2:contains(Customers)) header small:contains(1 app)" },
        { content: "Supply chain: 2 apps", trigger: ".ah-group:has(h2:contains(Supply chain)) header small:contains(2 apps)" },
        { content: "Finance: 2 apps", trigger: ".ah-group:has(h2:contains(Finance)) header small:contains(2 apps)" },
        { content: "Other: 1 app", trigger: ".ah-group:has(h2:contains(Other)) header small:contains(1 app)" },
        { content: "a tile with its icon and name", trigger: ".ah-tile:has(img.ah-icon) .ah-name:contains(Point of Sale)" },
        { content: "a tile's count lines", trigger: ".ah-tile[data-menu-xmlid='crm.crm_menu_root'] .ah-facts span:contains(1 open opportunity)" },
        { content: "the line that needs action has the warning class", trigger: ".ah-tile[data-menu-xmlid='crm.crm_menu_root'] .ah-facts .is-warn:contains(1 with an overdue activity)" },
        { content: "the Sales tile", trigger: ".ah-tile[data-menu-xmlid='sale.sale_menu_root']", run: "click" },
        { content: "the Sales app opens", trigger: ".o_main_navbar .o_menu_brand:contains(Sales)" },
        { content: "its quotations", trigger: ".o_action_manager .o_view_controller" },
    ],
});
