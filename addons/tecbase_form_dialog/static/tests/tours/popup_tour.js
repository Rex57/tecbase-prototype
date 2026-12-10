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
        // A close would come after the list reload that it starts: the pop-up still works after a server call.
        ...setCustomer("Popup Second"),
        { trigger: CUSTOMER, run: "clear" },
        { content: "Escape", trigger: ".o_dialog .o_form_view", run: "press Escape" },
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

registry.category("web_tour.tours").add("tecbase_form_dialog_editable", {
    steps: () => [
        { content: "a row of the inline-editable list", trigger: ".o_list_view .o_data_row td[name=name]:contains(Popup Rounding)", run: "click" },
        { content: "the row is edited in place", trigger: ".o_list_view .o_data_row.o_selected_row td[name=name] input" },
        { content: "no pop-up", trigger: "body:not(:has(.o_dialog))" },
        { content: "the row's open button", trigger: ".o_data_row.o_selected_row .o_list_record_open_form_view button", run: "click" },
        { content: "Odoo's full-page form", trigger: ".o_action_manager > .o_form_view .o_field_widget[name=name] input:value(Popup Rounding)" },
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
