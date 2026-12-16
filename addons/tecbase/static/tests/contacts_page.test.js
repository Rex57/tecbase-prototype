import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { animationFrame, click, edit, press, queryAllTexts, waitFor } from "@odoo/hoot-dom";
import { definePosStockModels } from "@pos_stock/../tests/unit/data/generate_model_definitions";
import { setupPosEnv } from "@point_of_sale/../tests/unit/utils";
import { contains, defineModels, fields, models, mountView, mountWithCleanup, onRpc } from "@web/../tests/web_test_helpers";
import { titleExtra } from "@tecbase_theme/title_bar/title_bar";

// Run 8 D10: the parts of the Contacts page stand on its list and its board alone, and each one does what Odoo's own part does.
describe.current.tags("desktop");
definePosStockModels();
beforeEach(async () => {
    await setupPosEnv(); // as in new_button.test.js
    onRpc("/web/domain/validate", () => true);
    onRpc("ir.exports", "search_read", () => []);
});

class Thing extends models.Model {
    name = fields.Char();
    city = fields.Char();
    _records = [{ id: 1, name: "Ada", city: "Ipoh" }, { id: 2, name: "Ben", city: "Melaka" }, { id: 3, name: "Cho", city: "Ipoh" }];
}
defineModels([Thing]);

const IPOH = { id: 5, name: "In Ipoh", domain: "[['city', '=', 'Ipoh']]", context: "{}", sort: "[]", user_ids: [], is_default: false };
const LIST = `<list><field name="name"/><field name="city" optional="hide"/></list>`;

async function mount(params = {}) {
    await mountView({ type: "list", resModel: "thing", arch: LIST, irFilters: [IPOH], config: { actionXmlId: "contacts.action_contacts", actionType: "ir.actions.act_window" }, ...params });
    await animationFrame();
}
const names = () => queryAllTexts(".o_data_row [name=name]");
/** The part of the title bar that the page gives to it. */
async function mountTitle() {
    const { Component, page } = titleExtra();
    await mountWithCleanup(Component, { props: { page } });
}

test("another list has none of the parts", async () => {
    await mount({ config: { actionXmlId: "sale.action_orders" } });
    expect(".o_tecbase_contact_filters, .o_tecbase_contact_tools").toHaveCount(0);
    expect(".o_list_button_add").toHaveText("New quotation");
    expect(titleExtra()).toBe(null);
});

test("a saved segment filters the table, and All segments clears it", async () => {
    await mount();
    expect(".o_tecbase_segment").toHaveText("All segments");
    await contains(".o_tecbase_segment").click();
    expect(queryAllTexts(".o_tecbase_segment_menu .o-dropdown-item")).toEqual(["All segments", "In Ipoh"]);
    await contains(".o_tecbase_segment_menu .o-dropdown-item:contains(In Ipoh)").click();
    expect(names()).toEqual(["Ada", "Cho"]);
    expect(".o_tecbase_segment").toHaveText("In Ipoh");
    await contains(".o_tecbase_segment").click();
    await contains(".o_tecbase_segment_menu .o-dropdown-item:contains(In Ipoh)").click(); // once more: it stays
    expect(names()).toEqual(["Ada", "Cho"]);
    await contains(".o_tecbase_segment").click();
    await contains(".o_tecbase_segment_menu .o-dropdown-item:contains(All segments)").click();
    expect(names()).toEqual(["Ada", "Ben", "Cho"]);
});

test("New segment saves the present search under a name, and refuses an empty name", async () => {
    onRpc("ir.filters", "create_filter", ({ args: [filter] }) => {
        expect.step([filter.name, filter.domain, filter.model_id]);
        return [8];
    });
    await mount({ searchViewArch: `<search><filter name="ben" string="Is Ben" domain="[('name', '=', 'Ben')]"/></search>`, context: { search_default_ben: 1 } });
    await contains(".o_tecbase_new_segment").click();
    for (const name of ["", "   ", "\t"]) {
        await click(".modal input");
        await edit(name);
        await press("Enter");
        await animationFrame();
        expect(".modal .btn-primary").not.toBeEnabled();
        expect(".modal").toHaveCount(1);
    }
    expect.verifySteps([]);
    await click(".modal input");
    await edit(" Only Ben ");
    await animationFrame();
    await contains(".modal .btn-primary").click();
    expect.verifySteps([["Only Ben", `[("name", "=", "Ben")]`, "thing"]]);
    expect(".modal").toHaveCount(0);
    expect(".o_tecbase_segment").toHaveText("Only Ben");
    expect(names()).toEqual(["Ben"]);
});

