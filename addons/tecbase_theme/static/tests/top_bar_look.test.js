import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { animationFrame, queryAll, queryAllTexts, queryFirst, queryOne } from "@odoo/hoot-dom";
import { Component, xml } from "@odoo/owl";
import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import {
    contains,
    defineActions,
    defineMenus,
    defineModels,
    fields,
    getService,
    models,
    mountView,
    mountWithCleanup,
    onRpc,
} from "@web/../tests/web_test_helpers";
import { OfflinePlugin } from "@web/core/offline/offline_plugin";
import { registry } from "@web/core/registry";
import { WebClient } from "@web/webclient/webclient";

// D11 (the owner's look check after CRM): the prototype's top bar (product-navigation.css .global-nav, .gn-top, .gn-app)
// and kanban column header (app-records.css .or-col header, .or-col-bar).
describe.current.tags("desktop");
defineMailModels();

class Partner extends models.Model {
    _name = "partner";
    name = fields.Char();
    state = fields.Selection({ selection: [["new", "New"], ["won", "Won"]] });
    _records = [
        { id: 1, name: "A", state: "new" },
        { id: 2, name: "B", state: "won" },
        { id: 3, name: "C", state: "new" },
    ];
}
defineModels([Partner]);

class Screen extends Component {
    static template = xml`<div class="o_tb_screen">screen</div>`;
}
registry.category("actions").add("tb_screen", Screen);

defineActions([
    // The start page is the Apps home (run 5): the mock server gives its action and an empty home.
    { id: 9001, xml_id: "tecbase_theme.action_apps_home", type: "ir.actions.client", tag: "tecbase.apps_home" },
    { id: 11, xml_id: "tb.pipeline", type: "ir.actions.client", tag: "tb_screen" },
    { id: 12, xml_id: "tb.leads", type: "ir.actions.client", tag: "tb_screen" },
    { id: 13, xml_id: "tb.contacts", type: "ir.actions.client", tag: "tb_screen" },
]);
beforeEach(() => {
    onRpc("ir.ui.menu", "get_tecbase_home", () => []);
    defineMenus([
        {
            id: 1, name: "CRM", actionID: 11, webIconData: "iVBORw0KGgo=",
            children: [
                { id: 2, appID: 1, name: "Sales", xmlid: "tb.sales", children: [{ id: 3, appID: 1, name: "My Pipeline", actionID: 11 }] },
                { id: 4, appID: 1, name: "Leads", actionID: 12 },
                { id: 8, appID: 1, name: "Lead Pool", actionID: 12 }, // the same action as Leads
                // Odoo's CRM > Configuration has the pipeline as its own action: a menu with sub-menus counts only its sub-menus.
                { id: 6, appID: 1, name: "Configuration", xmlid: "tb.config", actionID: 11, children: [{ id: 7, appID: 1, name: "Tags", actionID: 13 }] },
            ],
        },
        { id: 5, name: "Contacts", actionID: 13 },
    ]);
});

const after = (selector, pseudo) => getComputedStyle(queryOne(selector), pseudo);
async function open(menuId) {
    await getService("menu").selectMenu(menuId);
    await animationFrame();
}

test("the top bar is 52 px high", async () => {
    await mountWithCleanup(WebClient);
    expect(getComputedStyle(queryOne(".o_main_navbar")).height).toBe("52px");
});

test("the current app's icon sits before its name; an app with no icon shows only its name", async () => {
    await mountWithCleanup(WebClient);
    await open(1);
    expect(".o_menu_brand img.o_tecbase_app_icon").toHaveCount(1); // hoot puts its own picture in every img src
    expect(queryAllTexts(".o_menu_brand > *")).toEqual(["", "CRM"]);
    await open(5);
    expect(".o_menu_brand").toHaveText("Contacts");
    expect(".o_menu_brand img").toHaveCount(0);
});

test("a menu with sub-menus has a down arrow, a menu without has none", async () => {
    await mountWithCleanup(WebClient);
    await open(1);
    expect(after(".o_menu_sections button[data-menu-xmlid='tb.sales']", "::after").content).toBe('"arrow_drop_down"');
    expect(after(".o_menu_sections .o_nav_entry[data-section='4']", "::after").content).toBe("none");
});

