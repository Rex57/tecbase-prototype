import { registry } from "@web/core/registry";

// The purchase and expense flows as a user clicks them (D8, KEEP-3): rows open the pop-up; its smart
// buttons and the list's buttons open Odoo's screens.
const RFQ_ROW = ".o_list_view .o_data_row:contains(Flow Vendor)";
const DIALOG = ".o_dialog:not(.o_inactive_modal)";

registry.category("web_tour.tours").add("tecbase_purchase_flow", {
    steps: () => [
        { content: "the RFQ's row", trigger: `${RFQ_ROW} td[name=name]`, run: "click" },
        { content: "the RFQ in the pop-up", trigger: `${DIALOG} .o_form_view .o_field_widget[name=partner_id] input:value(Flow Vendor)` },
        { content: "Confirm Order", trigger: `${DIALOG} .o_statusbar_buttons button#draft_confirm`, run: "click" },
        { content: "a purchase order", trigger: `${DIALOG} .o_statusbar_status .o_arrow_button_current:contains(Purchase Order)` },
        { content: "the Receipt smart button", trigger: `${DIALOG} button[name=action_view_picking]`, run: "click" },
        { content: "Validate", trigger: "body:not(:has(.o_dialog)) .o_action_manager > .o_form_view .o_statusbar_buttons button[name=button_validate]", run: "click" },
        { content: "the receipt is done", trigger: ".o_statusbar_status .o_arrow_button_current:contains(Done)" },
        // The bills are made from the Purchase Orders list (the RFQ list has no Create Bills).
        { content: "the Orders menu", trigger: ".o_main_navbar button.dropdown-toggle:contains(Orders)", run: "click" },
        { content: "Purchase Orders", trigger: ".dropdown-item[data-menu-xmlid='purchase.menu_purchase_form_action']", run: "click" },
        { content: "select the order", trigger: `${RFQ_ROW} .o_list_record_selector input`, run: "click" },
        { content: "the order is selected", trigger: `${RFQ_ROW}.o_data_row_selected` },
        { content: "Create Bills", trigger: "button[name=action_create_invoice]", run: "click" },
        {
            content: "the bill date",
            trigger: ".o_action_manager > .o_form_view .o_field_widget[name=invoice_date] input",
            run: `edit ${new Date().toISOString().slice(0, 10)}`,
        },
        { content: "Confirm the bill", trigger: ".o_statusbar_buttons button[name=action_post]", run: "click" },
        { content: "the bill is posted", trigger: ".o_statusbar_status .o_arrow_button_current:contains(Posted)" },
    ],
});

registry.category("web_tour.tours").add("tecbase_expense_flow", {
    steps: () => [
        { content: "New", trigger: ".o_list_button_add", run: "click" },
        { content: "the description", trigger: `${DIALOG} .o_form_view .o_field_widget[name=name] input`, run: "edit Flow Taxi" },
        { content: "the expense category", trigger: `${DIALOG} .o_field_widget[name=product_id] input`, run: "edit Flow Taxi Fare" },
        { trigger: ".o-autocomplete--dropdown-item:contains(Flow Taxi Fare)", run: "click" },
        { trigger: `${DIALOG} .o_field_widget[name=product_id] input:value(Flow Taxi Fare)` },
        { content: "the total", trigger: `${DIALOG} .o_field_widget[name=total_amount_currency] input`, run: "edit 30" },
        { content: "Submit", trigger: `${DIALOG} .o_statusbar_buttons button[name=action_submit]`, run: "click" },
        { content: "submitted", trigger: `${DIALOG} .o_statusbar_status .o_arrow_button_current:contains(Submitted)` },
        { content: "close the pop-up", trigger: `${DIALOG} .modal-header .btn-close`, run: "click" },
        { trigger: "body:not(:has(.o_dialog))" },
        { content: "the submitted expense's row", trigger: ".o_list_view .o_data_row:contains(Flow Taxi) td[name=name]", run: "click" },
        { content: "the expense in the pop-up", trigger: `${DIALOG} .o_statusbar_status .o_arrow_button_current:contains(Submitted)` },
        { content: "Approve", trigger: `${DIALOG} .o_statusbar_buttons button[name=action_approve]`, run: "click" },
        { content: "approved", trigger: `${DIALOG} .o_statusbar_status .o_arrow_button_current:contains(Approved)` },
        { trigger: `${DIALOG} .modal-header .btn-close`, run: "click" },
        { content: "the pop-up is closed", trigger: "body:not(:has(.o_dialog))" },
    ],
});
