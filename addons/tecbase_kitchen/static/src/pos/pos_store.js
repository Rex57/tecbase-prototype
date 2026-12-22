import { PosStore } from "@point_of_sale/app/services/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {
    /** Odoo marks an order as sent only when a printer printed it, or when the till has none. A till with kitchen stations sends each
     *  Order to them, also the dishes that no printer takes; byPassPrint only syncs the order. */
    hasDevice(opts = {}) {
        return this.config._tecbase_kitchen_categories?.length ? opts.byPassPrint : super.hasDevice(opts);
    },
});