test("the current menu has the 3 px blue line, the others none", async () => {
    await mountWithCleanup(WebClient);
    await open(3); // My Pipeline, under Sales
    expect(".o_tb_screen").toHaveCount(1);
    const line = after(".o_menu_sections button[data-menu-xmlid='tb.sales']", "::before");
    expect([line.height, line.backgroundColor]).toEqual(["3px", "rgb(56, 120, 253)"]);
    expect(after(".o_menu_sections button[data-menu-xmlid='tb.config']", "::before").content).toBe("none");
    expect(after(".o_menu_sections .o_nav_entry[data-section='4']", "::before").content).toBe("none");
    await open(4); // Leads
    expect(after(".o_menu_sections .o_nav_entry[data-section='4']", "::before").height).toBe("3px");
    expect(after(".o_menu_sections button[data-menu-xmlid='tb.sales']", "::before").content).toBe("none");
});

test("two menus with one action: only the menu the user clicked has the line; opened by address, both have it", async () => {
    await mountWithCleanup(WebClient);
    await open(1);
    const lines = () => [4, 8].map((id) => after(`.o_menu_sections .o_nav_entry[data-section='${id}']`, "::before").height);
    await open(4); // opened by its address: today's rule marks both
    expect(lines()).toEqual(["3px", "3px"]);
    await contains(".o_menu_sections .o_nav_entry[data-section='8']").click();
    expect(after(".o_menu_sections .o_nav_entry[data-section='8']", "::before").height).toBe("3px");
    await contains(".o_menu_sections .o_nav_entry[data-section='4']").click();
    expect(after(".o_menu_sections .o_nav_entry[data-section='4']", "::before").height).toBe("3px");
    expect(after(".o_menu_sections .o_nav_entry[data-section='8']", "::before").content).toBe("none");
});

test("the mark of the offline mode has its whole text, and its neighbours stay beside it", async () => {
    await mountWithCleanup(WebClient);
    await open(1);
    const { isOffline, syncingORM, _ormToSync } = getService(OfflinePlugin);
    const failed = { failed: { key: "failed", value: { method: "unlink", args: [[1]], extras: { error: "no", timeStamp: 1 } } } };
    for (const [text, offline, syncing, issues] of [["Working offline", true, false, {}], ["Syncing", true, true, {}], ["Sync issues", false, false, failed]]) {
        isOffline.set(offline);
        syncingORM.set(syncing);
        _ormToSync.set(issues);
        await animationFrame();
        const mark = queryOne("button.o_offline_systray");
        expect(mark).toHaveText(text);
        const words = document.createRange();
        words.selectNodeContents(mark);
        const [box, inside] = [mark.getBoundingClientRect(), words.getBoundingClientRect()];
        expect(inside.left).toBeGreaterThan(box.left);
        expect(inside.right).toBeLessThan(box.right);
        expect(inside.height).toBeLessThan(box.height);
        const others = queryAll(".o_menu_systray button").filter((el) => el !== mark).map((el) => el.getBoundingClientRect());
        expect(others.filter(({ left, right }) => left < box.right && right > box.left)).toHaveLength(0);
        expect(others.length).toBeGreaterThan(0);
    }
});

// CRM's pipeline uses mail's rotting kanban header, a copy of Odoo's header template.
for (const jsClass of ["kanban", "rotting_kanban"]) {
test(`a ${jsClass} column header shows its record count beside the + and a thin progress bar`, async () => {
    await mountView({
        type: "kanban",
        resModel: "partner",
        arch: `
            <kanban js_class="${jsClass}" on_create="quick_create">
                <progressbar field="state" colors='{"new": "success", "won": "warning"}'/>
                <templates><t t-name="card"><field name="name"/></t></templates>
            </kanban>`,
        groupBy: ["state"],
    });
    expect(queryAllTexts(".o_kanban_header_title .o_tecbase_column_count")).toEqual(["2", "1"]);
    for (const count of queryAll(".o_tecbase_column_count")) {
        expect(count.nextElementSibling).toHaveClass("o_kanban_quick_add");
    }
    expect(queryAllTexts(".o_column_title")).toEqual(["New", "Won"]);
    expect(getComputedStyle(queryFirst(".o_column_progress")).height).toBe("5px");
});
}
