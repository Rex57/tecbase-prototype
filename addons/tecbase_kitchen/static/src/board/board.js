import { Component, onWillStart, signal, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

const COLUMNS = [
    { state: "prepare", name: _t("To prepare"), empty: _t("Nothing to prepare.") },
    { state: "ready", name: _t("Ready to serve"), empty: _t("Nothing waiting at the pass.") },
    { state: "served", name: _t("Served"), empty: _t("Nothing served yet.") },
];

/** The Kitchen Display (the prototype's kitchen.html): the kitchen tickets in three columns, of all stations or of one. */
export class KitchenBoard extends Component {
    static template = "tecbase_kitchen.Board";
    props = useProps({ ...standardActionServiceProps });
    columns = COLUMNS;
    board = signal({ stations: [], tickets: [] });
    station = signal(false); // the id of the chosen one; false: all stations

    setup() {
        this.orm = useService("orm");
        onWillStart(async () => this.board.set(await this.orm.call("tecbase.kitchen.ticket", "get_board", [])));
    }

    tickets(state) {
        return this.board().tickets.filter((ticket) => ticket.state === state && (!this.station() || ticket.station.id === this.station()));
    }

    time({ age }) {
        const minutes = Math.floor(age / 60);
        if (minutes < 1) {
            return _t("just now");
        }
        return minutes < 60 ? _t("%s min", minutes) : _t("%(hours)s h %(minutes)s min", { hours: Math.floor(minutes / 60), minutes: minutes % 60 });
    }
}

registry.category("actions").add("tecbase_kitchen.board", KitchenBoard);
