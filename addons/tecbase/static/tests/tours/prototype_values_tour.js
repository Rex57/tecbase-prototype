import { waitUntil } from "@odoo/hoot-dom";
import { rpcBus } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";
import { VALUES, valueFailures } from "@tecbase/../tests/prototype_values";
import { animationsEnd } from "@tecbase/../tests/wait_content";

// The value table (run 8a, D8): each screen that a row names opens, and the parts on it have the prototype's values in the
// mode of the page. The test gives the mode and the records (window.tecbaseValues: mode, screens, menus, quotation, order, lead).
const services = () => odoo.__WOWL_DEBUG__.root.env.services;
const form = (model, id) => services().action.doAction({ type: "ir.actions.act_window", res_model: model, res_id: id, views: [[false, "form"]] });
const SCREENS = {
    form: { open: ({ quotation }) => form("sale.order", quotation), shown: ".o_form_view .o_field_x2many_list_row_add" },
    list: { open: ({ menus }) => services().menu.selectMenu(menus.quotations), shown: ".o_list_view .o_data_row" },
    search: {
        async open({ menus }) {
            await services().menu.selectMenu(menus.quotations);
            document.querySelector(".o_searchview_dropdown_toggler").click();
        },
        shown: ".o_search_bar_menu .o_menu_item",
    },
    selected: {
        async open({ menus }) {
            // Odoo shows a list from its cache and loads it again, which unticks the row: so without the cache.
            rpcBus.trigger("CLEAR-CACHES");
            await services().menu.selectMenu(menus.quotations);
            await waitUntil(() => {
                const tick = document.querySelector(".o_data_row .o_list_record_selector input");
                if (tick?.checked === false) {
                    tick.click();
                }
                return document.querySelector(".o_selection_box");
            }, { timeout: 10000 });
        },
        shown: ".o_selection_box",
    },
    menu: {
        async open({ menus }) {
            await services().menu.selectMenu(menus.quotations);
            document.querySelector(".o_menu_sections .o-dropdown").click();
        },
        shown: ".o-dropdown--menu .dropdown-item",
    },
    lead: { open: ({ lead }) => form("crm.lead", lead), shown: ".o_form_view .o-mail-Message-body.o-note" },
    composer: {
        async open({ lead }) {
            await form("crm.lead", lead);
            await waitUntil(() => document.querySelector(".o-mail-Chatter-sendMessage"), { timeout: 10000 });
            document.querySelector(".o-mail-Chatter-sendMessage").click();
        },
        shown: ".o-mail-Composer-input",
    },
    pipeline: {
        async open({ menus }) {
            await services().menu.selectMenu(menus.pipeline);
            await waitUntil(() => document.querySelector("[data-figure]"), { timeout: 10000 }); // they come after the screen
        },
        shown: ".o_kanban_record .text-danger",
    },
    tills: { open: ({ menus }) => services().menu.selectMenu(menus.tills), shown: ".o_pos_kanban .o_kanban_record" },
    operations: { open: ({ menus }) => services().menu.selectMenu(menus.operations), shown: ".o_stock_kanban .o_kanban_record" },
    popup: {
        async open({ menus }) {
            await services().menu.selectMenu(menus.pipeline);
            await waitUntil(() => document.querySelector(".o_kanban_record"), { timeout: 10000 });
            document.querySelector(".o_kanban_record").click();
        },
        shown: ".o_tecbase_popup .o-mail-Message-body",
    },
    order: { open: ({ order }) => form("sale.order", order), shown: ".o_form_view .o_field_widget[name=date_order]" },
    orderPopup: {
        async open({ menus }) {
            await services().menu.selectMenu(menus.orders);
            await waitUntil(() => document.querySelector(".o_data_row td[name=name]"), { timeout: 10000 });
            document.querySelector(".o_data_row td[name=name]").click();
        },
        shown: ".o_tecbase_popup .o_field_widget[name=date_order]",
    },
    // Mark Lost: a wizard with a primary and a secondary button. The last screen, as it stays open.
    dialog: { open: ({ lead }) => services().action.doAction("crm.crm_lead_lost_action", { additionalContext: { active_model: "crm.lead", active_id: lead, active_ids: [lead] } }), shown: ".modal .modal-footer .btn-primary" },
};

registry.category("web_tour.tours").add("tecbase_prototype_values", {
    steps: () => [
        {
            content: "every part has the prototype's value",
            trigger: ".o_main_navbar",
            timeout: 60000,
            async run() {
                const { mode, screens } = window.tecbaseValues;
                const dark = Boolean(document.querySelector("[href*='web.assets_web_dark'], [src*='web.assets_web_dark']"));
                if (dark !== (mode === "dark")) {
                    throw new Error(`the test asks for "${mode}" but the page is in ${dark ? "dark" : "light"}`);
                }
                const failures = [];
                for (const screen of screens || Object.keys(SCREENS).filter((name) => !/popup/i.test(name))) {
                    const { open, shown } = SCREENS[screen];
                    await open(window.tecbaseValues);
                    await waitUntil(() => document.querySelector(shown), { timeout: 10000 });
                    await animationsEnd();
                    failures.push(...valueFailures(VALUES.filter((row) => row.screen === screen), mode));
                }
                if (failures.length) {
                    throw new Error(`${failures.length} values in ${mode} are not the prototype's:\n${failures.join("\n")}`);
                }
            },
        },
    ],
});
