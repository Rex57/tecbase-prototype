import { Component, onMounted, onWillStart, onWillUpdateProps, signal, t, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { KeepLast } from "@web/core/utils/concurrency";
import { useBus, useService } from "@web/core/utils/hooks";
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

// Run 8b D8: the stock page's tabs, each the Dashboard page of its menu's action (models/stock_page.py).
const STOCK_TABS = [
    { page: "items", label: _t("Items"), action: "stock.action_product_stock_view" },
    { page: "locations", label: _t("Locations"), action: "stock.action_view_quants" },
    { page: "movements", label: _t("Movements"), action: "stock.stock_move_line_action" },
];

/** The panels of a page and the app's colour, for a component that draws them with the template tecbase.Panels: load() asks the model's
 *  tecbase_panels (models/figures.py) for them. */
function usePanels(component) {
    const orm = useService("orm").silent;
    const menu = useService("menu");
    // Read at each render: opened by an address, the view starts before the menu knows its app (review F10).
    Object.defineProperty(component, "color", { get: () => APP_COLORS[menu.getCurrentApp()?.xmlid?.split(".")[0]] });
    component.panels = signal([]);
    const last = new KeepLast();
    return async ({ resModel, domain, page }, kwargs = {}) => {
        try {
            component.panels.set(await last.add(orm.call(resModel, "tecbase_panels", [domain, page], kwargs)));
        } catch {
            component.panels.set([]); // the server's log has the error; the page shows its empty state
        }
    };
}

/** The share of the biggest value, for the length of a bar or the height of a column. */
function share(panel, row) {
    const max = Math.max(...panel.rows.map(({ value }) => Math.abs(value))) || 1;
    return (Math.abs(row.value) / max) * 100;
}

/** The share of the columns' room under the zero line: the biggest negative value (review F6). */
function zero(panel) {
    const values = panel.rows.map(({ value }) => value);
    const low = -Math.min(0, ...values);
    return (low / (Math.max(0, ...values) + low || 1)) * 100;
}

/** A column's height and its foot: a positive value stands on the zero line, a negative one hangs below it (review F6). */
function column(panel, row) {
    const values = panel.rows.map(({ value }) => value);
    const low = -Math.min(0, ...values);
    const range = Math.max(0, ...values) + low || 1;
    return `height: ${(Math.abs(row.value) / range) * 100}%; bottom: ${((low + Math.min(0, row.value)) / range) * 100}%`;
}

/** The Dashboard view (run 8b D4): the panels that the report model's tecbase_panels gives for the search (models/figures.py). The figure
 *  cards stand above it as above every view of their screens (figure_cards.js). */
export class DashboardController extends Component {
    static template = "tecbase.DashboardView";
    static components = { Layout, SearchBar, CogMenu };
    props = useProps({ ...standardViewProps, page: t.string() });
    share = share;
    zero = zero;
    column = column;

    setup() {
        const load = usePanels(this);
        this.choose = (session) => load(this.props, { session_id: Number(session) }); // the Session Report's choice (run 8b D7)
        onWillStart(() => load(this.props));
        onWillUpdateProps((next) => load(next));
        this.searchBarToggler = useSearchBarToggler();
        this.action = useService("action");
        this.tabs = STOCK_TABS.some(({ page }) => page === this.props.page) ? STOCK_TABS : [];
        this.counts = signal({});
        if (this.tabs.length) {
            const orm = useService("orm").silent;
            const count = async ({ domain, page }) => {
                try {
                    this.counts.set(await orm.call("product.product", "tecbase_tab_counts", [domain, page]));
                } catch {
                    this.counts.set({}); // the tabs show no count
                }
            };
            onWillStart(() => count(this.props));
            onWillUpdateProps(count);
        }
    }

    openTab({ page, action }) {
        if (page !== this.props.page) {
            this.action.doAction(action, { clearBreadcrumbs: true });
        }
    }

    /** A record's name in a table (the stock page's items, P/erp-modules.js:58) opens its form. */
    openRecord({ res_model, res_id }) {
        this.action.doAction({ type: "ir.actions.act_window", res_model, res_id, views: [[false, "form"]] });
    }
}

/** The tills' board's panels of today (run 8a D6, run 8b T-5), under its figure cards; they follow its search, as the cards. */
export class BoardPanels extends Component {
    static template = "tecbase.BoardPanels";
    share = share;
    zero = zero;
    column = column;

    setup() {
        const load = usePanels(this);
        const { searchModel } = this.env;
        const search = () => load({ resModel: searchModel.resModel, domain: searchModel.domain, page: "today" });
        onMounted(search);
        useBus(searchModel, "update", search);
    }
}

export const dashboardView = {
    type: "dashboard",
    Controller: DashboardController,
    searchMenuTypes: ["filter", "favorite"],
    props: (genericProps) => ({ ...genericProps, page: genericProps.arch.getAttribute("page") || "" }),
};

registry.category("views").add("dashboard", dashboardView);
