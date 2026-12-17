import { Component, onWillStart, onWillUpdateProps, signal, t, useProps } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { KeepLast } from "@web/core/utils/concurrency";
import { useService } from "@web/core/utils/hooks";
import { CogMenu } from "@web/search/cog_menu/cog_menu";
import { Layout } from "@web/search/layout";
import { SearchBar } from "@web/search/search_bar/search_bar";
import { useSearchBarToggler } from "@web/search/search_bar/search_bar_toggler";
import { standardViewProps } from "@web/views/standard_view_props";

// The prototype's app colours (workspace-context.js, moduleCatalog), by the module of the app's menu: the marks of the panels (app-view.css, --app).
const APP_COLORS = {
    crm: "#c2410c",
    sale: "#2f6bf0",
    purchase: "#7c4ddb",
    stock: "#d97706",
    point_of_sale: "#ca8a04",
    account: "#d6336c",
    hr_expense: "#ea580c",
};

/** The Dashboard view (run 8b D4): the panels that the report model's tecbase_panels gives for the search (models/figures.py). The figure
 *  cards stand above it as above every view of their screens (figure_cards.js). */
export class DashboardController extends Component {
    static template = "tecbase.DashboardView";
    static components = { Layout, SearchBar, CogMenu };
    props = useProps({ ...standardViewProps, page: t.string() });

    setup() {
        const orm = useService("orm").silent;
        this.color = APP_COLORS[useService("menu").getCurrentApp()?.xmlid?.split(".")[0]];
        this.panels = signal([]);
        const last = new KeepLast();
        const load = async ({ resModel, domain, page }) => {
            try {
                this.panels.set(await last.add(orm.call(resModel, "tecbase_panels", [domain, page])));
            } catch {
                this.panels.set([]); // the server's log has the error; the page shows its empty state
            }
        };
        onWillStart(() => load(this.props));
        onWillUpdateProps(load);
        this.searchBarToggler = useSearchBarToggler();
    }

    /** The share of the biggest value, for the length of a bar or the height of a column. */
    share(panel, row) {
        const max = Math.max(...panel.rows.map(({ value }) => Math.abs(value))) || 1;
        return (Math.abs(row.value) / max) * 100;
    }
}

export const dashboardView = {
    type: "dashboard",
    Controller: DashboardController,
    searchMenuTypes: ["filter", "favorite"],
    props: (genericProps) => ({ ...genericProps, page: genericProps.arch.getAttribute("page") || "" }),
};

registry.category("views").add("dashboard", dashboardView);
