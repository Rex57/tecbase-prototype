import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { CONSOLE_COLOR, PosStore } from "@point_of_sale/app/services/pos_store";
import { logPosMessage } from "@point_of_sale/app/utils/pretty_console_log";
import { patch } from "@web/core/utils/patch";

/** The papers of each order that prints and syncs at the same time, by its uuid. */
const beside = new Map();

patch(PosOrder.prototype, {
    pushLastPrints(change) {
        const work = beside.get(this.uuid);
        return work ? work.papers.push(change) : super.pushLastPrints(change);
    },
});

patch(PosStore.prototype, {
    /** Print and sync an order at the same time: a printer that does not answer holds no dish back (v1.0.1 F3). The answer of a sync
     *  replaces the order's print history by the server's, so a paper goes into it only when no sync of the order runs. */
    async _tecbasePrintAndSync(order, print) {
        const work = beside.get(order.uuid) || { count: 0, papers: [] };
        beside.set(order.uuid, work);
        work.count++;
        try {
            return (await Promise.all([print(), this.syncAllOrders({ orders: [order] })]))[0];
        } finally {
            while (this.syncingOrders.has(order.uuid)) {
                await new Promise((resolve) => setTimeout(resolve, 50));
            }
            if (!--work.count) {
                beside.delete(order.uuid);
                // The cashier can cancel or merge the order while a printer waits.
                if (this.models["pos.order"].getBy("uuid", order.uuid)) {
                    if (work.papers.length) {
                        work.papers.forEach((change) => order.pushLastPrints(change));
                        order.markDirty(); // Odoo adds to the history in place
                    }
                    await this.syncAllOrders({ orders: [order] });
                }
            }
        }
    },
    async sendOrderInPreparation(order, opts = {}) {
        if (!this.config._tecbase_kitchen_categories?.length) {
            return super.sendOrderInPreparation(order, opts);
        }
        if (!opts.byPassPrint && !opts.cancelled) {
            // What each printer has to print, before the order counts as sent; the ticket of a reprint has no change.
            const generator = this.ticketPrinter.getGenerator({ models: this.models, order });
            const changes = new Map();
            for (const printer of this.config.preparation_printer_ids) {
                const [ticket] = generator.generatePreparationData(new Set(printer.product_categories_ids.map((category) => category.id)), opts);
                if (ticket?._rawChange) {
                    changes.set(printer, ticket._rawChange);
                }
            }
            if (changes.size) {
                order.updateLastOrderChange(opts);
                return this._tecbasePrintAndSync(order, async () => {
                    let isPrinted = false;
                    try {
                        isPrinted = await this.ticketPrinter.printOrderChanges({ order, opts, printers: [...changes.keys()], retryChanges: changes });
                    } catch (error) {
                        logPosMessage("Store", "sendOrderInPreparation", "Failed in printing the changes in the order", CONSOLE_COLOR, [error]);
                    }
                    if (!isPrinted) {
                        order.pushLastPrints([...changes.values()][0]); // the order counts as sent (v1.0.1 D10): Reprint shows and prints the lost ticket
                    }
                    return isPrinted;
                });
            }
        }
        const isPrinted = await super.sendOrderInPreparation(order, opts);
        if (opts.orderDone && !opts.cancelled) {
            // After a payment Odoo syncs only what a printer printed. The server sends the other dishes of a paid order to the kitchen at the
            // sync of the payment (models/pos_order.py); this sync is for an order that the server closed itself, after an online payment.
            await this.syncAllOrders({ orders: [order] });
        }
        return isPrinted;
    },
    /** Odoo marks an order as sent only when a printer printed it, or when the till has none. A till with kitchen stations sends each
     *  Order to them, also the dishes that no printer takes; byPassPrint only syncs the order. */
    hasDevice(opts = {}) {
        return this.config._tecbase_kitchen_categories?.length ? opts.byPassPrint : super.hasDevice(opts);
    },
    async fireCourse(course) {
        if (!this.config._tecbase_kitchen_categories?.length) {
            return super.fireCourse(course);
        }
        let printing;
        this._tecbasePrintAndSync(course.order_id, () => (printing = super.fireCourse(course))); // the course is fired before its paper prints
        return printing; // as Odoo: the floor plan opens after the paper, while the order still syncs
    },
});
