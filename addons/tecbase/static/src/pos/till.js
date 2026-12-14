import { BurgerMenuDialog } from "@point_of_sale/app/components/navbar/burger_menu/burger_menu_dialog";
import { CashierName } from "@point_of_sale/app/components/navbar/cashier_name/cashier_name";
import { Navbar } from "@point_of_sale/app/components/navbar/navbar";
import { OrderTabs } from "@point_of_sale/app/components/order_tabs/order_tabs";
import { ProductCard } from "@point_of_sale/app/components/product_card/product_card";
import { usePos } from "@point_of_sale/app/hooks/pos_hook";
import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { AppearanceSwitch } from "@tecbase_theme/appearance";

// The till's parts from the prototype (run 7, D2); their look is tecbase_theme's till.scss, their markup till.xml.

/** The initials of the first two words of a name, as the prototype: "Desk Pad (blue)" gives "DP". */
export function initials(name) {
    const words = (name || "").replace(/\(.*\)/, "").split(/[\s,]+/).filter(Boolean);
    return words.slice(0, 2).map((word) => [...word][0]).join("").toUpperCase();
}

/** How many items an order has: a combo is one item, and so is a weighed product. */
export function itemCount(order) {
    return order.lines
        .filter((line) => !line.combo_parent_id)
        .reduce((count, line) => count + (Number.isInteger(line.qty) ? Math.abs(line.qty) : 1), 0);
}

patch(Navbar.prototype, {
    get sessionLabel() {
        const kind = this.pos.config.module_pos_restaurant ? _t("Restaurant") : _t("Shop");
        return `${kind} · ${this.pos.session.name}`;
    },
});

patch(CashierName.prototype, {
    get cashierName() {
        return this.pos.accessRight.loggedCashier?.name || "";
    },
    get cashierInitials() {
        return initials(this.cashierName);
    },
});

patch(OrderTabs.prototype, {
    itemCount,
});

/** The web client's Appearance switch in the till's menu: the page loads again, with the same cashier and the open order. */
export class TillAppearance extends AppearanceSwitch {
    setup() {
        super.setup();
        this.pos = usePos();
    }

    async choose(id) {
        await this.pos.data.synchronizeLocalDataInIndexedDB(); // Odoo writes the order up to 300 ms late
        super.choose(id);
    }
}

patch(BurgerMenuDialog, {
    components: { ...BurgerMenuDialog.components, TillAppearance },
});

patch(ProductCard.prototype, {
    setup() {
        super.setup(...arguments);
        this.pos = usePos();
    },
    /** The product's initials when the till shows pictures and the product has none. */
    get cardInitials() {
        return this.pos.config.show_product_images && !this.props.imageUrl ? initials(this.props.name) : "";
    },
    /** The price Odoo's till computes for one of the product, with the order's price list and the till's tax setting. */
    get cardPrice() {
        const { product } = this.props;
        const order = this.pos.getOrder();
        const options = { overridedValues: { pricelist: order?.pricelist_id, fiscalPosition: order?.fiscal_position_id } };
        const combo = product.type === "combo" && product.combo_ids.length && product.combo_ids.every((c) => c.combo_item_ids.length);
        const details = combo ? product.getComboTaxDetails(options) : product.getTaxDetails(options);
        return this.pos.formatCurrency(
            this.pos.config.iface_tax_included === "total" ? details.total_included : details.total_excluded
        );
    },
});
