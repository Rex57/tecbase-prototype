import { rpc } from "@web/core/network/rpc";
import { router } from "@web/core/browser/router";
import { registry } from "@web/core/registry";

const ROW = ".o_list_view .o_data_row:contains(Popup) td[name=name]";
const CUSTOMER = ".o_dialog .o_field_widget[name=partner_id] input";

function openRow() {
    return [{ content: "open the quotation", trigger: ROW, run: "click" }, { trigger: ".o_dialog .o_form_view" }];
}

function setCustomer(name) {
    return [
        { trigger: CUSTOMER, run: `edit ${name}` },
        { trigger: `.o-autocomplete--dropdown-item:contains(${name})`, run: "click" },
        { trigger: `${CUSTOMER}:value(${name})` },
    ];
}

function rowShows(name) {
    return [
        { content: "the pop-up is closed", trigger: "body:not(:has(.o_dialog))" },
        { content: `the row shows ${name}`, trigger: `.o_list_view .o_data_row td[name=partner_id]:contains(${name})` },
    ];
}

registry.category("web_tour.tours").add("tecbase_form_dialog_list", {
    steps: () => [
        ...openRow(),
        { content: "the pop-up has the status bar", trigger: ".o_dialog .o_form_view .o_statusbar_buttons" },
        { content: "the Order Lines tab", trigger: ".o_dialog .o_notebook .nav-link:contains(Order Lines)" },
        { content: "no pager, no breadcrumb", trigger: ".o_dialog .modal-content:not(:has(.o_pager)):not(:has(.breadcrumb))" },
        { content: "a wide pop-up", trigger: ".o_dialog .modal-dialog.modal-xl" },
        { content: "the list is under it", trigger: ".o_action_manager .o_list_view .o_data_row" },
        {
            content: "a click on the dark area outside the pop-up",
            trigger: ".o_dialog .modal",
            run() {
                const modal = document.querySelector(".o_dialog .modal");
                for (const type of ["pointerdown", "mousedown", "pointerup", "mouseup", "click"]) {
                    modal.dispatchEvent(new MouseEvent(type, { bubbles: true, cancelable: true }));
                }
            },
        },
        { content: "the pop-up stays open", trigger: ".o_dialog .o_form_view" },
        // X saves
        ...setCustomer("Popup Second"),
        { content: "X", trigger: ".o_dialog .modal-header .btn-close", run: "click" },
        ...rowShows("Popup Second"),
        // Escape saves
        ...openRow(),
        ...setCustomer("Popup Third"),
        { content: "Escape", trigger: ".o_dialog .o_form_view", run: "press Escape" },
        ...rowShows("Popup Third"),
        // Save saves
        ...openRow(),
        ...setCustomer("Popup Fourth"),
        { content: "Save", trigger: ".o_dialog .o_form_button_save", run: "click" },
        ...rowShows("Popup Fourth"),
        // Discard drops the change
        ...openRow(),
        ...setCustomer("Popup Customer"),
        { content: "Discard", trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        ...rowShows("Popup Fourth"),
        // A record that cannot save keeps the pop-up open with Odoo's error
        ...openRow(),
        { trigger: CUSTOMER, run: "clear" },
        { content: "X", trigger: ".o_dialog .modal-header .btn-close", run: "click" },
        { content: "the pop-up shows the error", trigger: ".o_dialog .o_field_invalid[name=partner_id]" },
        { content: "Odoo's notification", trigger: ".o_notification:contains(Missing required fields)" },
        { content: "the keyboard is in the field with the error, not on the X (run 8 F30)", trigger: ".o_dialog .o_field_invalid[name=partner_id] input:focus" },
        // A close would come after the list reload that it starts: the pop-up still works after a server call.
        ...setCustomer("Popup Second"),
        // The text goes as with the keyboard, and the field is not left: the first Escape closes Odoo's list of customers, the second one the pop-up.
        {
            content: "delete the customer's name",
            trigger: CUSTOMER,
            run() {
                this.anchor.focus();
                this.anchor.select();
                document.execCommand("delete");
            },
        },
        { content: "the list of customers", trigger: ".o_dialog .o-autocomplete--dropdown-item:contains(Popup)" },
        { content: "Escape closes the list", trigger: CUSTOMER, run: "press Escape" },
        { content: "the pop-up is open, without the list", trigger: ".o_dialog:not(:has(.o-autocomplete--dropdown-menu)) .o_form_view" },
        { content: "Escape", trigger: CUSTOMER, run: "press Escape" },
        { content: "the pop-up shows the error", trigger: ".o_dialog .o_field_invalid[name=partner_id]" },
        ...setCustomer("Popup Third"),
        { content: "Discard", trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        ...rowShows("Popup Fourth"),
        // A list inside a dialog keeps Odoo's path: a row click selects the record (D1).
        ...openRow(),
        { trigger: CUSTOMER, run: "edit Popup" },
        { trigger: ".o-autocomplete--dropdown-item:contains(Search More)", run: "click" },
        { content: "a row of the list in the dialog", trigger: ".modal .o_list_view .o_data_row td:contains(Popup Second)", run: "click" },
        { content: "the row is selected, no second pop-up", trigger: `${CUSTOMER}:value(Popup Second)` },
        { content: "Discard", trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        ...rowShows("Popup Fourth"),
    ],
});

const ACTIVE = ".o_dialog:not(.o_inactive_modal)";

/** A dialog other than the pop-up: Odoo's widths (at most its xl, 1140 px). */
function odooSize() {
    const width = document.querySelector(`${ACTIVE} .modal-dialog`).getBoundingClientRect().width;
    if (width > 1140.5) {
        throw new Error(`the dialog is ${width} px wide`);
    }
}

registry.category("web_tour.tours").add("tecbase_form_dialog_parts", {
    steps: () => [
        { content: "a confirmed order", trigger: ".o_list_view .o_data_row:contains(Chatter Order Customer) td[name=name]", run: "click" },
                { content: "the chatter", trigger: ".o_dialog .o-mail-Chatter" },
        { content: "the smart buttons", trigger: ".o_dialog .o-form-buttonbox button[name=action_view_delivery]" },
        { content: "log a note", trigger: ".o_dialog .o-mail-Chatter button:contains(Log note)", run: "click" },
        { trigger: ".o_dialog .o-mail-Composer-input", run: "edit Popup note" },
        { trigger: ".o_dialog .o-mail-Composer-send:enabled", run: "click" },
        { content: "the note in the chatter", trigger: ".o_dialog .o-mail-Message:contains(Popup note)" },
        // A smart button closes the pop-up and Odoo opens its target (D2).
        { content: "the Delivery smart button", trigger: ".o_dialog button[name=action_view_delivery]", run: "click" },
        { content: "the pop-up is closed", trigger: "body:not(:has(.o_dialog))" },
        { content: "a transfer row", trigger: ".o_action_manager .o_list_view .o_data_row td[name=name]:contains(/OUT/)", run: "click" },
        { content: "the transfer in the pop-up", trigger: ".o_dialog .o_form_view .o_field_widget[name=name]:contains(/OUT/)" },
        { trigger: ".o_dialog .modal-header .btn-close", run: "click" },
        { trigger: "body:not(:has(.o_dialog))" },
        { content: "back to the quotations", trigger: ".o_breadcrumb .breadcrumb-item a:contains(Quotations)", run: "click" },
        // A wizard opens over the pop-up, and the pop-up shows its result.
        { content: "a quotation", trigger: ".o_list_view .o_data_row:contains(Chatter Quote Customer) td[name=name]", run: "click" },
        // A form opened from inside the pop-up keeps Odoo's rule (D1).
        { content: "focus the customer, its link shows", trigger: ".o_dialog .o_field_widget[name=partner_id] input", run: "click" },
        { content: "the customer's internal link", trigger: ".o_dialog .o_field_widget[name=partner_id] .o_external_button", run: "click" },
        { content: "the customer's form over the pop-up", trigger: `${ACTIVE} .o_form_view .o_field_widget[name=name] input:value(Chatter Quote Customer), ${ACTIVE} .o_form_view .o_field_widget[name=name] textarea:value(Chatter Quote Customer)` },
        { content: "no chatter, no smart buttons there", trigger: `${ACTIVE} .modal-content:not(:has(.o-mail-Form-chatter)):not(:has(.o-form-buttonbox))` },
        { content: "the customer's dialog keeps Odoo's size", trigger: `${ACTIVE} .modal-dialog:not(:has(.o_tecbase_popup))`, run: odooSize },
        { trigger: `${ACTIVE} .modal-header .btn-close`, run: "click" },
        { content: "back in the pop-up", trigger: `${ACTIVE} .o-mail-Chatter` },
        { content: "Send by Email", trigger: ".o_dialog button[name=action_quotation_send]", run: "click" },
        { content: "the email wizard over the pop-up", trigger: `${ACTIVE} .o_mail_send` },
        { content: "no chatter, no smart buttons in the wizard", trigger: `${ACTIVE} .modal-content:not(:has(.o-mail-Form-chatter)):not(:has(.o-form-buttonbox))` },
        { content: "the wizard keeps Odoo's size", trigger: `${ACTIVE} .modal-dialog:not(:has(.o_tecbase_popup))`, run: odooSize },
        { trigger: `${ACTIVE} .o_mail_send`, run: "click" },
        { content: "the quotation is sent", trigger: `${ACTIVE} .o_statusbar_status .o_arrow_button_current:contains(Quotation Sent)` },
        { content: "the email in the chatter", trigger: `${ACTIVE} .o-mail-Message:contains(is ready for review)` },
        { trigger: ".o_dialog .modal-header .btn-close", run: "click" },
        { trigger: "body:not(:has(.o_dialog))" },
    ],
});

registry.category("web_tour.tours").add("tecbase_form_dialog_calendar", {
    steps: () => [
        { content: "the order's event (its only one)", trigger: ".o_calendar_renderer .fc-event", run: "click" },
        { content: "the summary's open button", trigger: ".o_cw_popover .o_cw_popover_edit", run: "click" },
        { content: "the order in the pop-up", trigger: ".o_dialog .o_form_view .o_field_widget[name=partner_id] input:value(Popup Customer)" },
        { content: "the calendar is under it", trigger: ".o_action_manager .o_calendar_renderer" },
        { trigger: ".o_dialog .modal-header .btn-close", run: "click" },
        { trigger: "body:not(:has(.o_dialog))" },
    ],
});

function newInPopup(button, name, view) {
    return [
        { content: "New", trigger: button, run: "click" },
        {
            content: "an empty form in the pop-up",
            trigger: ".o_dialog .o_form_view .o_field_widget[name=name] :is(input, textarea)",
            run() {
                const value = document.querySelector(".o_dialog .o_field_widget[name=name] :is(input, textarea)").value;
                if (value) {
                    throw new Error(`the new form has the name "${value}"`);
                }
            },
        },
        { trigger: ".o_dialog .o_field_widget[name=name] :is(input, textarea)", run: `edit ${name}` },
        { content: "Save", trigger: ".o_dialog .o_form_button_save", run: "click" },
        { content: "the pop-up is closed", trigger: "body:not(:has(.o_dialog))" },
        { content: "the new record is in the view", trigger: `${view}:contains(${name})` },
        { content: "New again", trigger: button, run: "click" },
        { trigger: ".o_dialog .o_field_widget[name=name] :is(input, textarea)", run: "edit Popup Dropped" },
        { content: "Discard", trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        { content: "the pop-up is closed", trigger: "body:not(:has(.o_dialog))" },
    ];
}

registry.category("web_tour.tours").add("tecbase_form_dialog_new_list", {
    steps: () => newInPopup(".o_list_button_add", "Popup New Contact", ".o_list_view .o_data_row"),
});

registry.category("web_tour.tours").add("tecbase_form_dialog_kanban", {
    steps: () => [
        { content: "a card in the pipeline", trigger: ".o_kanban_record:contains(Popup Lead)", run: "click" },
        { content: "the lead in the pop-up", trigger: ".o_dialog .o_form_view .o_field_widget[name=name] textarea:value(Popup Lead)" },
        { content: "the pipeline is under it", trigger: ".o_action_manager .o_kanban_view" },
        { trigger: ".o_dialog .o_field_widget[name=name] textarea", run: "edit Popup Lead Changed" },
        { content: "X", trigger: ".o_dialog .modal-header .btn-close", run: "click" },
        { content: "the pop-up is closed", trigger: "body:not(:has(.o_dialog))" },
        { content: "the card shows the change", trigger: ".o_kanban_record:contains(Popup Lead Changed)" },
        ...newInPopup(".o_control_panel .o-kanban-button-new", "Popup New Lead", ".o_kanban_record"),
        // The quick create stays Odoo's: a card in place, no pop-up.
        { content: "+ on the first column", trigger: ".o_kanban_group:first .o_kanban_quick_add", run: "click" },
        { trigger: ".o_kanban_quick_create .o_field_widget[name=name] input", run: "edit Popup Quick" },
        { trigger: ".o_kanban_quick_create .o_kanban_add", run: "click" },
        { content: "the card is added in place", trigger: ".o_kanban_record:not(.o_kanban_quick_create):contains(Popup Quick)" },
        { content: "no pop-up", trigger: "body:not(:has(.o_dialog))" },
    ],
});

// The address after its first part (/odoo, or /app with the TecBase theme): the tours pass with and without it.
const appPath = () => location.pathname.replace(/^\/(odoo|app)(?=\/|$)/, "");

function address(pattern, content) {
    return {
        content,
        trigger: "body",
        async run() {
            // Odoo pushes the address after a tick: wait for it, at most 100 checks.
            for (let n = 0; n < 100 && !pattern.test(appPath()); n++) {
                await new Promise((resolve) => setTimeout(resolve, 50));
            }
            if (!pattern.test(appPath())) {
                throw new Error(`the address is ${location.pathname}, not ${pattern}`);
            }
        },
    };
}

const RECORD_ADDRESS = /^\/sales\/\d+$/;
const LIST_ADDRESS = /^\/sales$/;
// Odoo may write the customers' action by its id once loaded.
const BEFORE_ADDRESS = /^\/action-(base\.action_partner_form|\d+)$/;
const BACK = { content: "the browser's back button", trigger: "body", run: () => history.back() };

function backLeavesList() {
    return [
        address(LIST_ADDRESS, "the address is the list's"),
        BACK,
        {
            // With the TecBase theme, the Apps home is between the list and the page before it: one more back.
            content: "the Sales list is gone (the page before it, or the Apps home)",
            trigger: ".o_action_manager .o_tecbase_apps_home, .o_action_manager .o_list_view:not(:has(td[name=amount_total]))",
            run() {
                if (this.anchor.matches(".o_tecbase_apps_home")) {
                    history.back();
                }
            },
        },
        address(BEFORE_ADDRESS, "the page before the list"),
        { content: "the customers, no pop-up, no form", trigger: "body:not(:has(.o_dialog)):not(:has(.o_form_view)) .o_list_view .o_data_row:contains(Popup Second)" },
    ];
}

function toSales() {
    return [
        // Odoo's apps menu, or the TecBase app switcher and its Apps home
        {
            // Odoo writes the first page's history state a moment after it loads; a click before that leaves
            // that entry without a state, and a back to it then loads nothing (router.js popstate).
            content: "the first page's history state is written",
            trigger: "body",
            async run() {
                while (!history.state) {
                    await new Promise((resolve) => setTimeout(resolve, 50));
                }
            },
        },
        { content: "the apps menu", trigger: ".o_navbar_apps_menu button, .o_tecbase_app_switcher", run: "click" },
        { content: "Sales", trigger: ".dropdown-item[data-menu-xmlid='sale.sale_menu_root'], .ah-tile[data-menu-xmlid='sale.sale_menu_root']", run: "click" },
        { content: "the Sales list", trigger: ".o_list_view .o_data_row:contains(Popup) td[name=amount_total]" },
        address(LIST_ADDRESS, "the Sales list's address (the list is loaded)"),
    ];
}

registry.category("web_tour.tours").add("tecbase_form_dialog_address", {
    steps: () => [
        ...toSales(),
        ...openRow(),
        address(RECORD_ADDRESS, "the order's full-page address"),
        BACK,
        { content: "the pop-up is closed", trigger: "body:not(:has(.o_dialog))" },
        address(LIST_ADDRESS, "the list's address again"),
        { content: "the list stays", trigger: ".o_list_view .o_data_row:contains(Popup Customer)" },
        // The back button saves, as X does.
        ...openRow(),
        ...setCustomer("Popup Second"),
        BACK,
        ...rowShows("Popup Second"),
        address(LIST_ADDRESS, "the list's address"),
        // A record that cannot save keeps the pop-up open, and the address shows it again.
        ...openRow(),
        { trigger: CUSTOMER, run: "clear" },
        { content: "leave the field (the change is made)", trigger: ".o_dialog .modal-title", run: "click" },
        BACK,
        { content: "the pop-up shows the error", trigger: ".o_dialog .o_field_invalid[name=partner_id]" },
        address(RECORD_ADDRESS, "the record's address again"),
        { content: "Discard", trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        ...rowShows("Popup Second"),
        // After a close by Discard, one back leaves the list.
        ...backLeavesList(),
    ],
});

// After a close by X or Save, one back leaves the list (a tour each: a new visit of the list).
for (const [name, button] of [["x", ".o_dialog .modal-header .btn-close"], ["save", ".o_dialog .o_form_button_save"]]) {
    registry.category("web_tour.tours").add(`tecbase_form_dialog_back_after_${name}`, {
        steps: () => [
            ...toSales(),
            ...openRow(),
            address(RECORD_ADDRESS, "the order's full-page address"),
            { content: `close by ${name}`, trigger: button, run: "click" },
            { trigger: "body:not(:has(.o_dialog))" },
            ...backLeavesList(),
        ],
    });
}

registry.category("web_tour.tours").add("tecbase_form_dialog_direct", {
    steps: () => [
        {
            content: "from the Sales list, load the quotation's address directly",
            trigger: ".o_list_view .o_data_row:contains(Popup Customer)",
            async run() {
                const [id] = await rpc("/web/dataset/call_kw/sale.order/search", {
                    model: "sale.order",
                    method: "search",
                    args: [[["partner_id.name", "=", "Popup Customer"]]],
                    kwargs: {},
                });
                location.assign(`/odoo/sales/${id}`);
            },
            expectUnloadPage: true,
        },
        { content: "Odoo's full-page form", trigger: ".o_action_manager > .o_form_view .o_field_widget[name=partner_id] input:value(Popup Customer)" },
        { content: "no pop-up", trigger: "body:not(:has(.o_dialog))" },
        { ...BACK, expectUnloadPage: true },
        { content: "the list", trigger: "body:not(:has(.o_form_view)) .o_action_manager .o_list_view .o_data_row:contains(Popup Customer)" },
        address(LIST_ADDRESS, "the list's address"),
    ],
});

// A smart button closes the pop-up (noReload): the next back must load its address, not keep the delivery (T-5 triage).
registry.category("web_tour.tours").add("tecbase_form_dialog_back_after_button", {
    steps: () => [
        { content: "the confirmed order", trigger: ".o_list_view .o_data_row:contains(Sales Order) td[name=name]", run: "click" },
        { trigger: ".o_dialog .o_form_view" },
        { content: "the Delivery smart button", trigger: ".o_dialog button[name=action_view_delivery]", run: "click" },
        { content: "the delivery's full page", trigger: "body:not(:has(.o_dialog)) .o_action_manager > .o_form_view button[name=button_validate]" },
        BACK,
        { content: "the delivery screen is gone", trigger: "body:not(:has(.o_dialog)):not(:has(button[name=button_validate])) .o_action_manager > .o_form_view .o_field_widget[name=partner_id]:contains(Popup Customer)" },
        address(RECORD_ADDRESS, "the order's address"),
    ],
});

registry.category("web_tour.tours").add("tecbase_form_dialog_direct_buttons", {
    steps: () => [
        { content: "the full page's smart buttons", trigger: ".o_action_manager > .o_form_view .o-form-buttonbox button[name=action_view_delivery]" },
        {
            content: "exactly one smart-button box",
            trigger: "body",
            run() {
                const boxes = document.querySelectorAll(".o-form-buttonbox").length;
                if (boxes !== 1) {
                    throw new Error(`${boxes} smart-button boxes`);
                }
            },
        },
    ],
});

registry.category("web_tour.tours").add("tecbase_form_dialog_editable", {
    steps: () => [
        { content: "a row of the inline-editable list", trigger: ".o_list_view .o_data_row td[name=name]:contains(Popup Rounding)", run: "click" },
        { content: "the row is edited in place", trigger: ".o_list_view .o_data_row.o_selected_row td[name=name] input" },
        { content: "no pop-up", trigger: "body:not(:has(.o_dialog))" },
        { content: "the row's open button", trigger: ".o_data_row.o_selected_row .o_list_record_open_form_view button", run: "click" },
        { content: "Odoo's full-page form", trigger: ".o_action_manager > .o_form_view .o_field_widget[name=name] input:value(Popup Rounding)" },
        { content: "no pop-up", trigger: "body:not(:has(.o_dialog))" },
        { content: "back to the list", trigger: ".o_breadcrumb .breadcrumb-item a", run: "click" },
        { content: "New in the inline-editable list", trigger: ".o_list_button_add", run: "click" },
        { content: "a new row in place, on top", trigger: ".o_list_view .o_data_row.o_selected_row + .o_data_row td[name=name]:contains(Popup Rounding)" },
        { content: "no pop-up", trigger: "body:not(:has(.o_dialog))" },
    ],
});

registry.category("web_tour.tours").add("tecbase_form_dialog_open_action", {
    steps: () => [
        { content: "the group of channels", trigger: ".o_list_view .o_group_header", run: "click" },
        { content: "a channel row", trigger: ".o_list_view .o_data_row td:contains(Popup Channel)", run: "click" },
        { content: "the chat window opens", trigger: ".o-mail-ChatWindow:contains(Popup Channel)" },
        { content: "no pop-up", trigger: "body:not(:has(.o_dialog))" },
    ],
});

registry.category("web_tour.tours").add("tecbase_form_dialog_phone", {
    steps: () => [
        // A phone shows the kanban first: switch to the list.
        { content: "the view switcher", trigger: "div.o_cp_switch_buttons button", run: "click" },
        { content: "the list", trigger: ".o_cp_switch_buttons .dropdown-item:contains(List)", run: "click" },
        { content: "open the quotation", trigger: ".o_list_view .o_data_row:contains(Popup Customer) td[name=partner_id]", run: "click" },
        { trigger: ".o_dialog .o_form_view" },
        {
            content: "the pop-up fills the screen",
            trigger: ".o_dialog .modal-content",
            async run() {
                // A phone slides the pop-up in: measure it after the slide.
                const modal = document.querySelector(".o_dialog .modal");
                await Promise.all(modal.getAnimations({ subtree: true }).map((animation) => animation.finished));
                const box = document.querySelector(".o_dialog .modal-content").getBoundingClientRect();
                const screen = [window.innerWidth, window.innerHeight];
                if (Math.round(box.width) !== screen[0] || Math.round(box.height) !== screen[1] || box.top !== 0 || box.left !== 0) {
                    throw new Error(`pop-up ${box.width}x${box.height} at ${box.left},${box.top}, screen ${screen}`);
                }
            },
        },
    ],
});

// F1: a back then a forward at once keep the pop-up's change: the forward's load waits for its save.
const BACK_FORWARD = { content: "back and forward at once", trigger: "body", run: () => { history.back(); history.forward(); } };
// F9, F8: the gap between the back and the forward of the review's reproduction.
const GAP = 30;

registry.category("web_tour.tours").add("tecbase_form_dialog_back_forward", {
    steps: () => [
        ...toSales(),
        ...openRow(),
        { trigger: CUSTOMER, run: "edit Popup Second" },
        {
            // F9: no tour wait between the change, the back and the forward; the test reads the record.
            content: "choose the customer, then back and forward",
            trigger: ".o-autocomplete--dropdown-item:contains(Popup Second)",
            run() {
                this.anchor.click();
                history.back();
                setTimeout(() => history.forward(), GAP);
            },
        },
        { content: "the pop-up is closed", trigger: "body:not(:has(.o_dialog))" },
        { content: "a view is loaded", trigger: ".o_action_manager .o_view_controller" },
    ],
});

// F8: a failed save on a fast back then forward leaves the record's address at one level.
registry.category("web_tour.tours").add("tecbase_form_dialog_back_forward_failed", {
    steps: () => [
        ...openRow(),
        { trigger: CUSTOMER, run: "clear" },
        { content: "leave the field (the change is made)", trigger: ".o_dialog .modal-title", run: "click" },
        {
            content: "back and forward",
            trigger: "body",
            run() {
                history.back();
                setTimeout(() => history.forward(), GAP);
            },
        },
        { content: "the pop-up shows Odoo's error", trigger: ".o_dialog .o_field_invalid[name=partner_id]" },
        {
            content: "the record's address, at one level",
            trigger: ".o_dialog .o_form_view",
            async run() {
                // Settle: both saves (the back's, the forward's) have failed well before this.
                await new Promise((resolve) => setTimeout(resolve, 1000));
                if (!/^\/sales\/\d+$/.test(appPath())) {
                    throw new Error(`the address is ${location.pathname}`);
                }
            },
        },
        { content: "Discard", trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        { content: "the pop-up is closed", trigger: "body:not(:has(.o_dialog))" },
        {
            content: "the list's address",
            trigger: ".o_list_view .o_data_row",
            run() {
                if (appPath() !== "/sales") {
                    throw new Error(`the address is ${location.pathname}`);
                }
            },
        },
    ],
});

registry.category("web_tour.tours").add("tecbase_form_dialog_back_forward_invalid", {
    steps: () => [
        ...toSales(),
        ...openRow(),
        { trigger: CUSTOMER, run: "clear" },
        { content: "leave the field (the change is made)", trigger: ".o_dialog .modal-title", run: "click" },
        BACK_FORWARD,
        { content: "the pop-up shows Odoo's error", trigger: ".o_dialog .o_field_invalid[name=partner_id]" },
        {
            content: "the cleared customer is still there",
            trigger: CUSTOMER,
            run() {
                const value = document.querySelector(".o_dialog .o_field_widget[name=partner_id] input").value;
                if (value) {
                    throw new Error(`the customer is "${value}"`);
                }
            },
        },
        { content: "Discard", trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        ...rowShows("Popup Second"),
    ],
});

// Run 8 F32: a save that the server refuses. The pop-up keeps the keyboard and its address, so the next back still closes it alone.
const LOGIN = ".o_dialog .o_field_widget[name=login] input";
const refused = [
    { content: "the server's error", trigger: `${ACTIVE} .modal-title:contains(Validation Error)` },
    { content: "close the error", trigger: `${ACTIVE} .modal-footer .btn-primary`, run: "click" },
    { content: "the pop-up, with the keyboard in the field", trigger: `${ACTIVE} .o_field_widget[name=login] input:focus` },
];
registry.category("web_tour.tours").add("tecbase_form_dialog_refused", {
    steps: () => [
        { content: "a user", trigger: ".o_list_view .o_data_row td[name=name]:contains(Popup User)", run: "click" },
        { content: "the login of another user", trigger: LOGIN, run: "edit popup_taken" },
        { content: "Escape", trigger: LOGIN, run: "press Escape" },
        ...refused,
        BACK,
        ...refused,
        address(/\/\d+$/, "the record's address again"),
        { content: "a free login", trigger: LOGIN, run: "edit popup_free" },
        BACK,
        { content: "the pop-up is closed, and the list has the new login", trigger: "body:not(:has(.o_dialog)) .o_list_view .o_data_row:contains(Popup User) td[name=login]:contains(popup_free)" },
        address(/^\/(users|action-[\w.]+)$/, "the list's address"),
    ],
});

// F4: the title is the action's name and the record's name, as the prototype's record pop-up.
registry.category("web_tour.tours").add("tecbase_form_dialog_title", {
    steps: () => [
        ...openRow(),
        {
            content: "the title is Quotations / the quotation's name",
            trigger: ".o_dialog .o_form_view .o_field_widget[name=name]",
            run() {
                const name = document.querySelector(".o_dialog .o_field_widget[name=name]").textContent.trim();
                const title = document.querySelector(".o_dialog .modal-title").textContent.trim();
                if (!name.startsWith("S") || title !== `Quotations / ${name}`) {
                    throw new Error(`the title is "${title}", the name "${name}"`);
                }
            },
        },
        { trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        { trigger: "body:not(:has(.o_dialog))" },
    ],
});

// New in its own visit of a list (a close's history step and a new pop-up race at machine speed: T-5 Risk).
registry.category("web_tour.tours").add("tecbase_form_dialog_title_new", {
    steps: () => [
        { trigger: ".o_list_view .o_data_row" },
        { content: "New", trigger: ".o_list_button_add", run: "click" },
        { content: "the title is Contacts / New", trigger: ".o_dialog .modal-title:contains(Contacts / New)" },
        { trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        { trigger: "body:not(:has(.o_dialog))" },
    ],
});

// Run 8a F22: a transfer without a number yet has the name "/" in Odoo.
registry.category("web_tour.tours").add("tecbase_form_dialog_title_no_number", {
    steps: () => [
        { content: "the transfer", trigger: ".o_list_view .o_data_row:contains(Popup No Number) td[name=partner_id]", run: "click" },
        { trigger: ".o_dialog .o_form_view .o_field_widget[name=origin]" },
        { content: "the title ends with New", trigger: ".o_dialog .modal-title:contains(/ New)" },
        { trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        { trigger: "body:not(:has(.o_dialog))" },
    ],
});

// F3: the prototype's record pop-up: min(97vw, 1320px) wide, the side chatter at most 380 px.
registry.category("web_tour.tours").add("tecbase_form_dialog_width", {
    steps: () => [
        { content: "the order with a chatter", trigger: ".o_list_view .o_data_row:contains(Popup Customer) td[name=name]", run: "click" },
        {
            content: "the pop-up's width and its side chatter",
            trigger: ".o_dialog .o-mail-Form-chatter.o-aside",
            run() {
                const width = document.querySelector(".o_dialog .modal-dialog").getBoundingClientRect().width;
                const expected = Math.min(window.innerWidth * 0.97, 1320);
                const chatter = document.querySelector(".o_dialog .o-mail-Form-chatter.o-aside").getBoundingClientRect().width;
                if (Math.abs(width - expected) > 2 || chatter > 380.5) {
                    throw new Error(`the pop-up is ${width} px (expected ${expected}), its chatter ${chatter} px`);
                }
            },
        },
        {
            // F10: the chatter's top bar wraps: its Followers button stays inside the chatter.
            content: "the chatter's top bar is not cut",
            trigger: ".o_dialog .o-mail-Chatter-topbar .o-mail-Followers-button",
            run() {
                const topbar = document.querySelector(".o_dialog .o-mail-Chatter-topbar");
                const chatter = document.querySelector(".o_dialog .o-mail-Form-chatter.o-aside").getBoundingClientRect();
                const button = this.anchor.getBoundingClientRect();
                if (topbar.scrollWidth > topbar.clientWidth || button.left < chatter.left || button.right > chatter.right) {
                    throw new Error(`the top bar scrolls ${topbar.scrollWidth} in ${topbar.clientWidth}, Followers ${button.left}-${button.right} in the chatter ${chatter.left}-${chatter.right}`);
                }
            },
        },
        { trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        { trigger: "body:not(:has(.o_dialog))" },
    ],
});

// Run 8a N3: 97% of a laptop's 1366 px is more than the widest Pop-up, 1320 px.
registry.category("web_tour.tours").add("tecbase_form_dialog_width_laptop", {
    steps: () => [
        { content: "an order", trigger: ".o_list_view .o_data_row:contains(Popup Customer) td[name=name]", run: "click" },
        {
            content: "the pop-up is 1320 px wide",
            trigger: ".o_dialog .o_tecbase_popup .o_form_view",
            run() {
                const { width } = document.querySelector(".o_dialog .modal-dialog").getBoundingClientRect();
                if (Math.abs(width - 1320) > 1) {
                    throw new Error(`the pop-up is ${width} px wide`);
                }
            },
        },
        { trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        { trigger: "body:not(:has(.o_dialog))" },
    ],
});

// Run 8a F27: the smart buttons stay inside the sheet; those that have no room are under More.
registry.category("web_tour.tours").add("tecbase_form_dialog_smart_buttons", {
    steps: () => [
        { content: "a product", trigger: ".o_list_view .o_data_row:contains(Popup Cabinet) td[name=name]", run: "click" },
        {
            content: "every button is inside the sheet",
            trigger: ".o_tecbase_popup .o_tecbase_smarts .o_button_more",
            async run() {
                await new Promise((resolve) => setTimeout(resolve, 300)); // the strip counts its buttons after it has its width
                const sheet = document.querySelector(".o_tecbase_popup .o_form_sheet").getBoundingClientRect();
                const out = [...document.querySelectorAll(".o_tecbase_popup .o_tecbase_smarts .oe_stat_button")].filter((button) => {
                    const { left, right } = button.getBoundingClientRect();
                    return left < sheet.left - 1 || right > sheet.right + 1 || button.scrollWidth > button.clientWidth + 1;
                });
                if (out.length) {
                    throw new Error(`at ${window.innerWidth} px "${out.map((button) => button.innerText.trim()).join(", ")}" stands outside the sheet (${sheet.left} to ${sheet.right}) or is cut`);
                }
                const more = document.querySelector(".o_tecbase_popup .o_button_more").getBoundingClientRect().right; // F38: the strip ends with More
                if (more < sheet.right - 2) {
                    throw new Error(`at ${window.innerWidth} px More ends at ${more}, the sheet at ${sheet.right}`);
                }
            },
        },
        { content: "the others", trigger: ".o_tecbase_popup .o_button_more", run: "click" },
        { trigger: ".o_dropdown_more .oe_stat_button" },
        { trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        { trigger: "body:not(:has(.o_dialog))" },
    ],
});

// Run 8a F37: on the full page too each smart button, More among them, is inside the screen and whole.
registry.category("web_tour.tours").add("tecbase_form_dialog_smart_buttons_page", {
    steps: () => [
        {
            content: "every button is inside the screen",
            trigger: ".o_control_panel .o-form-buttonbox .o_button_more",
            run() {
                const out = [...document.querySelectorAll(".o_control_panel .o-form-buttonbox .oe_stat_button")].filter((button) => button.getBoundingClientRect().right > window.innerWidth || button.scrollWidth > button.clientWidth + 1);
                if (out.length) {
                    throw new Error(`at ${window.innerWidth} px "${out.map((button) => button.innerText.trim()).join(", ")}" stands outside the screen or is cut`);
                }
            },
        },
        { content: "the others", trigger: ".o_control_panel .o_button_more", run: "click" },
        { trigger: ".o_dropdown_more .oe_stat_button" },
    ],
});

// F6: after a failed save, Odoo's error notification leaves the pop-up's X free.
registry.category("web_tour.tours").add("tecbase_form_dialog_toast", {
    steps: () => [
        ...openRow(),
        { trigger: CUSTOMER, run: "clear" },
        { content: "leave the field (the change is made)", trigger: ".o_dialog .modal-title", run: "click" },
        { content: "X with an empty customer", trigger: ".o_dialog .modal-header .btn-close", run: "click" },
        { content: "the pop-up stays, with the error", trigger: ".o_dialog .o_field_invalid[name=partner_id]" },
        {
            // shortcut: Odoo 20 showed no toast for this failed save in the test browser; the step shows Odoo's
            // own danger notification, as a failed save gives, to check where the notification area sits.
            content: "Odoo's error notification",
            trigger: "body",
            run: () => odoo.__WOWL_DEBUG__.root.env.services.notification.add("Missing required fields", { type: "danger" }),
        },
        {
            content: "the notification and the X do not overlap",
            // Not the notification as the trigger: a tour waits only for elements of the open dialog.
            trigger: ".o_dialog .modal-header .btn-close",
            run() {
                const x = document.querySelector(".o_dialog .modal-header .btn-close").getBoundingClientRect();
                const n = document.querySelector(".o_notification").getBoundingClientRect();
                if (x.left < n.right && n.left < x.right && x.top < n.bottom && n.top < x.bottom) {
                    throw new Error(`the X (${x.left},${x.top}) is under the notification (${n.left}-${n.right}, ${n.top}-${n.bottom})`);
                }
            },
        },
        { trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        { trigger: "body:not(:has(.o_dialog))" },
    ],
});

// F11: New in the Sales quotation list (Odoo's quotation template button) opens the pop-up.
registry.category("web_tour.tours").add("tecbase_form_dialog_sale_new", {
    steps: () => [
        { trigger: ".o_list_view .o_data_row" },
        { content: "New", trigger: ".o_list_button_add", run: "click" },
        { content: "the pop-up Quotations / New", trigger: ".o_dialog .modal-title:contains(Quotations / New)" },
        { content: "the list is under it", trigger: ".o_action_manager .o_list_view" },
        address(/^\/sales\/new$/, "the new quotation's address"),
        ...setCustomer("Popup Second"),
        { content: "Save", trigger: ".o_dialog .o_form_button_save", run: "click" },
        ...rowShows("Popup Second"),
        address(LIST_ADDRESS, "the list's address after the close"),
        { content: "New", trigger: ".o_list_button_add", run: "click" },
        ...setCustomer("Popup Third"),
        { content: "Discard", trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        { content: "the pop-up is closed", trigger: "body:not(:has(.o_dialog))" },
        { trigger: ".o_list_view .o_data_row" },
    ],
});

// F11: a chosen quotation template comes with the pop-up's new quotation, as on Odoo's page.
registry.category("web_tour.tours").add("tecbase_form_dialog_sale_new_template", {
    steps: () => [
        { trigger: ".o_list_view .o_data_row" },
        { content: "New", trigger: ".o_list_button_add", run: "click" },
        { content: "the template", trigger: ".o_sale_management_template:contains(Popup Template)", run: "click" },
        { content: "the pop-up Quotations / New", trigger: ".o_dialog .modal-title:contains(Quotations / New)" },
        { content: "the Other Info tab", trigger: ".o_dialog .o_notebook .nav-link:contains(Other Info)", run: "click" },
        { content: "the template is set", trigger: ".o_dialog .o_field_widget[name=sale_order_template_id] input:value(Popup Template)" },
        { content: "Discard", trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        { content: "the pop-up is closed", trigger: "body:not(:has(.o_dialog))" },
    ],
});

// F2: a row click in the same instant as a menu click: the pop-up's close takes its address back to the view's.
registry.category("web_tour.tours").add("tecbase_form_dialog_menu_race", {
    steps: () => [
        { content: "the quotations", trigger: ROW },
        {
            content: "the Orders menu, and a row click in the same instant",
            trigger: ROW,
            run() {
                const { menu } = odoo.__WOWL_DEBUG__.root.env.services;
                menu.selectMenu(menu.getAll().find((m) => m.xmlid === "sale.menu_sale_order"));
                this.anchor.click();
            },
        },
        { content: "Sales Orders, no pop-up", trigger: "body:not(:has(.o_dialog)) .o_breadcrumb:contains(Sales Orders)" },
        BACK,
        address(LIST_ADDRESS, "the quotation list's address, not the record's"),
        { content: "the quotation list, no form", trigger: "body:not(:has(.o_dialog)):not(:has(.o_form_view)) .o_list_view .o_data_row:contains(Popup)" },
    ],
});

// A pending address of the view (Odoo writes it after a tick) stays the view's own entry; the record's address is a new one.
registry.category("web_tour.tours").add("tecbase_form_dialog_pending_address", {
    steps: () => [
        { content: "the quotations", trigger: ROW },
        {
            content: "a pending address of the view, then a row click",
            trigger: ROW,
            run() {
                router.replaceState({ view_type: "kanban" });
                this.anchor.click();
            },
        },
        { trigger: ".o_dialog .o_form_view" },
        address(RECORD_ADDRESS, "the record's address"),
        BACK,
        {
            content: "the view's pending address is kept",
            trigger: "body:not(:has(.o_dialog))",
            async run() {
                for (let n = 0; n < 100 && location.search !== "?view_type=kanban"; n++) {
                    await new Promise((resolve) => setTimeout(resolve, 50));
                }
                if (appPath() + location.search !== "/sales?view_type=kanban") {
                    throw new Error(`the address is ${location.pathname}${location.search}`);
                }
            },
        },
    ],
});

// A screen that keeps the pop-up open destroys the view under it: the pop-up's close must not reload that view.
registry.category("web_tour.tours").add("tecbase_form_dialog_view_gone", {
    steps: () => [
        ...openRow(),
        {
            content: "another screen, the pop-up kept",
            trigger: ".o_dialog .o_form_view",
            run() {
                const { action } = odoo.__WOWL_DEBUG__.root.env.services;
                action.doAction("sale.action_orders", { clearBreadcrumbs: true, keepDialogs: true });
            },
        },
        { content: "Sales Orders under the pop-up", trigger: ".o_action_manager .o_breadcrumb:contains(Sales Orders)" },
        { content: "Discard", trigger: ".o_dialog .o_form_button_cancel", run: "click" },
        { content: "the pop-up is closed", trigger: "body:not(:has(.o_dialog))" },
        {
            content: "no error after the close",
            trigger: "body",
            run: () => new Promise((resolve) => setTimeout(resolve, 500)),
        },
    ],
});
