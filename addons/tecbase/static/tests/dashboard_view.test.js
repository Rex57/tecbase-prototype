import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { animationFrame, click, queryAll, queryAllTexts, select, waitFor } from "@odoo/hoot-dom";
import { definePosStockModels } from "@pos_stock/../tests/unit/data/generate_model_definitions";
import { setupPosEnv } from "@point_of_sale/../tests/unit/utils";
import { defineActions, defineModels, fields, getService, mockService, models, mountView, mountWithCleanup, onRpc, toggleMenuItem, toggleSearchBarMenu } from "@web/../tests/web_test_helpers";
import { WebClient } from "@web/webclient/webclient";

// Run 8b D4: the Dashboard view draws the panels that the report model's tecbase_panels gives for the search.
describe.current.tags("desktop");
definePosStockModels();
beforeEach(() => setupPosEnv()); // as in new_button.test.js

class Revenue extends models.Model {
    name = fields.Char();
    amount = fields.Float();
    _records = [{ id: 1, name: "A", amount: 10 }];
    _views = {
        dashboard: `<dashboard page="sales"/>`,
        graph: `<graph><field name="name"/></graph>`,
        pivot: `<pivot><field name="name" type="row"/></pivot>`,
        list: `<list><field name="name"/></list>`,
        search: `<search><filter name="big" string="Big" domain="[('amount', '>', 5)]"/></search>`,
    };
}
// Run 8b D8: the stock page's three tabs, a Dashboard page each of its own menu's action.
class Stock extends models.Model {
    name = fields.Char();
    _records = [{ id: 1, name: "Bolt" }];
    _views = {
        "dashboard,1": `<dashboard page="items"/>`,
        "dashboard,2": `<dashboard page="locations"/>`,
        "dashboard,3": `<dashboard page="movements"/>`,
        list: `<list><field name="name"/></list>`,
        search: `<search><filter name="bolt" string="Bolt" domain="[('name', '=', 'Bolt')]"/></search>`,
    };
}
defineModels([Revenue, Stock]);
defineActions(["stock.action_product_stock_view", "stock.action_view_quants", "stock.stock_move_line_action"].map((xml_id, index) => ({
    id: index + 1, xml_id, type: "ir.actions.act_window", res_model: "stock", views: [[index + 1, "dashboard"], [false, "list"]],
})));

const PANELS = [
    { key: "month", kind: "columns", title: "Revenue by month", wide: true, rows: [{ label: "Oct", value: 100, text: "RM 100.00" }, { label: "Nov", value: 50, text: "RM 50.00" }] },
    { key: "category", kind: "bars", title: "By category", wide: false, rows: [{ label: "Doors", value: 200, text: "RM 200.00" }, { label: "Sensors", value: 50, text: "RM 50.00" }] },
    { key: "mix", kind: "lines", title: "New and returning", wide: false, rows: [{ label: "New customers this month", text: "27" }, { label: "Repeat rate", text: "68%" }] },
    { key: "people", kind: "table", title: "Quotations and orders", wide: false, columns: [{ label: "Salesperson", numeric: false }, { label: "Orders", numeric: true }], rows: [["Ann", "3"], ["Bob", "12"]] },
];

function answer(panels) {
    onRpc("revenue", "tecbase_panels", ({ args }) => {
        expect.step(args);
        return panels;
    });
}

const mount = () => mountView({ type: "dashboard", resModel: "revenue", domain: [["name", "=", "A"]] });

test("each kind of panel draws the rows of a fixed answer", async () => {
    answer(PANELS);
    await mount();
    expect.verifySteps([[[["name", "=", "A"]], "sales"]]);
    expect(queryAllTexts(".o_tecbase_panel h2")).toEqual(["Revenue by month", "By category", "New and returning", "Quotations and orders"]);
    expect(".o_tecbase_wide").toHaveAttribute("data-panel", "month");
    // Columns: the height of each against the biggest, its value under the mouse and for a screen reader.
    expect(queryAll(".o_tecbase_column b").map((b) => b.style.height)).toEqual(["100%", "50%"]);
    expect(queryAllTexts(".o_tecbase_column span")).toEqual(["Oct", "Nov"]);
    expect(queryAll(".o_tecbase_column").map((column) => column.dataset.value)).toEqual(["RM 100.00", "RM 50.00"]);
    expect(".o_tecbase_columns").toHaveAttribute("aria-label", "Revenue by month: Oct RM 100.00, Nov RM 50.00");
    // Bars: the length of each against the biggest.
    expect(queryAll(".o_tecbase_bars b").map((b) => b.style.width)).toEqual(["100%", "25%"]);
    expect(queryAllTexts(".o_tecbase_bars li :is(span, em)")).toEqual(["Doors", "RM 200.00", "Sensors", "RM 50.00"]);
    // Lines and a table, its numbers at the right.
    expect(queryAllTexts(".o_tecbase_lines :is(dt, dd)")).toEqual(["New customers this month", "27", "Repeat rate", "68%"]);
    expect(queryAllTexts(".o_tecbase_mini :is(th, td)")).toEqual(["Salesperson", "Orders", "Ann", "3", "Bob", "12"]);
    expect(queryAllTexts(".o_tecbase_mini .text-end")).toEqual(["Orders", "3", "12"]);
    expect(".o_tecbase_panel_empty").toHaveCount(0);
    expect(".o_tecbase_tabs").toHaveCount(0); // a report has no tabs: only the stock page
});