test("New segment refuses a name that the list has already", async () => {
    onRpc("ir.filters", "create_filter", ({ args: [filter] }) => {
        expect.step(filter.name);
        return [8];
    });
    await mount();
    await contains(".o_tecbase_new_segment").click();
    for (const name of ["In Ipoh", "in ipoh", "  IN IPOH "]) {
        await click(".modal input");
        await edit(name);
        await press("Enter");
        await animationFrame();
        expect(".modal [role=alert]").toHaveText("A segment with this name exists already.");
        expect(".modal .btn-primary").not.toBeEnabled();
    }
    expect.verifySteps([]);
    await click(".modal input");
    await edit("In Ipoh 2");
    await animationFrame();
    expect(".modal [role=alert]").toHaveCount(0);
    await contains(".modal .btn-primary").click();
    expect.verifySteps(["In Ipoh 2"]);
});

test("a rule of Advanced filters filters the table, and Clear filters takes it off", async () => {
    await mount();
    expect(".o_tecbase_clear").toHaveCount(0);
    await contains(".o_tecbase_advanced").click();
    await contains(".modal .btn-primary").click(); // Odoo's first rule: the id is 1
    expect(names()).toEqual(["Ada"]);
    await contains(".o_tecbase_clear").click();
    expect(names()).toEqual(["Ada", "Ben", "Cho"]);
});

test("Columns shows and hides a column, and the choice stays", async () => {
    await mount();
    expect("th[data-name=city]").toHaveCount(0);
    await contains(".o_tecbase_columns_button").click();
    await contains(".o_tecbase_columns input[name=city]").click();
    expect("th[data-name=city]").toHaveCount(1);
    await contains(".o_tecbase_columns input[name=city]").click();
    expect("th[data-name=city]").toHaveCount(0);
    await contains(".o_tecbase_columns input[name=city]").click();
    await mount(); // the page once more
    expect("th[data-name=city]").toHaveCount(2);
});

test("Export opens Odoo's export for the rows on the screen, and for the ticked ones", async () => {
    onRpc("/web/export/get_fields", async (request) => {
        const { params } = await request.json();
        expect.step(params.domain);
        return [];
    });
    onRpc("/web/export/formats", () => [{ tag: "csv", label: "CSV" }]);
    await mount({ domain: [["city", "=", "Ipoh"]] });
    await contains(".o_tecbase_export").click();
    await waitFor(".modal .o_export_data_dialog, .modal:contains(Export)");
    expect.verifySteps([[["city", "=", "Ipoh"]]]);
    await press("Escape");
    await animationFrame();
    await contains(".o_data_row:eq(1) input").click();
    await contains(".o_tecbase_export").click();
    expect.verifySteps([[["id", "in", [3]]]]);
});

test("no Export without the right to it", async () => {
    onRpc("has_group", ({ args }) => args[1] !== "base.group_allow_export");
    await mount();
    expect(".o_tecbase_columns_button").toHaveCount(1);
    expect(".o_tecbase_export").toHaveCount(0);
});

test("the title bar gets the number, Import and Add contact; the list bar has no second button", async () => {
    await mount();
    expect(".o_list_button_add").toHaveCount(0);
    await mountTitle();
    expect(".o_tecbase_contact_count").toHaveText("3 contacts");
    expect(queryAllTexts(".o_tecbase_title_actions button")).toEqual(["Import", "Add contact"]);
    await contains(".o_tecbase_advanced").click();
    await contains(".modal .btn-primary").click();
    await animationFrame();
    expect(".o_tecbase_contact_count").toHaveText("1 contact");
});

for (const type of ["list", "kanban"]) {
    test(`neither Import nor Add contact in a ${type} in which the user may not create`, async () => {
        const arch = type === "list" ? LIST.replace("<list", "<list create='0'") : `<kanban create="0"><templates><t t-name="card"><field name="name"/></t></templates></kanban>`;
        await mount({ type, arch });
        await mountTitle();
        expect(".o_tecbase_contact_count").toHaveText("3 contacts");
        expect(".o_tecbase_title_actions button").toHaveCount(0);
    });
}
