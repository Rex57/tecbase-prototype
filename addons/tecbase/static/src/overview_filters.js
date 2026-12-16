import { Component, onMounted, signal } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { user } from "@web/core/user";
import { useBus, useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { ControlPanel } from "@web/search/control_panel/control_panel";

/** Run 8a D6: the warehouses, Favourites and New operation type above the cards of the Inventory overview. They set Odoo's own
 *  search (its field "Warehouse" and its filter "Favorites"), so the cards and the figures follow, and its box shows the choice. */
export class OverviewFilters extends Component {
    static template = "tecbase.OverviewFilters";

    setup() {
        this.action = useService("action");
        const orm = useService("orm").silent;
        this.warehouses = signal([]);
        this.isManager = signal(false);
        this.chosen = signal([]);
        this.onlyFavourites = signal(false);
        this.readSearch();
        useBus(this.env.searchModel, "update", () => this.readSearch());
        onMounted(() => {
            user.hasGroup("stock.group_stock_manager").then(this.isManager.set);
            orm.searchRead("stock.warehouse", [], ["name"]).then(this.warehouses.set, () => {}); // without an answer: no warehouse buttons
        });
    }

    item(type, name) {
        return this.env.searchModel.getSearchItems((item) => item.type === type && (item.name || item.fieldName) === name)[0];
    }

    readSearch() {
        const { id } = this.item("field", "warehouse_id");
        this.chosen.set(this.env.searchModel.query.filter((part) => part.searchItemId === id).map((part) => part.autocompleteValue.value));
        this.onlyFavourites.set(Boolean(this.item("filter", "favorites").isActive));
    }

    toggleFavourites() {
        this.env.searchModel.toggleSearchItem(this.item("filter", "favorites").id);
    }

    choose(warehouse) {
        const { searchModel } = this.env;
        const { id, groupId } = this.item("field", "warehouse_id");
        searchModel.blockNotification = Boolean(warehouse); // one search, not two
        searchModel.deactivateGroup(groupId);
        searchModel.blockNotification = false;
        if (warehouse) {
            searchModel.addAutoCompletionValues(id, { label: warehouse.name, value: warehouse.id, operator: "=" });
        }
    }

    newOperationType() {
        this.action.doAction({ type: "ir.actions.act_window", name: _t("New operation type"), res_model: "stock.picking.type", views: [[false, "form"]] });
    }
}

patch(ControlPanel.prototype, {
    get overviewFilters() {
        const { actionXmlId, viewType } = this.env.config;
        return this.env.searchModel && viewType === "kanban" && actionXmlId === "stock.stock_picking_type_action" ? OverviewFilters : undefined;
    },
});
