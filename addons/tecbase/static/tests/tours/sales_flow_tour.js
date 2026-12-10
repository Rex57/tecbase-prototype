import { registry } from "@web/core/registry";
import { addProduct, clickSomewhereElse } from "@sale/js/tours/tour_utils";

// The sales flow as a user clicks it (D8, KEEP-3): the lead's card opens the pop-up; its buttons and the
// smart buttons open Odoo's screens.
registry.category("web_tour.tours").add("tecbase_sales_flow", {
    steps: () => [
        { content: "the lead's card in the pipeline", trigger: ".o_kanban_record:contains(Flow Lead)", run: "click" },
        { content: "the lead in the pop-up", trigger: ".o_dialog .o_form_view .o_field_widget[name=name] textarea:value(Flow Lead)" },
        { content: "New Quotation", trigger: ".o_dialog button[name=action_sale_quotations_new]", run: "click" },
        { content: "the quotation's full page", trigger: "body:not(:has(.o_dialog)) .o_action_manager > .o_form_view .o_field_widget[name=partner_id] input:value(Flow Customer)" },
        ...addProduct("Flow Goods"),
        ...clickSomewhereElse(),
        { content: "the line has its price (the onchange is done)", trigger: ".o_field_widget[name=order_line] .o_data_row td[name=price_unit]:contains(50.00)" },
        { content: "Confirm", trigger: ".o_statusbar_buttons button[name=action_confirm]", run: "click" },
        { content: "a sales order", trigger: ".o_statusbar_status .o_arrow_button_current:contains(Sales Order)" },
        { content: "the Delivery smart button", trigger: ".o-form-buttonbox button[name=action_view_delivery]", run: "click" },
        { content: "Validate", trigger: ".o_action_manager > .o_form_view .o_statusbar_buttons button[name=button_validate]", run: "click" },
        { content: "the delivery is done", trigger: ".o_statusbar_status .o_arrow_button_current:contains(Done)" },
        { content: "back to the order", trigger: ".o_breadcrumb .breadcrumb-item a:contains(S0)", run: "click" },
        { content: "Create Invoice", trigger: ".o_statusbar_buttons button:contains(Create Invoice)", run: "click" },
        { content: "Create Draft", trigger: ".modal button#create_invoice_open", run: "click" },
        { content: "Confirm the invoice", trigger: ".o_action_manager > .o_form_view .o_statusbar_buttons button[name=action_post]", run: "click" },
        { content: "Pay", trigger: ".o_statusbar_buttons button[name=action_register_payment]:visible", run: "click" },
        { content: "Create Payment", trigger: ".modal button[name=action_create_payments]", run: "click" },
        { content: "the invoice is paid", trigger: "body:not(:has(.modal)) .o_action_manager > .o_form_view .ribbon" },
    ],
});
