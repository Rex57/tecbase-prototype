import { PosStore } from "@point_of_sale/app/services/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {
    /** After a payment Odoo syncs only what a printer printed. The server sends the other dishes of a paid order to the kitchen at the sync
     *  of the payment (models/pos_order.py); this sync is for an order that the server closed itself, after an online payment. */
    async sendOrderInPreparation(order, opts = {}) {
        const isPrinted = await super.sendOrderInPreparation(order, opts);
        if (this.config._tecbase_kitchen_categories?.length && opts.orderDone && !opts.cancelled) {
            await this.syncAllOrders({ orders: [order] });
        }
        return isPrinted;
    },
    /** Odoo marks an order as sent only when a printer printed it, or when the till has none. A till with kitchen stations sends each
     *  Order to them, also the dishes that no printer takes; byPassPrint only syncs the order. */
    hasDevice(opts = {}) {
        return this.config._tecbase_kitchen_categories?.length ? opts.byPassPrint : super.hasDevice(opts);
    },
    /** Here Odoo is after the print. With kitchen stations the order counts as sent also after a print that failed (v1.0.1 D10): keep the
     *  ticket that a printer did not print, so that Reprint shows and prints it. After a print that worked, no change is left to keep. */
    updateLastOrderChangeIfNoDevice(order, opts = {}) {
        if (this.config._tecbase_kitchen_categories?.length && !opts.byPassPrint && !opts.cancelled) {
            const generator = this.ticketPrinter.getGenerator({ models: this.models, order });
            const lost = this.config.preparation_printer_ids
                .flatMap((printer) => generator.generatePreparationData(new Set(printer.product_categories_ids.map((category) => category.id)), opts))
                .find((ticket) => ticket._rawChange); // the ticket of a reprint has none
            if (lost) {
                order.pushLastPrints(lost._rawChange);
            }
        }
        return super.updateLastOrderChangeIfNoDevice(order, opts);
    },
});
