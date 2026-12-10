import { registry } from "@web/core/registry";

// tests/test_rollback.py: after the uninstall of tecbase_form_dialog, a row opens Odoo's full page.
registry.category("web_tour.tours").add("tecbase_rollback", {
    steps: () => [
        { content: "a quotation row", trigger: ".o_list_view .o_data_row:contains(Rollback Customer) td[name=name]", run: "click" },
        { content: "Odoo's full-page form", trigger: ".o_action_manager > .o_form_view .o_statusbar_buttons" },
        { content: "its breadcrumb", trigger: ".o_breadcrumb:contains(Quotations)" },
        { content: "no pop-up", trigger: "body:not(:has(.o_dialog))" },
        { content: "the order line", trigger: ".o_field_widget[name=order_line] .o_data_row:contains(Rollback Product)" },
    ],
});
