import { useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { useSubEnv } from "@web/owl2/utils";
import { FormCompiler } from "@web/views/form/form_compiler";
import { ListController } from "@web/views/list/list_controller";
import { FormViewDialog } from "@web/views/view_dialogs/form_view_dialog";

/** Odoo's form dialog, except that X and Escape save before the close, as leaving Odoo's full page does (D3). */
export class TecbaseFormDialog extends FormViewDialog {
    setup() {
        super.setup();
        this.env.dialogData.dismiss = () => this.saveOnDismiss();
        // The pop-up's own flag: its form shows the smart buttons and the chatter (other dialogs do not).
        useSubEnv({ tecbasePopup: true });
    }

    async saveOnDismiss() {
        // The form's own leave check: it saves a changed record and shows Odoo's error when it cannot.
        const callbacks = this.viewProps.__beforeLeave__.callbacks;
        const results = await Promise.all(callbacks.map((callback) => callback()));
        if (results.includes(false)) {
            // Dialog.dismiss closes once this settles: a promise that never settles keeps the pop-up open.
            return new Promise(() => {});
        }
    }
}

/**
 * The pop-up opener: the record (or a new one when resId is false) in a wide pop-up over the view.
 * Returns false when Odoo's own path must stay (D1): a view in a dialog, an action with no form view, a new tab.
 */
export function openInPopup(controller, { resId, newWindow }) {
    const { env } = controller;
    const formView = env.config.views?.find(([, type]) => type === "form");
    if (env.inDialog || !formView || newWindow) {
        return false;
    }
    controller.tecbaseDialog.add(
        TecbaseFormDialog,
        {
            resModel: controller.props.resModel,
            resId,
            viewId: formView[0],
            context: controller.props.context,
            title: env.config.getDisplayName(),
            size: "xl",
            canExpand: false,
        },
        // No reload when Odoo closes every dialog to open another screen (a smart button): the view is gone (D2).
        { onClose: (closeParams) => !closeParams?.noReload && controller.model.root.load() }
    );
    return true;
}

// Odoo hides the smart buttons (web) and the chatter (mail) in every dialog; the pop-up shows them again.
patch(FormCompiler.prototype, {
    compile(node, params) {
        const res = super.compile(...arguments);
        for (const el of res.querySelectorAll("ButtonBox, .o-mail-Form-chatter")) {
            const condition = el.getAttribute("t-if");
            el.setAttribute("t-if", condition.replace("!__comp__.env.inDialog", "(!__comp__.env.inDialog or __comp__.env.tecbasePopup)"));
        }
        return res;
    },
});

patch(ListController.prototype, {
    setup() {
        super.setup(...arguments);
        this.tecbaseDialog = useService("dialog");
    },

    async openRecord(record, options = {}) {
        // An inline-editable list and a list with its own open action keep Odoo's path (D1).
        const odooPath = this.editable || (this.props.allowOpenAction && this.archInfo.openAction);
        if (odooPath || !openInPopup(this, { resId: record.resId, newWindow: options.newWindow })) {
            return super.openRecord(...arguments);
        }
    },
});
