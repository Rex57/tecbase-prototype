import { queryAllTexts } from "@odoo/hoot-dom";
import { registry } from "@web/core/registry";

const BAR = ".o_tecbase_title_bar";

/** A step that waits for the trail of the title bar: ["Sales", "Customers"]. */
const trail = (names) => ({
    content: `the title bar: ${names.join(" > ")}`,
    trigger: `${BAR} .o_tecbase_title_page:contains(${names.at(-1)})`,
    async run() {
        const end = Date.now() + 5000;
        while (queryAllTexts(`${BAR} li`).join(" > ") !== names.join(" > ")) {
            if (Date.now() > end) {
                throw new Error(`the title bar shows "${queryAllTexts(`${BAR} li`).join(" > ")}", not "${names.join(" > ")}"`);
            }
            await new Promise((resolve) => setTimeout(resolve, 50));
        }
    },
});

registry.category("web_tour.tours").add("tecbase_title_bar_steps", {
    steps: () => {
        const { customer, order, name } = window.tecbaseTrail || {};
        // On Odoo's full page, as a user has it without the Pop-up (the module tecbase_form_dialog).
        const fullPage = (model, id) => () => odoo.__WOWL_DEBUG__.root.env.services.action.doAction({ type: "ir.actions.act_window", res_model: model, res_id: id, views: [[false, "form"]] });
        const searchKept = { content: "the customers with the search kept", trigger: ".o_searchview_facet:contains(Trail Cust)" };
        return [
            { content: "the Apps home has no title bar", trigger: `.o_tecbase_apps_home .ah-tile[data-menu-xmlid='sale.sale_menu_root']`, run: "click" },
            trail(["Sales", "Quotations"]),
            { trigger: ".o_menu_sections button[data-menu-xmlid='sale.sale_order_menu']", run: "click" },
            { trigger: ".o-dropdown--menu [data-menu-xmlid='sale.res_partner_menu']", run: "click" },
            trail(["Sales", "Customers"]),
            { trigger: ".o_searchview_input", run: "edit Trail Cust" },
            { trigger: ".o_searchview_autocomplete .o-dropdown-item:first", run: "click" },
            searchKept,
            { trigger: ".o_data_row .o_data_cell:contains(Trail Customer)", run: fullPage("res.partner", customer) },
            trail(["Sales", "Customers", "Trail Customer"]),
            { content: "its quotations", trigger: ".oe_stat_button:contains(Sales)", run: "click" },
            trail(["Sales", "Customers", "Trail Customer", "Quotations and Sales"]),
            { trigger: `.o_data_row .o_data_cell:contains(${name})`, run: fullPage("sale.order", order) },
            trail(["Sales", "Customers", "Trail Customer", "Quotations and Sales", name]),
            { content: "a step back", trigger: `${BAR} .breadcrumb-item a:contains(Trail Customer)`, run: "click" },
            trail(["Sales", "Customers", "Trail Customer"]),
            { content: "Odoo's back shortcut", trigger: ".o_form_view", run: "press alt+b" },
            trail(["Sales", "Customers"]),
            searchKept,
            { content: "the app", trigger: `${BAR} .o_tecbase_title_app a`, run: "click" },
            trail(["Sales", "Quotations"]),
            { trigger: ".o_main_navbar .o_tecbase_app_switcher", run: "click" },
            { content: "the Apps home again, with no title bar", trigger: `body:not(:has(${BAR})) .o_tecbase_apps_home` },
        ];
    },
});

// Failure path: an action that no menu opens has Odoo's own name.
registry.category("web_tour.tours").add("tecbase_title_bar_no_menu", {
    steps: () => [
        {
            trigger: ".o_tecbase_apps_home",
            run: () =>
                odoo.__WOWL_DEBUG__.root.env.services.action.doAction({ type: "ir.actions.act_window", name: "Loose Page", res_model: "res.partner", views: [[false, "list"]] }),
        },
        { trigger: `${BAR} .o_tecbase_title_page:contains(Loose Page)` },
        { trigger: "body:not(:has(.o_error_dialog)) .o_list_view .o_data_row" },
    ],
});

registry.category("web_tour.tours").add("tecbase_title_bar_address", {
    steps: () => [
        { trigger: `${BAR} .o_tecbase_title_page:contains(Trail Customer)` },
        { trigger: "body:not(:has(.o_error_dialog)) .o_form_view" },
    ],
});

// At 390 a long name is cut with dots: in the title bar and in the list bar, with nothing past the screen's edge.
registry.category("web_tour.tours").add("tecbase_title_bar_long_name", {
    steps: () => [
        {
            trigger: `${BAR} h1:contains(A Customer With A Very Long Name)`,
            run() {
                const title = this.anchor;
                if (title.scrollWidth <= title.clientWidth || getComputedStyle(title).textOverflow !== "ellipsis") {
                    throw new Error("the long name is not cut with dots");
                }
                const past = [...document.querySelectorAll(`${BAR}, ${BAR} *, .o_control_panel, .o_control_panel *`)].filter((el) => el.checkVisibility() && el.getBoundingClientRect().right > window.innerWidth + 1 && !el.closest(".o_last_breadcrumb_item"));
                if (past.length) {
                    throw new Error(`past the screen's edge: ${past.map((el) => el.className).join(", ")}`);
                }
            },
        },
    ],
});
