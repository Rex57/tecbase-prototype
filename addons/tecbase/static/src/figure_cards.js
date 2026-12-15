import { Component, onMounted, signal } from "@odoo/owl";
import { KeepLast } from "@web/core/utils/concurrency";
import { useBus, useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { ControlPanel } from "@web/search/control_panel/control_panel";

// Run 8a D5: the screens with figure cards, by their action; the model of each answers tecbase_figures (models/figures.py).
const SCREENS = [
    "crm.crm_lead_action_pipeline",
    "base.action_partner_form", // CRM > Customers
    "account.res_partner_action_customer", // Sales > Customers
    "point_of_sale.action_pos_config_kanban",
    "stock.stock_picking_type_action",
];

/** The cards of the screen's search, between the title bar and the list bar. They come after the screen, and follow each search. */
export class FigureCards extends Component {
    static template = "tecbase.FigureCards";

    setup() {
        this.cards = signal([]);
        const orm = useService("orm").silent;
        const { searchModel } = this.env;
        const last = new KeepLast();
        const load = async () => {
            try {
                this.cards.set(await last.add(orm.call(searchModel.resModel, "tecbase_figures", [searchModel.domain])));
            } catch {
                this.cards.set([]); // the server's log has the error; the screen works without them
            }
        };
        onMounted(load);
        useBus(searchModel, "update", load);
    }
}

// Not through static components: the apps' own list bars (CRM's) have a copy of them.
patch(ControlPanel.prototype, {
    get figureCards() {
        const { actionXmlId, viewType } = this.env.config;
        return this.env.searchModel && viewType !== "form" && SCREENS.includes(actionXmlId) ? FigureCards : undefined;
    },
});
