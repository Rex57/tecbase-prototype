import { registry } from "@web/core/registry";

// Run 8 D19: an employee splits an own expense of 90.00 in three: the second line goes, and two new ones come.
const ROW = ".modal .o_field_widget[name=expense_split_line_ids] .o_data_row";
const add = (amount, rows) => [
    { content: "a new line", trigger: ".modal .o_field_x2many_list_row_add :is(a, button)", run: "click" },
    { content: `its amount, ${amount}`, trigger: `${ROW}.o_selected_row:nth-child(${rows}) [name=total_amount_currency] input`, run: `edit ${amount}` },
];

registry.category("web_tour.tours").add("tecbase_expense_split", {
    steps: () => [
        { content: "Split", trigger: ".o_expense_split_user:not(.modal *)", run: "click" },
        { content: "two lines", trigger: `${ROW}:nth-child(2)` },
        { content: "the second goes", trigger: `${ROW}:nth-child(2) .o_list_record_remove`, run: "click" },
        { content: "one line", trigger: ".modal:not(:has(.o_data_row:nth-child(2))) .o_data_row" },
        ...add(30, 2),
        ...add(15, 3),
        { content: "out of the field", trigger: ".modal .modal-title", run: "click" },
        { content: "the sum is whole: Split", trigger: ".modal .modal-footer button[name=action_split_expense]:not([disabled])", run: "click" },
        ...["45.00", "30.00", "15.00"].map((amount) => ({ content: `an expense of ${amount}`, trigger: `body:not(:has(.modal)) .o_list_view .o_data_row:contains(${amount})` })),
    ],
});