test("a negative value hangs below the zero line, with its sign in its value (review F6)", async () => {
    answer([{ ...PANELS[0], rows: [{ label: "Oct", value: 300, text: "RM 300.00" }, { label: "Nov", value: -100, text: "RM -100.00" }] }]);
    await mount();
    // 300 up and 100 down: the zero line at a quarter of the height.
    expect.verifySteps([[[["name", "=", "A"]], "sales"]]);
    expect(".o_tecbase_columns").toHaveAttribute("style", "--tecbase-zero: 25%;");
    expect(queryAll(".o_tecbase_column b").map((b) => [b.style.height, b.style.bottom])).toEqual([["75%", "25%"], ["25%", "0%"]]);
    expect(".o_tecbase_column:last-child b").toHaveClass("o_tecbase_negative");
    expect(queryAll(".o_tecbase_column").map((column) => column.dataset.value)).toEqual(["RM 300.00", "RM -100.00"]);
});

test("the total row of a table stands out (review F9)", async () => {
    answer([{ ...PANELS[3], total: true }, { ...PANELS[3], key: "plain" }]);
    await mount();
    expect.verifySteps([[[["name", "=", "A"]], "sales"]]);
    expect(queryAll(".o_tecbase_mini tr.o_tecbase_total").map((row) => row.innerText.replace(/\s+/g, " ").trim())).toEqual(["Bob 12"]);
});

test("an empty answer shows the empty text, and so does a panel with no row", async () => {
    answer([]);
    await mount();
    expect(".o_tecbase_panel").toHaveCount(0);
    expect(".o_tecbase_panels").toHaveText("No figures for this search.");
    answer([{ ...PANELS[1], rows: [] }]);
    await mount();
    expect(".o_tecbase_panel .o_tecbase_panel_empty").toHaveText("No figures for this search.");
    expect(".o_tecbase_bars").toHaveCount(0);
    expect.verifySteps([[[["name", "=", "A"]], "sales"], [[["name", "=", "A"]], "sales"]]);
});

test("the panels take the app's colour when the app is known only after the view starts (review F10)", async () => {
    let app;
    mockService("menu", { getCurrentApp: () => app });
    const panels = Promise.withResolvers();
    onRpc("revenue", "tecbase_panels", () => panels.promise);
    const view = mount();
    await animationFrame();
    app = { xmlid: "crm.crm_menu_root" };
    panels.resolve(PANELS);
    await view;
    await animationFrame();
    expect(".o_tecbase_panels").toHaveCount(1);
    expect(".o_view_controller").toHaveAttribute("style", "--tecbase-app: #c2410c;");
});

test("the stock page's look (review F8): an item's name opens its record, its code under it; a signed quantity's tone; a card's type and address", async () => {
    mockService("action", { doAction: (action) => expect.step(action) });
    answer([
        { key: "items", kind: "table", title: "Items", wide: true, columns: [{ label: "Item", numeric: false }, { label: "Quantity", numeric: true }, { label: "Out", numeric: true }],
          rows: [[{ text: "Bolt", code: "PB", res_model: "product.product", res_id: 7 }, { text: "+5", tone: "in" }, { text: "-2", tone: "out" }]] },
        { key: "location_1", kind: "lines", title: "WH/Stock", meta: "Internal · Shah Alam", card: true, rows: [{ label: "Warehouse", text: "WH" }] },
    ]);
    await mount();
    expect.verifySteps([[[["name", "=", "A"]], "sales"]]);
    expect(".o_tecbase_mini td:first-child .o_tecbase_record").toHaveText("Bolt");
    expect(".o_tecbase_mini td:first-child .o_tecbase_code").toHaveText("PB");
    expect(queryAll(".o_tecbase_mini td").slice(1).map((td) => [td.innerText.trim(), td.className])).toEqual([["+5", "text-end o_tecbase_in"], ["-2", "text-end o_tecbase_out"]]);
    expect(".o_tecbase_card .o_tecbase_panel_meta").toHaveText("Internal · Shah Alam");
    await click(".o_tecbase_record");
    expect.verifySteps([{ type: "ir.actions.act_window", res_model: "product.product", res_id: 7, views: [[false, "form"]] }]);
});

test("a new search asks again, with the new domain", async () => {
    answer(PANELS);
    await mountView({ type: "dashboard", resModel: "revenue" });
    await toggleSearchBarMenu();
    await toggleMenuItem("Big");
    await animationFrame();
    expect.verifySteps([[[], "sales"], [[["amount", ">", 5]], "sales"]]);
});

