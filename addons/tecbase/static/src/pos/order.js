import { OrderSummary } from "@point_of_sale/app/screens/product_screen/order_summary/order_summary";
import { patch } from "@web/core/utils/patch";

patch(OrderSummary.prototype, {
    /** The pad is always in view (run 7, D2): with no line chosen a key has nothing to change, and Odoo's "+/-" would fail. */
    async updateSelectedOrderline() {
        if (this.pos.numpadMode !== "table" && !this.pos.getOrder()?.getSelectedOrderline()) {
            this.numberBuffer.reset();
            return;
        }
        return super.updateSelectedOrderline(...arguments);
    },
});
