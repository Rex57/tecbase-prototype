import { registry } from "@web/core/registry";

// Run 8b D6 (TestAddLine.test_popup): "+ Add a line" does what New does: the Pop-up, or a line in place.
registry.category("web_tour.tours").add("tecbase_add_line", {
    steps: () => [
        { content: "a row of Product Tags", trigger: ".o_list_view .o_data_row td[name=name]:contains(Line Tag)", run: "click" },
        { content: "it opens in the Pop-up, as before", trigger: ".o_dialog .o_form_view .o_field_widget[name=name] input:value(Line Tag)" },
        { content: "X", trigger: ".o_dialog .modal-header .btn-close", run: "click" },
        { trigger: "body:not(:has(.o_dialog))" },
        { content: "Add a line", trigger: ".o_list_view .o_data_row + .o_tecbase_add_line:not(:has(~ .o_data_row)) button", run: "click" },
        { content: "a new tag in the Pop-up", trigger: ".o_dialog .o_form_view .o_field_widget[name=name] input", run: "edit Line New Tag" },
        { content: "X saves it", trigger: ".o_dialog .modal-header .btn-close", run: "click" },
        { content: "the list has it", trigger: "body:not(:has(.o_dialog)) .o_list_view .o_data_row td[name=name]:contains(Line New Tag)" },
        {
            content: "CRM's tags: a list edited in place",
            trigger: ".o_list_view",
            run() {
                location.assign("/odoo/action-sales_team.sales_team_crm_tag_action");
            },
            expectUnloadPage: true,
        },
        { content: "Add a line", trigger: ".o_list_view .o_tecbase_add_line button", run: "click" },
        { content: "a line in place", trigger: ".o_list_view .o_data_row.o_selected_row [name=name] input" },
        { content: "no Pop-up", trigger: "body:not(:has(.o_dialog))" },
    ],
});