test("the view buttons show Dashboard, Graph, Pivot and List, and the Dashboard comes back", async () => {
    answer(PANELS);
    await mountWithCleanup(WebClient);
    await getService("action").doAction({
        type: "ir.actions.act_window", res_model: "revenue",
        views: [[false, "dashboard"], [false, "graph"], [false, "pivot"], [false, "list"]],
    });
    expect(queryAll(".o_switch_view").map((button) => button.dataset.tooltip)).toEqual(["Dashboard", "Graph", "Pivot", "List"]);
    expect(".o_switch_view.o_dashboard").toHaveClass("active");
    await click(".o_switch_view.o_graph");
    await waitFor(".o_graph_view");
    await click(".o_switch_view.o_dashboard");
    await waitFor(".o_tecbase_panel");
    expect(".o_tecbase_panel").toHaveCount(4);
    expect.verifySteps([[[], "sales"], [[], "sales"]]);
});

test("a table with more rows than its page says how many it shows (run 8b T-11)", async () => {
    const table = { key: "items", kind: "table", title: "Items", wide: true, columns: [{ label: "Item", numeric: false }], rows: [["Bolt"]] };
    answer([{ ...table, note: "80 of 81 products: the List view shows them all." }, { ...table, key: "all", note: "" }]);
    await mount();
    expect.verifySteps([[[["name", "=", "A"]], "sales"]]);
    expect(".o_tecbase_panel_note").toHaveCount(1);
    expect("[data-panel=items] .o_tecbase_panel_note").toHaveText("80 of 81 products: the List view shows them all.");
});

test("the Session Report's choice asks for the chosen session, and Export PDF links Odoo's PDF (run 8b D7)", async () => {
    const report = (chosen) => [{
        key: "payments", kind: "table", title: "Payments", wide: true, total: true, columns: [{ label: "Shop, 4 Dec", numeric: false }, { label: "Expected", numeric: true }],
        rows: [["Cash", "RM 10.00"], ["Total", "RM 10.00"]], chosen, choices: [{ id: 7, label: "Shop/0007, 4 Dec" }, { id: 6, label: "Shop/0006, 3 Dec" }],
        pdf: `/report/pdf/point_of_sale.report_saledetails?options=${chosen}`,
    }];
    onRpc("revenue", "tecbase_panels", ({ args, kwargs }) => {
        expect.step([args, kwargs.session_id]);
        return report(kwargs.session_id || 7);
    });
    await mount();
    expect(".o_tecbase_choice").toHaveValue("7");
    expect(".o_tecbase_panel_tools a").toHaveAttribute("href", "/report/pdf/point_of_sale.report_saledetails?options=7");
    await select("6", { target: ".o_tecbase_choice" });
    await animationFrame();
    expect(".o_tecbase_choice").toHaveValue("6");
    expect(".o_tecbase_panel_tools a").toHaveAttribute("href", "/report/pdf/point_of_sale.report_saledetails?options=6");
    expect.verifySteps([[[[["name", "=", "A"]], "sales"], undefined], [[[["name", "=", "A"]], "sales"], 6]]);
});

test("the stock page's tabs open each of its three pages, and a search filters the page (run 8b D8)", async () => {
    onRpc("stock", "tecbase_panels", ({ args }) => {
        expect.step(args);
        return [];
    });
    onRpc("product.product", "tecbase_tab_counts", ({ args }) => {
        expect.step(["counts", ...args]);
        return { items: 12, locations: 3, movements: 214 };
    });
    await mountWithCleanup(WebClient);
    await getService("action").doAction("stock.action_product_stock_view");
    // Each tab with the count of its page, as the prototype's (P/erp-modules.js:46, erp.css:60).
    expect(queryAllTexts(".o_tecbase_tabs button").map((text) => text.replace(/\s+/, " "))).toEqual(["Items 12", "Locations 3", "Movements 214"]);
    expect(queryAllTexts(".o_tecbase_tabs button span")).toEqual(["12", "3", "214"]);
    for (const tab of ["Locations", "Movements"]) {
        await click(`.o_tecbase_tabs button:contains(${tab})`);
        await waitFor(`.o_tecbase_tabs [aria-selected=true]:contains(${tab})`);
    }
    expect(".o_tecbase_tabs [aria-selected=true]").toHaveText(/^Movements\s+214$/);
    expect(".o_switch_view.o_list").toHaveCount(1); // Odoo's list one click away
    await toggleSearchBarMenu();
    await toggleMenuItem("Bolt");
    await animationFrame();
    expect.verifySteps([[[], "items"], ["counts", [], "items"], [[], "locations"], ["counts", [], "locations"], [[], "movements"], ["counts", [], "movements"],
                        [[["name", "=", "Bolt"]], "movements"], ["counts", [["name", "=", "Bolt"]], "movements"]]);
});
