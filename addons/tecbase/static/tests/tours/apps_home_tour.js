import { waitUntil } from "@odoo/hoot-dom";
import { registry } from "@web/core/registry";

// The Apps home (T-1): the greeting, one heading per group with its number of apps, a tile per app.
registry.category("web_tour.tours").add("tecbase_apps_home", {
    steps: () => [
        { content: "the greeting with the first name", trigger: ".o_tecbase_apps_home .ah-hero h2:contains(Aisha)" },
        { content: "a page load of the Apps home: no app name, no app menus", trigger: ".o_main_navbar:not(:has(.o_menu_brand, .o_menu_sections .dropdown-toggle, .o_menu_sections .dropdown-item))" },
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

// D3: "Add or remove apps" opens the TecBase apps switches in Settings; only users with Settings rights see it.
registry.category("web_tour.tours").add("tecbase_apps_home_edit_apps", {
    steps: () => [
        { content: "the tile", trigger: ".o_tecbase_apps_home .ah-tile.is-add:contains(Add or remove apps)", run: "click" },
        { content: "the TecBase apps block", trigger: ".o_settings_container:has(.o_field_widget[name=tecbase_app_point_of_sale])" },
        { content: "its title", trigger: "h2:contains(TecBase apps)" },
    ],
});

registry.category("web_tour.tours").add("tecbase_apps_home_no_edit_apps", {
    steps: () => [
        { content: "the Apps home has loaded", trigger: ".o_tecbase_apps_home .ah-group .ah-tile" },
        { content: "no Add or remove apps tile", trigger: ".o_tecbase_apps_home:not(:has(.ah-tile.is-add))" },
    ],
});

// Run 8a T-4: the picture of each app is loaded and is TecBase's own: the Apps home, the top bar (wide), the Menu sheet (phone).
async function checkIcons(selector, count) {
    await waitUntil(() => document.querySelectorAll(selector).length === count, { timeout: 10000 });
    const icons = [...document.querySelectorAll(selector)];
    await waitUntil(() => icons.every((img) => img.complete), { timeout: 10000 });
    for (const img of icons) {
        const type = (await fetch(img.src)).headers.get("content-type");
        if (!img.naturalWidth || !type.startsWith("image/svg+xml")) {
            throw new Error(`${selector}: ${img.src} is ${img.naturalWidth} px wide, ${type}`);
        }
    }
}
registry.category("web_tour.tours").add("tecbase_app_icons", {
    steps: () => [
        { content: "the nine tiles", trigger: ".ah-tile .ah-name:contains(Employees)", run: () => checkIcons(".ah-tile:not(.is-add) img.ah-icon", 9) },
        ...(window.innerWidth < 768
            ? [
                  { trigger: ".o_menu_toggle", run: "click" },
                  { content: "the Menu sheet", trigger: ".o_tecbase_menu_sheet button:contains(Employees)", run: () => checkIcons(".o_tecbase_menu_sheet button img", 9) },
              ]
            : [
                  {
                      content: "each app's picture in the top bar",
                      trigger: ".o_main_navbar",
                      timeout: 60000,
                      async run() {
                          const { menu } = odoo.__WOWL_DEBUG__.root.env.services;
                          const left = ["mail.menu_root_discuss", "calendar.mail_menu_calendar", "spreadsheet_dashboard.spreadsheet_dashboard_menu_root"];
                          for (const app of menu.getApps().filter(({ xmlid }) => !left.includes(xmlid))) {
                              await menu.selectMenu(app);
                              await waitUntil(() => document.querySelector(".o_menu_brand")?.dataset.menuXmlid === app.xmlid, { timeout: 10000 });
                              await checkIcons(".o_menu_brand img", 1);
                          }
                      },
                  },
              ]),
    ],
});
