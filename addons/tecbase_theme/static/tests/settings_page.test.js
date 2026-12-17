import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { animationFrame, queryAllTexts, queryOne } from "@odoo/hoot-dom";
import { runAllTimers } from "@odoo/hoot-mock";
import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import { contains, defineActions, defineModels, fields, getService, models, mountWithCleanup, onRpc } from "@web/../tests/web_test_helpers";
import { location } from "@web/core/browser/browser";
import { WebClient } from "@web/webclient/webclient";

// The Settings page (run 8 T-7): the side with the search, the apps and the sections, and the bar with Save after a change.
describe.current.tags("desktop");
defineMailModels();

const ICON = "data:image/gif;base64,R0lGODlhAQABAAAAACwAAAAAAQABAAA=";

class ResConfigSettings extends models.Model {
    _name = "res.config.settings";
    tax = fields.Boolean({ string: "Verify tax numbers" });
    cash = fields.Boolean({ string: "Cash basis", default: true });
    terms = fields.Char({ string: "Terms", default: "30 days" });
    leads = fields.Boolean({ string: "Leads" });
    execute() {
        return false;
    }
    // Another module's block (an inherited view) is in the form that the server sends; one without the right is not.
    _views = {
        form: `
            <form js_class="base_settings">
                <app string="Invoicing" name="account" logo="${ICON}">
                    <block title="Taxes">
                        <setting help="Uses a service"><field name="tax"/></setting>
                        <setting><field name="cash"/></setting>
                    </block>
                    <block title="Documents">
                        <setting string="Payment terms" help="On each invoice"><field name="terms" required="1"/></setting>
                        <setting string="Layout"><button name="layout" type="object" string="Configure" class="btn-link"/></setting>
                    </block>
                    <block title="Cash accounts" invisible="not tax">
                        <setting string="Journal"><div>Cash</div></setting>
                    </block>
                </app>
                <app string="CRM" name="crm" logo="${ICON}">
                    <block title="Pipeline">
                        <setting help="Qualify first"><field name="leads"/></setting>
                    </block>
                </app>
            </form>`,
    };
}
class Other extends models.Model {
    _name = "other";
    name = fields.Char();
    _views = { form: `<form><field name="name"/></form>` };
}
defineModels([ResConfigSettings, Other]);
defineActions([
    { id: 9001, xml_id: "tecbase_theme.action_apps_home", type: "ir.actions.client", tag: "tecbase.apps_home" },
    { id: 31, name: "Settings", res_model: "res.config.settings", type: "ir.actions.act_window", views: [[false, "form"]] },
    { id: 32, name: "Other", res_model: "other", type: "ir.actions.act_window", views: [[false, "form"]] },
]);

const BAR = ".o_tecbase_save_bar";
const TAX = ".o_field_widget[name=tax] input";
const sections = () => queryAllTexts(".o_tecbase_settings_side nav button");
const settings = () => queryAllTexts(".settings .o_setting_box .o_form_label");

beforeEach(async () => {
    onRpc("ir.ui.menu", "get_tecbase_home", () => []);
    await mountWithCleanup(WebClient);
    await getService("action").doAction(31);
    await animationFrame();
});

async function search(text) {
    await contains(".o_tecbase_settings_search input").edit(text, { confirm: false });
    await runAllTimers();
    await animationFrame();
}

test("the sections of the open app, with the switches that are on", async () => {
    expect(".o_control_panel").toHaveCount(0);
    expect(".o_tecbase_settings_app").toHaveText("Invoicing");
    expect(sections()).toEqual(["Taxes\n1/2", "Documents\n2"]);
    expect("nav button[aria-current]").toHaveText("Taxes\n1/2");
    await contains(TAX).click();
    await animationFrame(); // the new block is in the list when it shows
    // The switch counts, and the block that it brings is a section too.
    expect(sections()).toEqual(["Taxes\n2/2", "Documents\n2", "Cash accounts\n1"]);
    await contains(TAX).click();
    await animationFrame();
    expect(sections()).toEqual(["Taxes\n1/2", "Documents\n2"]);
});

