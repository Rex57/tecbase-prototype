import { Chrome } from "@point_of_sale/app/pos_app";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { useApp } from "@odoo/owl";

// The till's own messages that name Odoo (REQ-3): error_handlers.js and cash_move_list_popup.js show them in this dialog.
const OWN_TEXTS = [
    [_t("Odoo Server Error"), _t("Server Error")],
    [
        _t("Until the connection is reestablished, Odoo Point of Sale will operate with limited functionality."),
        _t("Until the connection is reestablished, the Point of Sale will operate with limited functionality."),
    ],
];

patch(AlertDialog.prototype, {
    ownText(text) {
        return OWN_TEXTS.find(([odoo]) => String(odoo) === String(text))?.[1] ?? text;
    },
});

// The app's name in Odoo's main.js, which browser tools show
patch(Chrome.prototype, {
    setup() {
        super.setup(...arguments);
        useApp().name = "TecBase Point of Sale";
    },
});
