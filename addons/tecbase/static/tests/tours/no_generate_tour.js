import { registry } from "@web/core/registry";

// Run 7 D17: no "Generate" button (Odoo's paid lead service) in the CRM; the import stays in the gear menu.
function steps() {
    return [
        {
            content: "the screen is drawn: a New button",
            trigger: ".o_control_panel_main_buttons button.o-kanban-button-new, .o_control_panel_main_buttons .o_list_button_add",
        },
        {
            content: "no Generate button",
            trigger: ".o_control_panel_main_buttons",
            run() {
                const found = [...document.querySelectorAll(".o_control_panel button")].some((b) => b.textContent.trim() === "Generate");
                if (found) {
                    throw new Error("the Generate button is shown");
                }
            },
        },
        { content: "open the gear menu", trigger: ".o_control_panel .o_cp_action_menus .dropdown-toggle", run: "click" },
        { content: "the import is there", trigger: ".o_import_menu" },
    ];
}

registry.category("web_tour.tours").add("tecbase_no_generate", { steps });
