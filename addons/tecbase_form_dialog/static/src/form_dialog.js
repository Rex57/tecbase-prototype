import { browser } from "@web/core/browser/browser";
import { router } from "@web/core/browser/router";
import { _t } from "@web/core/l10n/translation";
import { useBus } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { createElement } from "@web/core/utils/xml";
import { useSubEnv } from "@web/owl2/utils";
import { CalendarController } from "@web/views/calendar/calendar_controller";
import { ButtonBox } from "@web/views/form/button_box/button_box";
import { FormCompiler } from "@web/views/form/form_compiler";
import { FormController } from "@web/views/form/form_controller";
import { KanbanController } from "@web/views/kanban/kanban_controller";
import { ListController } from "@web/views/list/list_controller";
import { FormViewDialog } from "@web/views/view_dialogs/form_view_dialog";
import { SaleTemplateDropdown } from "@sale_management/views/components/template_dropdown";
import { computed, onMounted, onWillUnmount, signal, useListener } from "@odoo/owl";

/**
 * The record's full-page address as a new history entry, so the back button closes the pop-up (T-5).
 * skipLoad: the router's popstate listener runs before the pop-up's, and must leave the view as it is.
 */
function pushRecordAddress(resId) {
    // First the view's own pending address (Odoo replaces it after a load), or the push would replace the view's entry.
    router.replaceState({}, { sync: true });
    const { actionStack = [] } = router.current;
    const id = resId || "new";
    // A forward that a failed save stopped has left the record's address already (F8).
    if (actionStack.at(-1)?.resId !== id) {
        router.pushState({ resId: id, actionStack: [...actionStack, { ...actionStack.at(-1), resId: id }] }, { sync: true });
    }
    router.skipLoad = true;
}

// Set by a close that goes back to the view's address: the pop-up must not handle that popstate.
let ownBack = false;

/** Odoo's form dialog, except that X and Escape save before the close, as leaving Odoo's full page does (D3). */
export class TecbaseFormDialog extends FormViewDialog {
    static template = "tecbase_form_dialog.FormViewDialog";

    setup() {
        super.setup();
        this.env.dialogData.dismiss = () => this.saveOnDismiss();
        // The form reports its record's name, as it does to the breadcrumb on Odoo's full page (F4).
        this.recordName = signal("");
        useSubEnv({
            // The pop-up's own flag: its form shows the smart buttons and the chatter (other dialogs do not).
            tecbasePopup: true,
            tecbaseSetRecordName: (name) => this.recordName.set(name),
        });
        useListener(browser, "popstate", () => this.onBackButton());
        // Odoo awaits these before it loads another screen (a forward, a menu): the pop-up saves first,
        // and a failed save stops the load, as on Odoo's full page (F1).
        useBus(this.env.bus, "CLEAR-UNCOMMITTED-CHANGES", (ev) => ev.detail.push(() => this.save()));
    }

    /** The prototype's record pop-up title: the action's name, then the record's (F4). */
    get popupTitle() {
        return `${this.props.title} / ${this.recordName()}`;
    }

    /** The form's own leave check: it saves a changed record and shows Odoo's error when it cannot. */
    async save() {
        // A many2one makes its change when the user leaves the field, which Escape and the back button do not: leave it first (run 8 N6).
        const field = document.activeElement;
        field?.blur();
        const callbacks = this.viewProps.__beforeLeave__.callbacks;
        let saved = false;
        let refusal; // the server's, which Odoo's form throws (run 8 F32)
        try {
            const results = await Promise.all(callbacks.map((callback) => callback()));
            saved = !results.includes(false);
        } catch (error) {
            refusal = { error };
        }
        if (!saved) {
            await new Promise(requestAnimationFrame); // Odoo marks the fields with an error in its next render
            // The pop-up stays. A click on the X has taken the keyboard: it goes to the first field with an error, or back to its place (run 8 F30).
            const wrong = document.querySelector(".o_dialog:not(.o_inactive_modal) .o_field_invalid :is(input, textarea, select, [contenteditable=true])");
            (wrong || field)?.focus();
            if (refusal) {
                Promise.reject(refusal.error); // not awaited: Odoo's handler shows it, and its dialog gives the keyboard back to the field
            }
        }
        return saved;
    }

    async saveOnDismiss() {
        if (!(await this.save())) {
            // Dialog.dismiss closes once this settles: a promise that never settles keeps the pop-up open.
            return new Promise(() => {});
        }
    }

    async onBackButton() {
        if (ownBack) {
            ownBack = false;
            return;
        }
        if (await this.save()) {
            this.props.close(); // a saved change has closed it already
        } else {
            pushRecordAddress(this.props.resId);
        }
    }
}

/**
 * The pop-up opener: the record (or a new one when resId is false) in a wide pop-up over the view.
 * Returns false when Odoo's own path must stay (D1): a view in a dialog, an action with no form view, a new tab.
 */
