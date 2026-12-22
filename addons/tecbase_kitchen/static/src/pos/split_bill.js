import { SplitBillScreen } from "@pos_restaurant/app/screens/split_bill_screen/split_bill_screen";
import { patch } from "@web/core/utils/patch";

patch(SplitBillScreen.prototype, {
    /** A split makes new preparation lines for the new order. Each one names the line that it is a part of, so that the server keeps the
     *  dish on the kitchen board one time, with its state (models/pos_order.py). */
    async _createNewSplitOrder() {
        const newOrder = await super._createNewSplitOrder(...arguments);
        for (const [from, to] of this.prepLinePairs) {
            this.pos.models["pos.prep.line"].getBy("uuid", to).tecbase_split_from = from;
        }
        return newOrder;
    },
});
