import { Component, onMounted, onPatched, signal, untrack } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { KeepLast } from "@web/core/utils/concurrency";
import { useBus, useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { useCallbackRecorder } from "@web/search/action_hook";
import { ControlPanel } from "@web/search/control_panel/control_panel";
import { ExpenseDashboard } from "@hr_expense/components/expense_dashboard";
import { BoardPanels } from "@tecbase/dashboard_view";

// Run 8a D5: the screens with figure cards, by their action; the model of each answers tecbase_figures (models/figures.py).
const SCREENS = [
    "crm.crm_lead_action_pipeline",
    "base.action_partner_form", // CRM > Customers
    "account.res_partner_action_customer", // Sales > Customers
    "point_of_sale.action_pos_config_kanban",
    "stock.stock_picking_type_action",
    "account.open_account_journal_dashboard_kanban",
    "hr_expense.hr_expense_actions_my_all",
    "sale.action_order_report_all", // run 8b T-1: above its Dashboard view, its graph and its pivot
    "crm.crm_opportunity_report_action", // run 8b T-3
    "crm.crm_opportunity_report_action_lead",
    "crm.crm_activity_report_action",
    "purchase.action_purchase_order_report_all", // run 8b T-4
    "stock.stock_move_action",
    "point_of_sale.action_report_pos_order_all", // run 8b T-5
    "account.action_account_invoice_report_all", // run 8b T-6
    "hr_expense.hr_expense_actions_all",
];

// Run 8b T-3: the screens of a model that has more than one set of cards: the name of their set goes with the search.
const PAGES = {
    "crm.crm_opportunity_report_action": "pipeline",
    "crm.crm_opportunity_report_action_lead": "leads",
    "hr_expense.hr_expense_actions_all": "analysis", // its cards set no filter on a click: they are not Odoo's three amounts
};

// The screens with three cards: their empty cards hold three places, as the cards to come (review F13).
const THREE = ["crm.crm_opportunity_report_action_lead", "crm.crm_activity_report_action", "stock.stock_move_action", "point_of_sale.action_report_pos_order_all", "hr_expense.hr_expense_actions_all"];

// The stock value can take seconds: it has a call of its own, and the other cards do not wait for it.
const SLOW = { "stock.picking.type": "tecbase_stock_value" };

// A click on an expenses' card sets the filter of its name in place of the one before: Odoo's own click on these amounts (run 8 D9).
// Waiting Reimbursement: Odoo's filter of that name, not "To Post" (approved), so that the list adds up to the card (run 8 N4).
const CLICKS = {
    "hr.expense"(key) {
        return ExpenseDashboard.prototype.applyFilter.call(this, key === "approved" ? "to_pay" : key);
    },
};

const NBSP = "\xa0";
/** Cards without a text, of the same size: they hold the place until the figures come. */
const empty = (n) => Array.from({ length: n }, (_, i) => ({ key: `empty${n}${i}`, label: NBSP, value: NBSP, note: NBSP, empty: true }));

/** The cards of the screen's search, between the title bar and the list bar. They come after the screen, and follow each search and change. */
export class FigureCards extends Component {
    static template = "tecbase.FigureCards";

    setup() {
        const orm = useService("orm").silent;
        const { searchModel } = this.env;
        const slow = SLOW[searchModel.resModel];
        const page = PAGES[this.env.config.actionXmlId];
        this.choose = !page && CLICKS[searchModel.resModel];
        this.cards = signal(empty(slow || this.choose || THREE.includes(this.env.config.actionXmlId) ? 3 : 4));
        this.slowCards = signal([]);
        const asker = (method, cards) => {
            const last = new KeepLast();
            return async () => {
                try {
                    cards.set(await last.add(orm.call(searchModel.resModel, method, page ? [searchModel.domain, page] : [searchModel.domain])));
                } catch {
                    cards.set([]); // the server's log has the error; the screen works without them
                }
            };
        };
        const load = asker("tecbase_figures", this.cards);
        const loadSlow = slow ? asker(slow, this.slowCards) : () => {};
        const search = () => {
            load();
            this.slowCards.set(slow ? empty(1) : []);
            loadSlow(); // not after a change of a record: an operation type holds no stock
        };
        onMounted(search);
        // A search asks at once; the records that the view loads for it need no second call.
        // Only lists and boards have a model with hooks in their env: in a calendar, a graph, ... the cards follow the search alone.
        const { isReady, hooks = {} } = this.env.model || {};
        let asked = !untrack(() => isReady?.());
        useBus(searchModel, "update", () => {
            asked = true;
            search();
        });
        // The view loads again after a button or a closed Pop-up, and tells of each record it saves (a dragged card).
        const also = (name, then) => {
            const own = hooks[name];
            if (own) {
                hooks[name] = (...args) => {
                    then();
                    return own(...args);
                };
            }
        };
        also("onRootLoaded", () => {
            if (!asked) {
                load();
            }
            asked = false;
        });
        also("onRecordSaved", load);
        also("onSavedMulti", load);
    }

    get shown() {
        return [...this.cards(), ...this.slowCards()];
    }
}

/** The To do strip of the Invoicing Dashboard, under its cards (run 8 D8): a line for each thing to do, and nothing when there is none. */
export class TodoStrip extends Component {
    static template = "tecbase.TodoStrip";

    setup() {
        const orm = useService("orm").silent;
        this.action = useService("action");
        this.buttons = { check: _t("Review"), follow_up: _t("Follow up") };
        this.lines = signal([]);
        // The whole Dashboard scrolls, and Odoo keeps only the scroll of .o_content (run 8 F20): back on it, the user is at the same place.
        const page = () => document.querySelector(".o_action.o_account_kanban");
        if (this.env.__getLocalState__) { // none outside an action
            useCallbackRecorder(this.env.__getLocalState__, () => ({ tecbaseScroll: page()?.scrollTop }));
        }
        const scrollBack = () => {
            const top = this.action.currentController?.exportedState?.tecbaseScroll;
            if (top) {
                page().scrollTop = top;
            }
        };
        onPatched(scrollBack); // the lines are there
        onMounted(async () => {
            try {
                this.lines.set(await orm.call("account.journal", "tecbase_todo", []));
            } catch {
                // the server's log has the error; the Dashboard works without the strip
            }
            if (!this.lines().length) {
                scrollBack();
            }
        });
    }
}

// Not through static components: the apps' own list bars (CRM's) have a copy of them.
patch(ControlPanel.prototype, {
    get todoStrip() {
        const { actionXmlId, viewType } = this.env.config;
        return this.env.searchModel && viewType !== "form" && actionXmlId === "account.open_account_journal_dashboard_kanban" ? TodoStrip : undefined;
    },
    get boardPanels() {
        const { actionXmlId, viewType } = this.env.config;
        return this.env.searchModel && viewType !== "form" && actionXmlId === "point_of_sale.action_pos_config_kanban" ? BoardPanels : undefined;
    },
    get figureCards() {
        const { actionXmlId, viewType } = this.env.config;
        return this.env.searchModel && viewType !== "form" && SCREENS.includes(actionXmlId) ? FigureCards : undefined;
    },
});
