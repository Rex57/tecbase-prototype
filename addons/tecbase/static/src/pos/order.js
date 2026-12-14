import { Orderline } from "@point_of_sale/app/components/orderline/orderline";
import { OrderSummary } from "@point_of_sale/app/screens/product_screen/order_summary/order_summary";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { formatCurrency } from "@web/core/currency";
import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { itemCount } from "./till";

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

/** The price of one, as the till shows prices; a combo's own line has none, so it is its choices' total for one. */
export function unitPrice(line) {
    return line.combo_line_ids?.length && line.qty
        ? formatCurrency(Math.abs(line.displayPrice / line.qty), line.currency.id)
        : line.currencyDisplayPriceUnit;
}

patch(Orderline.prototype, {
    get lineScreenValues() {
        const values = super.lineScreenValues;
        const line = this.line;
        if (line.order_id && !line.combo_parent_id && !line.isServiceFeeLine()) {
            const unit = line.product_id?.uom_id;
            values.unitPrice = unitPrice(line);
            values.unitName = unit?.name || "";
            values.countedUnit = !unit || unit.is_pos_groupable;
        }
        return values;
    },
});

patch(ProductScreen.prototype, {
    get itemsLabel() {
        const count = this.currentOrder ? itemCount(this.currentOrder) : 0;
        return count === 1 ? _t("1 item") : _t("%s items", count);
    },
});
