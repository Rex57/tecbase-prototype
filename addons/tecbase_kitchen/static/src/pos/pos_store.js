import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { PosTicketPrinterPlugin } from "@point_of_sale/app/plugins/pos_ticket_printer_plugin";
import { CONSOLE_COLOR, PosStore } from "@point_of_sale/app/services/pos_store";
import { logPosMessage } from "@point_of_sale/app/utils/pretty_console_log";
import { GeneratePrinterData } from "@point_of_sale/app/utils/printer/generate_printer_data";
import { patch } from "@web/core/utils/patch";

/** The papers of each order that prints and syncs at the same time, by its uuid. */
const beside = new Map();

/** The order that each merged order went into, by their uuids: the cashier can merge an order while its printer waits (v1.0.1 R1). */
const mergedInto = new Map();

/** The order that has the dishes of `order` now; none when it is cancelled. */
function livingOrder(order) {
    let { uuid } = order;
    while (mergedInto.has(uuid)) {
        uuid = mergedInto.get(uuid);
    }
    return order.models["pos.order"].getBy("uuid", uuid);
}

patch(PosOrder.prototype, {
    pushLastPrints(change) {
        const work = beside.get(this.uuid);
        if (work) {
            return work.papers.push(change);
        }
        return mergedInto.has(this.uuid) ? livingOrder(this)?.pushLastPrints(change) : super.pushLastPrints(change);
    },
});

patch(PosTicketPrinterPlugin.prototype, {
    getGenerator(options) {
        const { order } = options;
        return super.getGenerator(order && mergedInto.has(order.uuid) ? { ...options, order: livingOrder(order) || order } : options);
    },
});

patch(GeneratePrinterData.prototype, {
    /** A cancelled order has no paper, but a paper that takes dishes back keeps Odoo's error: the kitchen has to know of them. */
    generatePreparationData(categories, opts) {
        if (this.config._tecbase_kitchen_categories?.length && !opts?.orderChange?.removedQuantity?.length && !livingOrder(this.order)) {
            return [];
        }
        return super.generatePreparationData(...arguments);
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
            // The cashier can cancel or merge the order while a printer waits.
            let living;
            while ((living = livingOrder(order)) && this.syncingOrders.has(living.uuid)) {
                await new Promise((resolve) => setTimeout(resolve, 50));
            }
            if (!--work.count) {
                beside.delete(order.uuid);
                if (living) {
                    if (work.papers.length) {
                        work.papers.forEach((change) => living.pushLastPrints(change));
                        living.markDirty(); // Odoo adds to the history in place
                    }
                    await this.syncAllOrders({ orders: [living] });
                }
            }
        }
    },
    async mergeOrders(sourceOrder, destOrder) {
        if (!this.config._tecbase_kitchen_categories?.length) {
            return super.mergeOrders(...arguments);
        }
        mergedInto.set(sourceOrder.uuid, destOrder.uuid);
        try {
            return await super.mergeOrders(...arguments);
        } finally {
            if (this.models["pos.order"].getBy("uuid", sourceOrder.uuid)) {
                mergedInto.delete(sourceOrder.uuid); // the server did not delete it: it is an order of its own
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
