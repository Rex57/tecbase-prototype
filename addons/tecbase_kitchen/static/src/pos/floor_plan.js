import { onMounted, onWillUnmount, signal } from "@odoo/owl";
import { FloorPlan } from "@pos_restaurant/app/screens/floor_screen/floor_plan/floor_plan";
import { browser } from "@web/core/browser/browser";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";

const READ_EVERY = 30000; // ms, as the board: the minutes of a late table go on, also with no live message

patch(FloorPlan.prototype, {
    setup() {
        super.setup();
        this.kitchenTables = signal({}); // the kitchen state by the table's id (models/kitchen_ticket.py, get_tables)
        if (!this.pos.config._tecbase_kitchen_categories?.length) {
            return;
        }
        const orm = useService("orm").silent;
        const bus = useService("bus_service");
        let reads = 0;
        const read = async () => {
            const number = ++reads;
            try {
                const tables = await orm.call("tecbase.kitchen.ticket", "get_tables", []);
                if (number === reads) { // no later read started
                    this.kitchenTables.set(tables);
                }
            } catch {
                // The till shows a lost connection itself; the next read tries again.
            }
        };
        let timer, unsubscribe;
        onMounted(() => {
            unsubscribe = bus.subscribe("tecbase_kitchen/changed", read);
            timer = browser.setInterval(read, READ_EVERY);
            read();
        });
        onWillUnmount(() => {
            unsubscribe();
            browser.clearInterval(timer);
        });
    },
    /** The kitchen state of a table with an open order, with its text. */
    getKitchenState(table) {
        const kitchen = this.kitchenTables()[table.id];
        return kitchen && { state: kitchen.state, text: { ready: _t("Ready"), late: _t("%s min", kitchen.minutes), cooking: _t("Cooking") }[kitchen.state] };
    },
});
