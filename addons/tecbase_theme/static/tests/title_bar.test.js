import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { animationFrame, queryAllTexts, waitFor } from "@odoo/hoot-dom";
import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import { contains, defineActions, defineMenus, defineModels, fields, getService, models, mountWithCleanup, onRpc } from "@web/../tests/web_test_helpers";
import { WebClient } from "@web/webclient/webclient";

// The title bar (run 8a T-5): "App > Page" with the menu's name on a menu's screen and Odoo's own name on every other.
describe.current.tags("desktop");
defineMailModels();

class Partner extends models.Model {
    _name = "partner";
    name = fields.Char();
    _records = [{ id: 1, name: "A" }];
    _views = {
        list: `<list><field name="name"/></list>`,
        kanban: `<kanban><templates><t t-name="card"><field name="name"/></t></templates></kanban>`,
        form: `<form><field name="name"/></form>`,
        search: `<search/>`,
    };
}
defineModels([Partner]);

const window_ = (id, name, views, target) => ({ id, name, res_model: "partner", type: "ir.actions.act_window", target, views: views.map((view) => [false, view]) });
defineActions([
    { id: 9001, xml_id: "tecbase_theme.action_apps_home", type: "ir.actions.client", tag: "tecbase.apps_home" },
    window_(21, "Odoo's Partners", ["list", "kanban", "form"]),
    window_(22, "Odoo's Wizard", ["form"], "new"),
    window_(23, "Loose Page", ["list"]),
]);
beforeEach(() => {
    onRpc("ir.ui.menu", "get_tecbase_home", () => []);
    defineMenus([
        {
            id: 1, name: "CRM", actionID: 21,
            children: [
                { id: 2, appID: 1, name: "My Partners", actionID: 21 },
                { id: 3, appID: 1, name: "Team Partners", actionID: 21 },
                { id: 4, appID: 1, name: "Wizard", actionID: 22 },
            ],
        },
    ]);
});

const trail = () => queryAllTexts(".o_tecbase_title_bar li");
async function open(menuId) {
    await getService("menu").selectMenu(menuId);
    await animationFrame();
}

test("no title bar on the Apps home", async () => {
    await mountWithCleanup(WebClient);
    await open(2);
    await getService("action").doAction(9001, { clearBreadcrumbs: true });
    await animationFrame();
    expect(".o_tecbase_apps_home").toHaveCount(1);
    expect(".o_tecbase_title_bar").toHaveCount(0);
});

test("a menu's screen has the menu's name, in each of its views and in the list bar", async () => {
    await mountWithCleanup(WebClient);
    await open(3); // the second menu with this action
    expect(trail()).toEqual(["CRM", "Team Partners"]);
    expect(".o_control_panel .o_last_breadcrumb_item").toHaveText("Team Partners");
    await contains(".o_switch_view.o_kanban").click();
    expect(".o_kanban_view").toHaveCount(1);
    expect(trail()).toEqual(["CRM", "Team Partners"]);
});

test("an app's first screen has the name of the menu that opens it", async () => {
    await mountWithCleanup(WebClient);
    await open(1);
    expect(trail()).toEqual(["CRM", "My Partners"]);
    expect(".o_tecbase_title_app a").toHaveAttribute("href", "/app/action-21"); // the product's address, not /odoo
});

test("a menu that opens a dialog does not rename the page under it", async () => {
    await mountWithCleanup(WebClient);
    await open(2);
    await open(4);
    expect(".modal").toHaveCount(1);
    expect(trail()).toEqual(["CRM", "My Partners"]);
});

test("a page opened from a page keeps Odoo's name, and the step before it is a link back", async () => {
    await mountWithCleanup(WebClient);
    await open(2);
    await getService("action").doAction(23);
    await animationFrame();
    expect(trail()).toEqual(["CRM", "My Partners", "Loose Page"]);
    expect(".o_control_panel .breadcrumb").not.toBeVisible(); // the steps stand in the title bar alone
    await contains(".o_tecbase_title_bar .o_back_button a").click();
    await waitFor(".o_tecbase_title_page:contains(My Partners)");
    expect(trail()).toEqual(["CRM", "My Partners"]);
});

test("the action of a menu, opened from a page, has Odoo's name", async () => {
    await mountWithCleanup(WebClient);
    await open(2);
    await getService("action").doAction(23);
    await getService("action").doAction(21);
    await animationFrame();
    expect(trail()).toEqual(["CRM", "My Partners", "Loose Page", "Odoo's Partners"]);
});

test("a record without a number yet is New, not a slash", async () => {
    Partner._records = [{ id: 1, name: "/" }];
    await mountWithCleanup(WebClient);
    await open(2);
    await getService("action").doAction(21, { clearBreadcrumbs: true, viewType: "form", props: { resId: 1 } });
    await animationFrame();
    expect(trail()).toEqual(["CRM", "New"]);
    expect(".o_control_panel .o_last_breadcrumb_item").toHaveText("New");
    expect(getService("title").getParts().action).toBe("New"); // the browser tab
});

test("a record that opens at once has its own name", async () => {
    await mountWithCleanup(WebClient);
    await open(2);
    await getService("action").doAction(21, { clearBreadcrumbs: true, viewType: "form", props: { resId: 1 } });
    await animationFrame();
    expect(trail()).toEqual(["CRM", "A"]);
});
