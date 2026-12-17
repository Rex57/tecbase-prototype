import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { animationFrame, click, waitFor } from "@odoo/hoot-dom";
import { definePosStockModels } from "@pos_stock/../tests/unit/data/generate_model_definitions";
import { setupPosEnv } from "@point_of_sale/../tests/unit/utils";
import { defineModels, fields, getService, models, mountView, mountWithCleanup } from "@web/../tests/web_test_helpers";
import { WebClient } from "@web/webclient/webclient";

// Run 8b D6: "+ Add a line" ends the set-up lists of one table (add_line.js), by the action of the screen; its click is New's.
describe.current.tags("desktop");
definePosStockModels();
beforeEach(() => setupPosEnv()); // as in new_button.test.js

class Thing extends models.Model {
    name = fields.Char();
    line_ids = fields.One2many({ relation: "thing", relation_field: "parent_id" });
    parent_id = fields.Many2one({ relation: "thing" });
    _records = [{ id: 1, name: "A" }, { id: 2, name: "B", parent_id: 1 }];
    _views = { form: `<form><field name="name"/></form>` };
}
defineModels([Thing]);

const NAMED = "product.product_tag_action"; // Sales / Configuration / Products / Product Tags
const list = (attrs = "") => `<list ${attrs}><field name="name"/></list>`;
const mount = (actionXmlId, attrs) => mountView({ type: "list", resModel: "thing", arch: list(attrs), config: { actionXmlId } });

test("a list of the table ends with the row, after its last record", async () => {
    await mount(NAMED);
    expect(".o_tecbase_add_line").toHaveText("Add a line");
    expect(".o_data_row + .o_tecbase_add_line:not(:has(~ .o_data_row))").toHaveCount(1);
    expect(".o_data_row").toHaveCount(2);
});

for (const action of ["base.action_country", undefined]) {
    test(`a list of ${action} has no row`, async () => {
        await mount(action);
        expect(".o_data_row").toHaveCount(2);
        expect(".o_tecbase_add_line").toHaveCount(0);
    });
}

test("a list of the table on which the user may not create has no row", async () => {
    await mount(NAMED, 'create="0"');
    expect(".o_data_row").toHaveCount(2);
    expect(".o_tecbase_add_line").toHaveCount(0);
});

test("a grouped list of the table ends with the row, after its last group, and no group has one", async () => {
    await mountView({ type: "list", resModel: "thing", arch: list(), groupBy: ["name"], config: { actionXmlId: NAMED } });
    expect(".o_group_header").toHaveCount(2);
    await click(".o_group_header:last");
    await animationFrame();
    expect(".o_data_row").toHaveCount(1);
    expect(".o_tecbase_add_line").toHaveCount(1);
    expect(".o_data_row + .o_tecbase_add_line:last-child").toHaveCount(1);
});

test("the lines of a form keep Odoo's own row", async () => {
    await mountView({ type: "form", resModel: "thing", resId: 1, arch: `<form><field name="line_ids">${list('editable="bottom"')}</field></form>`, config: { actionXmlId: NAMED } });
    expect(".o_field_x2many_list_row_add").toHaveCount(1);
    expect(".o_tecbase_add_line").toHaveCount(0);
});

test("a click on a list edited in place adds a line in place", async () => {
    await mount(NAMED, 'editable="bottom"');
    await click(".o_tecbase_add_line button");
    await animationFrame();
    expect(".o_data_row").toHaveCount(3);
    expect(".o_data_row.o_selected_row + .o_tecbase_add_line").toHaveCount(1);
    expect(".modal").toHaveCount(0);
});

test("a click on a list not edited in place opens a new record, as New does", async () => {
    await mountWithCleanup(WebClient);
    await getService("action").doAction({ type: "ir.actions.act_window", xml_id: NAMED, res_model: "thing", views: [[false, "list"], [false, "form"]] });
    await click(".o_tecbase_add_line button");
    await waitFor(".o_form_view .o_field_widget[name=name] input");
    // Odoo's full page here; the Pop-up where tecbase_form_dialog is installed (TestAddLine.test_popup shows that one).
    expect(".o_form_view .o_field_widget[name=name] input").toHaveValue("");
    expect(".o_form_view").toHaveCount(1);
});