test("a click on a section marks it", async () => {
    await contains("nav button:contains(Documents)").click();
    await animationFrame();
    expect("nav button[aria-current]").toHaveText("Documents\n2");
});

test("the value and the button of a setting are at its right, the switch too", async () => {
    expect(".o_setting_box:has([name=terms]) > .o_tecbase_setting_value [name=terms]").toHaveCount(1);
    expect(".o_setting_box > .o_tecbase_setting_value button[name=layout]").toHaveCount(1);
    expect(".o_field_widget[name=terms]").toHaveCount(1);
    const name = queryOne(".o_setting_box:has([name=tax]) .o_form_label").getBoundingClientRect();
    expect(queryOne(TAX).getBoundingClientRect().left).toBeGreaterThan(name.right);
});

test("the bar with Save shows only while there is a change", async () => {
    expect(BAR).toHaveCount(0);
    await contains(TAX).click();
    expect(BAR).toHaveCount(1);
    await contains(`${BAR} .o_form_button_cancel`).click();
    expect(BAR).toHaveCount(0);
    expect(TAX).not.toBeChecked();
});

test("a text that is typed and not left yet is a change", async () => {
    await contains("[name=terms] input").edit("60 days", { confirm: false });
    expect(BAR).toHaveCount(1);
});

test("Save stores the value, and the bar goes", async () => {
    onRpc("res.config.settings", "web_save", ({ args }) => {
        expect.step(args[1]);
    });
    onRpc("res.config.settings", "execute", () => {
        expect.step("execute");
    });
    await contains(TAX).click();
    await contains(`${BAR} .o_form_button_save`).click();
    await animationFrame();
    expect.verifySteps([{ tax: true, cash: true, terms: "30 days", leads: false }, "execute"]);
    expect(BAR).toHaveCount(0);
});

test("leaving with a change asks first", async () => {
    await contains(TAX).click();
    getService("action").doAction(32);
    await animationFrame();
    expect(".modal-title").toHaveText("Unsaved changes");
    await contains(".modal .btn:contains(Stay Here)").click();
    expect(".o_tecbase_settings_side").toHaveCount(1);
    expect(TAX).toBeChecked();
});

test("a required field that is empty marks its section and is not saved", async () => {
    onRpc("res.config.settings", "web_save", () => expect.step("web_save"));
    onRpc("res.config.settings", "execute", () => expect.step("execute"));
    await contains("[name=terms] input").edit("");
    await contains(`${BAR} .o_form_button_save`).click();
    await animationFrame();
    expect("nav button.o_page_invalid").toHaveText("Documents\n2");
    expect(BAR).toHaveCount(1);
    expect.verifySteps([]);
});

test("the list of the apps changes the app", async () => {
    await contains(".o_tecbase_settings_app").click();
    expect(queryAllTexts(".o_tecbase_settings_apps .dropdown-item")).toEqual(["Invoicing", "CRM"]);
    await contains(".o_tecbase_settings_apps .dropdown-item:contains(CRM)").click();
    await animationFrame();
    expect(".o_tecbase_settings_app").toHaveText("CRM");
    expect(sections()).toEqual(["Pipeline\n0/1"]);
    expect(settings()).toEqual(["Leads"]);
    expect(location.hash).toBe("#crm");
});

test("the search finds the settings of every app, or says that there is none", async () => {
    await search("qualify");
    expect(".settingSearchHeader:visible").toHaveText("CRM");
    expect(".settingSearchHeader:visible img").toHaveCount(1);
    expect(settings()).toEqual(["Leads"]);
    expect(sections()).toEqual(["Pipeline\n0/1"]);
    await search("zzz");
    expect(".o_view_nocontent").toHaveText(/No settings found/);
    expect(sections()).toEqual([]);
    await search("");
    expect(sections()).toEqual(["Taxes\n1/2", "Documents\n2"]);
});
