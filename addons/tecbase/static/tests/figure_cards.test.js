import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { animationFrame, queryAllTexts } from "@odoo/hoot-dom";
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
defineModels([Thing]);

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

for (const [type, action] of [["list", "stock.action_picking_type_list"], ["list", undefined], ["form", "stock.stock_picking_type_action"]]) {
    test(`a ${type} of ${action} asks for none`, async () => {
        await mount(type, action);
        expect.verifySteps([]);
        expect(".o_tecbase_figures").toHaveCount(0);
    });
}
