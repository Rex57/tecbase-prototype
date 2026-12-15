import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { animationFrame, queryAllTexts, queryRect, waitFor } from "@odoo/hoot-dom";
import { definePosModels } from "@point_of_sale/../tests/unit/data/generate_model_definitions";
import { setupPosEnv } from "@point_of_sale/../tests/unit/utils";
import { defineModels, fields, models, mountView, onRpc } from "@web/../tests/web_test_helpers";

// Run 8a D5: the cards stand on four screens only; no other screen asks the server for figures.
describe.current.tags("desktop");
definePosModels();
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
class Operation extends models.Model {
    _name = "stock.picking.type";
    name = fields.Char();
}
defineModels([Thing, Operation]);

async function mount(type, actionXmlId) {
    const arch = `<${type}><field name="name"/></${type}>`;
    await mountView({ type, resModel: "thing", resId: type === "form" ? 1 : undefined, arch, domain: [["name", "=", "A"]], config: { actionXmlId } });
    await animationFrame();
}

test("one of the four screens asks for the figures of its search", async () => {
    await mount("list", "stock.stock_picking_type_action");
    expect.verifySteps([[[["name", "=", "A"]]]]);
    expect(queryAllTexts(".o_tecbase_figure > *")).toEqual(["Late", "2"]); // no note: no line for it
    expect(".o_tecbase_figures + .o_control_panel").toHaveCount(1);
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

for (const [type, action] of [["list", "stock.action_picking_type_list"], ["list", undefined], ["form", "stock.stock_picking_type_action"]]) {
    test(`a ${type} of ${action} asks for none`, async () => {
        await mount(type, action);
        expect.verifySteps([]);
        expect(".o_tecbase_figures").toHaveCount(0);
    });
}
