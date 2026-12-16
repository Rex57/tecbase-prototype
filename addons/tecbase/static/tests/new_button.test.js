import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { definePosStockModels } from "@pos_stock/../tests/unit/data/generate_model_definitions";
import { setupPosEnv } from "@point_of_sale/../tests/unit/utils";
import { defineModels, fields, models, mountView, mountWithCleanup, onRpc } from "@web/../tests/web_test_helpers";
import { SaleTemplateDropdown } from "@sale_management/views/components/template_dropdown";
import "@tecbase/hierarchy_button";

// Run 8a D9: the New button says what it makes, from one table by the action of the screen.
describe.current.tags("desktop");
definePosStockModels();
beforeEach(() => setupPosEnv()); // in this bundle a service of the till starts in every test, and reads the till's models

class Thing extends models.Model {
    name = fields.Char();
    parent_id = fields.Many2one({ relation: "thing" });
    child_ids = fields.One2many({ relation: "thing", relation_field: "parent_id" });
    _records = [{ id: 1, name: "A" }];
}
defineModels([Thing]);

const ARCH = {
    list: (create) => `<list create="${create}"><field name="name"/></list>`,
    hierarchy: (create) => `<hierarchy create="${create}" child_field="child_ids"><field name="name"/><templates><t t-name="hierarchy-box"><field name="name"/></t></templates></hierarchy>`,
    kanban: (create) => `<kanban create="${create}"><templates><t t-name="card"><field name="name"/></t></templates></kanban>`,
};
const BUTTON = { list: ".o_list_button_add", kanban: ".o-kanban-button-new", hierarchy: ".o_hierarchy_button_add" };
const mount = (type, actionXmlId, create = "1") => mountView({ type, resModel: "thing", arch: ARCH[type](create), config: { actionXmlId } });

for (const type of ["list", "kanban", "hierarchy"]) {
    test(`a ${type} of the table shows its text`, async () => {
        await mount(type, "sale.action_orders");
        expect(BUTTON[type]).toHaveText("New quotation");
    });

    test(`a ${type} that is not in the table, or has no action, shows "New"`, async () => {
        await mount(type, "base.action_country");
        expect(BUTTON[type]).toHaveText("New");
    });

    test(`a ${type} in which no one may create has no button`, async () => {
        await mount(type, "sale.action_orders", "0");
        expect(BUTTON[type]).toHaveCount(0);
        expect(`.o_${type}_view`).toHaveCount(1);
    });
}

test("a list without an action shows New", async () => {
    await mount("list", undefined);
    expect(BUTTON.list).toHaveText("New");
});

// Sales' own button, with or without quotation templates: its text on the list, and "New" on an order's page as on every record.
for (const templates of [[], [{ id: 1, name: "Doors" }]]) {
    for (const [viewType, text] of [["list", "New quotation"], ["form", "New"]]) {
        test(`Sales' button on a ${viewType} with ${templates.length} templates`, async () => {
            onRpc("sale.order.template", "search_read", () => templates);
            onRpc("has_group", () => false);
            await mountWithCleanup(SaleTemplateDropdown, { componentEnv: { config: { actionXmlId: "sale.action_orders", viewType } }, props: { newButtonClasses: "btn o_new" } });
            expect(".o_new").toHaveText(text);
        });
    }
}
