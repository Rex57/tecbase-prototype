import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { animationFrame, click, queryAllTexts, queryRect, waitFor } from "@odoo/hoot-dom";
import { definePosStockModels } from "@pos_stock/../tests/unit/data/generate_model_definitions";
import { setupPosEnv } from "@point_of_sale/../tests/unit/utils";
import { defineModels, fields, mockService, models, mountView, onRpc } from "@web/../tests/web_test_helpers";

// Run 8a D5, run 8 D8: the cards stand on their own screens only; no other screen asks the server for figures.
describe.current.tags("desktop");
definePosStockModels();
beforeEach(async () => {
    await setupPosEnv(); // as in new_button.test.js
    onRpc("thing", "tecbase_figures", ({ args }) => {
        expect.step(args);
        return [{ key: "late", label: "Late", value: "2", note: "", tone: "bad" }];
    });
});

class Thing extends models.Model {
    name = fields.Char();
    _records = [{ id: 1, name: "A" }];
}
class HrExpense extends models.Model {
    _name = "hr.expense";
    name = fields.Char();
    _records = [{ id: 1, name: "Taxi" }];
}
defineModels([Thing, HrExpense]);

async function mount(type, actionXmlId) {
    const field = `<field name="name"/>`;
    const arch = type === "kanban" ? `<kanban><templates><t t-name="card">${field}</t></templates></kanban>` : `<${type}>${field}</${type}>`;
    await mountView({ type, resModel: "thing", resId: type === "form" ? 1 : undefined, arch, domain: [["name", "=", "A"]], config: { actionXmlId } });
    await animationFrame();
}

test("one of the screens asks for the figures of its search", async () => {
    await mount("list", "stock.stock_picking_type_action");
    expect.verifySteps([[[["name", "=", "A"]]]]);
    expect(queryAllTexts(".o_tecbase_figure > *")).toEqual(["Late", "2"]); // no note: no line for it
    expect(".o_tecbase_figures + .o_control_panel").toHaveCount(1);
});

test("a screen of a model with more than one set of cards asks for its own set", async () => {
    await mount("list", "crm.crm_opportunity_report_action_lead");
    expect.verifySteps([[[["name", "=", "A"]], "leads"]]);
});

test("the tills' board has today's panels between its cards and its till cards, for its search", async () => {
    onRpc("thing", "tecbase_panels", ({ args }) => {
        expect.step(args);
        return [{ key: "products", kind: "bars", title: "Top products today", wide: false, rows: [{ label: "Kopi", value: 4, text: "4" }] }];
    });
    await mount("kanban", "point_of_sale.action_pos_config_kanban");
    await waitFor(".o_tecbase_board_panels .o_tecbase_panel");
    expect.verifySteps([[[["name", "=", "A"]], "today"], [[["name", "=", "A"]]]]); // the panels, then the cards
    expect(".o_tecbase_figures + .o_tecbase_board_panels + .o_control_panel").toHaveCount(1);
    expect(queryAllTexts(".o_tecbase_board_panels .o_tecbase_bars li :is(span, em)")).toEqual(["Kopi", "4"]);
});

test("four empty cards hold the place until the figures come", async () => {
    const figures = Promise.withResolvers();
    onRpc("thing", "tecbase_figures", () => figures.promise);
    await mount("list", "stock.stock_picking_type_action");
    expect(".o_tecbase_figure[aria-hidden=true]:not([data-figure])").toHaveCount(4);
    const height = queryRect(".o_tecbase_figures").height;
    figures.resolve(["a", "b", "c", "d"].map((key) => ({ key, label: key, value: "1", note: "n", tone: false })));
    await waitFor("[data-figure=d]");
    expect(".o_tecbase_figure:not([aria-hidden])").toHaveCount(4);
    expect(queryRect(".o_tecbase_figures").height).toBe(height);
});

for (const action of ["crm.crm_opportunity_report_action_lead", "crm.crm_activity_report_action", "stock.stock_move_action", "point_of_sale.action_report_pos_order_all", "hr_expense.hr_expense_actions_all"]) {
    test(`a page of three cards holds three places until its figures come: ${action} (review F13)`, async () => {
        onRpc("thing", "tecbase_figures", () => new Promise(() => {}));
        await mount("list", action);
        expect(".o_tecbase_figure[aria-hidden=true]").toHaveCount(3);
    });
}

test("the stock value comes in a call of its own: the other cards do not wait for it", async () => {
    const figure = (key) => ({ key, label: key, value: "1", note: "", tone: false });
    const value = Promise.withResolvers();
    onRpc("stock.picking.type", "tecbase_figures", () => [figure("ready"), figure("late"), figure("waiting")]);
    onRpc("stock.picking.type", "tecbase_stock_value", () => value.promise);
    await mountView({ type: "list", resModel: "stock.picking.type", arch: "<list><field name='name'/></list>", config: { actionXmlId: "stock.stock_picking_type_action" } });
    await animationFrame();
    expect("[data-figure]").toHaveCount(3);
    expect(".o_tecbase_figure").toHaveCount(4);
    value.resolve([]); // no right to it
    await animationFrame();
    expect(".o_tecbase_figure").toHaveCount(3);
});

test("the To do strip stands on the Invoicing Dashboard alone, and its button opens the line's action", async () => {
    onRpc("account.journal", "tecbase_todo", () => [{ key: "check", label: "2 invoices to check", note: "", action: { type: "ir.actions.act_window", res_model: "thing", domain: [["id", "=", 1]] } }]);
    mockService("action", { doAction: ({ domain }) => expect.step(domain) });
    await mount("list", "stock.stock_picking_type_action");
    expect(".o_tecbase_todo").toHaveCount(0);
    await mount("kanban", "account.open_account_journal_dashboard_kanban");
    expect.verifySteps([[[["name", "=", "A"]]], [[["name", "=", "A"]]]]); // the figures of both
    expect(queryAllTexts(".o_tecbase_todo li :is(strong, small, button)")).toEqual(["2 invoices to check", "Review"]); // no note: no line for it
    await click(".o_tecbase_todo button");
    expect.verifySteps([[["id", "=", 1]]]);
});

test("the cards of Expenses Analysis set no filter on a click: they are not My Expenses' three amounts (run 8b T-6)", async () => {
    onRpc("hr.expense", "tecbase_figures", ({ args }) => {
        expect.step(args);
        return [{ key: "submitted", label: "Waiting approval", value: "1", note: "1 expense", tone: "warn" }];
    });
    await mountView({ type: "list", resModel: "hr.expense", arch: "<list><field name='name'/></list>", config: { actionXmlId: "hr_expense.hr_expense_actions_all" } });
    await animationFrame();
    expect.verifySteps([[[], "analysis"]]);
    expect("[data-figure=submitted]").toHaveCount(1);
    expect("button.o_tecbase_figure").toHaveCount(0);
    await click("[data-figure=submitted]");
    await animationFrame();
    expect(".o_searchview_facet").toHaveCount(0);
    expect.verifySteps([]);
});

for (const [type, action] of [["list", "stock.action_picking_type_list"], ["list", undefined], ["form", "stock.stock_picking_type_action"]]) {
    test(`a ${type} of ${action} asks for none`, async () => {
        await mount(type, action);
        expect.verifySteps([]);
        expect(".o_tecbase_figures").toHaveCount(0);
    });
}