export function openInPopup(controller, { resId, newWindow, context }) {
    const { env } = controller;
    const formView = env.config.views?.find(([, type]) => type === "form");
    if (env.inDialog || !formView || newWindow) {
        return false;
    }
    env.services.dialog.add(
        TecbaseFormDialog,
        {
            resModel: controller.props.resModel,
            resId,
            viewId: formView[0],
            context: { ...controller.props.context, ...context },
            title: env.config.getDisplayName(),
            size: "xl",
            canExpand: false,
        },
        {
            onClose: (closeParams) => {
                // A menu clears the view before it closes the pop-up (F2): the view is gone, and the close goes on to the address.
                const gone = controller.__owl__.isDestroyed();
                // No reload and no address change when Odoo closes every dialog to open another screen (a smart button): the view is about to go (D2).
                if (closeParams?.noReload && !gone) {
                    router.skipLoad = false;
                    return;
                }
                if (location.href === recordHref) {
                    // Back to the view's address, so the next back leaves the view (not after the back button).
                    ownBack = true;
                    router.skipLoad = true;
                    browser.history.back();
                }
                // A calendar's model has no root: it loads itself. A gone view needs no load (its model says "Component is destroyed").
                if (!gone) {
                    return (controller.model.root ?? controller.model).load();
                }
            },
        }
    );
    ownBack = false;
    pushRecordAddress(resId);
    const recordHref = location.href;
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

// The prototype has the smart buttons in the sheet, above the title; Odoo keeps them for the control panel, which a dialog has not.
patch(FormCompiler.prototype, {
    compileSheet(el, params) {
        const sheet = super.compileSheet(...arguments);
        const box = el.closest("form").querySelector("div[name='button_box']");
        const buttons = box && this.compileNode(box, params);
        if (buttons) {
            const strip = createElement("div", { class: "o_tecbase_smarts d-flex justify-content-end", "t-if": "__comp__.env.tecbasePopup" });
            strip.append(buttons);
            sheet.querySelector(".o_form_sheet").prepend(strip);
        }
        return sheet;
    },
});

// Run 8a F27: in the pop-up the number of smart buttons follows the width of the sheet, not the screen's; the others go under Odoo's More.
// shortcut: 150 px for a button (they have 128 to 165); a wider set shrinks (form_dialog.scss). Measure each one when a text is cut.
patch(ButtonBox.prototype, {
    setup() {
        super.setup();
        this.boxRef = signal.ref();
        if (!this.env.tecbasePopup) {
            return;
        }
        const width = signal(0);
        const observer = new ResizeObserver(([strip]) => width.set(strip.contentRect.width));
        onMounted(() => observer.observe(this.boxRef().parentElement));
        onWillUnmount(() => observer.disconnect());
        const odooLayout = this.buttonLayout;
        this.buttonLayout = computed(() => {
            const layout = odooLayout();
            if (this.ui.isSmall || !width()) {
                return layout;
            }
            const all = [...layout.visibleButtons, ...layout.additionalButtons];
            const room = Math.floor(width() / 150);
            const shown = all.length <= room ? all.length : Math.max(room - 1, 0); // More takes one place
            return { visibleButtons: all.slice(0, shown), additionalButtons: all.slice(shown), isFull: all.length >= room };
        });
    },
});

// The form tells the pop-up its record's name once the record loads (F4).
patch(FormController.prototype, {
    async onRootLoaded() {
        await super.onRootLoaded(...arguments);
        if (!this.env.tecbaseSetRecordName) {
            return;
        }
        const { resId, resModel } = this.model.root;
        let name = this.displayName();
        if (!name && resId) {
            // The form loads display_name only with a control panel, which a dialog has not.
            [{ display_name: name }] = await this.env.services.orm.read(resModel, [resId], ["display_name"]);
        }
        this.env.tecbaseSetRecordName(name === "/" ? _t("New") : name); // a transfer without a number yet
    },
});

patch(ListController.prototype, {
    async createRecord() {
        // An inline-editable list adds a row, as in Odoo (D1).
        if (this.editable || !openInPopup(this, { resId: false })) {
            return super.createRecord(...arguments);
        }
    },

    async openRecord(record, options = {}) {
        // An inline-editable list and a list with its own open action keep Odoo's path (D1).
        const odooPath = this.editable || (this.props.allowOpenAction && this.archInfo.openAction);
        if (odooPath || !openInPopup(this, { resId: record.resId, newWindow: options.newWindow })) {
            return super.openRecord(...arguments);
        }
    },
});

patch(KanbanController.prototype, {
    async openRecord(record, { newWindow } = {}) {
        if (!openInPopup(this, { resId: record.resId, newWindow })) {
            return super.openRecord(...arguments);
        }
    },

    async createRecord() {
        // New opens the pop-up, also where Odoo's New opens the quick create; an on_create action stays Odoo's.
        const { onCreate } = this.props.archInfo;
        const odooPath = onCreate && onCreate !== "quick_create";
        if (odooPath || !openInPopup(this, { resId: false })) {
            return super.createRecord(...arguments);
        }
    },
});

// The Sales quotation list's (and kanban's) New is Odoo's quotation template button (F11).
patch(SaleTemplateDropdown.prototype, {
    async createQuotation({ additionalContext = {} } = {}) {
        const { model } = this.env;
        // The view's model and its config stand in for the controller the opener reads; the button goes with the view.
        const view = { __owl__: this.__owl__, env: this.env, model, props: { resModel: model.config.resModel, context: model.config.context } };
        // Odoo's own rule: no chosen template clears the previous one.
        const context = { default_sale_order_template_id: false, ...additionalContext };
        if (this.isFormView || !openInPopup(view, { resId: false, context })) {
            return super.createQuotation(...arguments);
        }
    },
});

patch(CalendarController.prototype, {
    async editRecord(record) {
        // An event's open button; a new event (the quick create's form) stays Odoo's.
        if (!record.id || !openInPopup(this, { resId: record.id })) {
            return super.editRecord(...arguments);
        }
    },
});
