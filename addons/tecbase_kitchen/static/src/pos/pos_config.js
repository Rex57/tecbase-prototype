import { PosConfig } from "@point_of_sale/app/models/pos_config";
import { patch } from "@web/core/utils/patch";

patch(PosConfig.prototype, {
    /** Odoo's categories of the printers, and those that a kitchen station makes (models/pos_config.py). */
    get preparationCategories() {
        return new Set([...super.preparationCategories, ...(this._tecbase_kitchen_categories || [])]);
    },
});
