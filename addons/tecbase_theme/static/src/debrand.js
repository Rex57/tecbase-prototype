import { t } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";
import { getColors } from "@web/core/colors/colors";
import { TitlePlugin } from "@web/core/browser/title_plugin";
import {
    ClientErrorDialog,
    ErrorDialog,
    NetworkErrorDialog,
    odooExceptionTitleMap,
    RPCErrorDialog,
    WarningDialog,
    RedirectWarningDialog,
} from "@web/core/errors/error_dialogs";
import { patch } from "@web/core/utils/patch";
import { ActionDialog } from "@web/webclient/actions/action_dialog";

// The browser tab (D2).
patch(TitlePlugin.prototype, {
    setup() {
        this.defaultTitle = "TecBase";
        super.setup();
    },
});

// A dialog whose action has no name: Change password (run 8 T-10). Each of the two classes has a schema of its own.
for (const { propsSchema } of [Dialog, ActionDialog]) {
    propsSchema.title = t.string().optional("TecBase");
}

// Error dialog titles without "Odoo" (D7).
ErrorDialog.title = _t("Error");
ClientErrorDialog.title = _t("Client Error");
NetworkErrorDialog.title = _t("Network Error");

patch(RPCErrorDialog.prototype, {
    inferTitle() {
        super.inferTitle();
        const titles = { server: _t("Server Error"), script: _t("Client Error"), network: _t("Network Error") };
        if (!odooExceptionTitleMap.has(this.props.exceptionName) && titles[this.props.type]) {
            this.title = titles[this.props.type];
        }
    },
});

patch(WarningDialog.prototype, {
    inferTitle() {
        const title = super.inferTitle();
        return String(title) === String(_t("Odoo Warning")) ? _t("Warning") : title;
    },
});

patch(RedirectWarningDialog.prototype, {
    setup() {
        super.setup();
        if (!this.props.subType) {
            this.title = _t("Warning");
        }
    },
});

// The dashboard cards' graphs (Point of Sale, Invoicing) use Odoo's purple palette: the TecBase blues in its place.
getColors("light", "odoo").splice(0, 3, "#205ad2", "#91b6ff", "#bcd0f5");
getColors("dark", "odoo").splice(0, 3, "#91b6ff", "#205ad2", "#3a4b63");
