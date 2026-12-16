import { registry } from "@web/core/registry";

// Run 8 F24: a bookkeeper opens the bill of an employee's expense from Bills.
registry.category("web_tour.tours").add("tecbase_expense_bill", {
    steps: () => [
        { content: "the bill in the list", trigger: ".o_list_view .o_data_row:contains(Bill Worker) .o_data_cell:contains(Bill Worker)", run: "click" },
        { content: "the bill with its total", trigger: ".o_form_view .o_field_widget[name=tax_totals]:contains(42.00)" },
        { content: "no error and no button to the expense", trigger: "body:not(:has(.o_error_dialog)):not(:has(button[name=action_open_expense]))" },
    ],
});
