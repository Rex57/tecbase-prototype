import { StockOrderpointListView } from "@stock/views/stock_orderpoint_list_view";

// Run 8a F29: the columns of Replenishment that hold one icon get its width, not Odoo's 80 px for buttons, so that Order shows beside the search panel.
// shortcut: a group of buttons takes no width in the view; move it there when Odoo reads one.
StockOrderpointListView.ArchParser = class extends StockOrderpointListView.ArchParser {
    parse() {
        const archInfo = super.parse(...arguments);
        for (const column of archInfo.columns) {
            if (column.type === "button_group" && column.buttons.every((button) => !button.string)) {
                column.attrs = { width: "24" };
            }
        }
        return archInfo;
    }
};
