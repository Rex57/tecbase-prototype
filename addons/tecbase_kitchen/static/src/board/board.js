import { Component, onWillStart, signal, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { Mutex } from "@web/core/utils/concurrency";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

const COLUMNS = [
    { state: "prepare", name: _t("To prepare"), empty: _t("Nothing to prepare."), button: _t("All done"), next: "ready" },
    { state: "ready", name: _t("Ready to serve"), empty: _t("Nothing waiting at the pass."), button: _t("Served"), next: "served" },
    { state: "served", name: _t("Served"), empty: _t("Nothing served yet.") },
];
const SERVED_SHOWN = 6; // the server gives as many of each station (models/kitchen_ticket.py)

/** The Kitchen Display (the prototype's kitchen.html): the kitchen tickets in three columns, of all stations or of one. */
export class KitchenBoard extends Component {
    static template = "tecbase_kitchen.Board";
    props = useProps({ ...standardActionServiceProps });
    columns = COLUMNS;
    board = signal({ stations: [], tickets: [] });
    station = signal(false); // the id of the chosen one; false: all stations

    setup() {
        this.orm = useService("orm");
        this.mutex = new Mutex(); // the answers come in the order of the taps, so an old board never replaces a new one
        onWillStart(() => this.load("get_board", []));
    }

    load(method, args) {
        return this.mutex.exec(async () => this.board.set(await this.orm.call("tecbase.kitchen.ticket", method, args)));
    }

    setDish(ticket, dish) {
        return this.load("set_dish", [ticket.id, dish.id, !dish.done]);
    }

    setState(ticket, state) {
        return this.load("set_state", [ticket.id, state]);
    }

    tickets(state) {
        const tickets = this.board().tickets.filter((ticket) => ticket.state === state && (!this.station() || ticket.station.id === this.station()));
        return state === "served" ? tickets.slice(0, SERVED_SHOWN) : tickets;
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
