import { after, beforeEach, describe, expect, test } from "@odoo/hoot";
import { animationFrame, click, press, queryAllTexts, queryOne, setInputFiles, waitFor } from "@odoo/hoot-dom";
import { defineMailModels, mailModels, start, startServer } from "@mail/../tests/mail_test_helpers";
import { contains, defineActions, fields, getService, onRpc, patchWithCleanup, serverState } from "@web/../tests/web_test_helpers";
import { browser, location } from "@web/core/browser/browser";
import { user } from "@web/core/user";
import { accountArch, businessLinks } from "@tecbase_theme/account_page/account_page";

// The account pages (run 8 D11): Odoo's preferences form in the prototype's order, with what other modules add to it.
describe.current.tags("desktop");
defineMailModels();

// The parts of base.view_users_form_simple_modif, with a field and a tab of another module.
const FORM = `
    <form>
        <sheet>
            <field name="active" invisible="1"/>
            <widget name="notification_alert"/>
            <div class="d-flex">
                <field name="image_1920" widget="contact_image" options="{'preview_image': 'avatar_128'}"/>
                <field name="avatar_128" invisible="1"/>
                <group class="o_form_header_details">
                    <label for="name" class="d-md-none"/>
                    <h1><field name="name"/></h1>
                    <label for="email" class="d-md-none"/>
                    <div name="email" class="d-flex w-md-50"><i class="oi d-none d-md-inline-flex" title="Email"/><field name="email"/></div>
                    <label for="phone" class="d-md-none"/>
                    <div name="phone" invisible="1"><field name="phone"/></div>
                </group>
            </div>
            <notebook>
                <page string="Preferences" name="preferences_page">
                    <group>
                        <group><label for="lang"/><div class="o_row"><field name="lang"/></div></group>
                        <group name="other_preferences"><field name="notification_type" widget="radio"/><field name="nickname"/></group>
                    </group>
                </page>
                <page string="Hidden" name="hidden" invisible="active"><field name="login"/></page>
                <page string="Security" name="page_security"><div name="auth"><button name="preference_change_password" type="object" string="Change password"/></div></page>
                <page string="Loyalty" name="loyalty"><group><field name="points"/></group></page>
            </notebook>
            <footer><button name="preference_save" type="object" string="Update Preferences"/></footer>
        </sheet>
    </form>`;

defineActions([
    { id: 9001, xml_id: "tecbase_theme.action_apps_home", type: "ir.actions.client", tag: "tecbase.apps_home", name: "Apps", path: "apps-home" },
    { id: 41, xml_id: "tecbase_theme.action_profile", type: "ir.actions.client", tag: "tecbase.account", name: "Profile", params: { page: "profile" }, path: "profile" },
    { id: 42, xml_id: "tecbase_theme.action_notifications", type: "ir.actions.client", tag: "tecbase.account", name: "Notification settings", params: { page: "notifications" }, path: "notification-settings" },
    { id: 43, xml_id: "tecbase_theme.action_overview", type: "ir.actions.client", tag: "tecbase.account", name: "Overview", params: { page: "overview" }, path: "account-settings" },
]);

const SIDE = ".o_tecbase_account_side";
const NAME = ".o_tecbase_field [name=name] input";
const BAR = ".o_tecbase_save_bar";
const SAVE = `${BAR} .o_form_button_save`;
const DISCARD = `${BAR} .o_form_button_cancel`;

beforeEach(() => {
    mailModels.ResUsers._views.form = FORM;
    mailModels.ResUsers._fields.nickname = fields.Char({ string: "Nickname" });
    mailModels.ResUsers._fields.points = fields.Integer({ string: "Points" });
    mailModels.ResCompany._fields.city = fields.Char({ string: "City" });
    onRpc("ir.ui.menu", "get_tecbase_home", () => []);
    onRpc("res.users", "action_get", () => ({ type: "ir.actions.act_window", res_model: "res.users", target: "new", views: [[false, "form"]], context: "{}" }));
    onRpc("res.users", "web_read", ({ args }) => {
        expect.step(`read ${args[0]}`);
    });
    onRpc("res.users", "web_save", ({ args }) => {
        expect.step(["save", args[0], args[1]]);
    });
    patchWithCleanup(location, { reload: () => expect.step("reload") });
    browser.localStorage.removeItem("tecbase.appearance");
});

async function open(page = "profile") {
    await start();
    await getService("action").doAction(`tecbase_theme.action_${page}`);
    await waitFor(".o_tecbase_account_main .o_form_renderer");
    await waitFor(".o_tecbase_title_page");
    expect.verifySteps([`read ${serverState.userId}`]); // the user's own record
}

test("the sections: the picture, the look, the details, the security, then every other tab", async () => {
    await open();
    expect(queryAllTexts(".o_tecbase_title_bar li")).toEqual(["Account settings", "Profile"]);
    expect(".o_tecbase_identity").toHaveCount(1);
    expect(queryAllTexts(".o_tecbase_section h2")).toEqual(["Appearance", "Personal details", "Security", "Preferences", "Loyalty"]); // not the hidden one
    expect(queryAllTexts(".o_tecbase_field label").map((text) => text.split("\n")[0].replace("?", ""))).toEqual(["Name", "Email", "Language"]); // the phone does not show
    expect(".o_notebook, .modal, footer").toHaveCount(0);
});

test("a field and a tab of another module are on the page", async () => {
    await open();
    expect(".o_tecbase_section[name=preferences_page] [name=nickname] input").toHaveCount(1);
    expect(".o_tecbase_section[name=loyalty] [name=points] input").toHaveCount(1);
    expect("[name=notification_type]").toHaveCount(0); // on the Notifications page
});

test("a field that another module puts beside the name is not lost", async () => {
    await start(); // the texts of the page need the translations
    const arch = accountArch(FORM.replace("</h1>", '</h1><field name="nickname"/>').replace('<field name="nickname"/></group>', "</group>"), "profile");
    expect(arch).toInclude('<group><field name="nickname"/></group>');
});

test("the bar shows only after a change: Save stores the record and reloads; Discard brings the stored values back", async () => {
    await open();
    expect(BAR).toHaveCount(0);
    const stored = queryOne(NAME).value;
    await contains(NAME).edit("Another name", { confirm: false });
    expect(BAR).toHaveText("Unsaved changes\nDiscard\nSave"); // typed, and the field not left yet
    await contains(DISCARD).click();
    await animationFrame();
    expect(NAME).toHaveValue(stored);
    expect(BAR).toHaveCount(0);
    await contains(NAME).edit("Another name");
    expect(".o_tecbase_identity h2").toHaveText("Another name");
    await press("alt+j");
    await animationFrame();
    expect(NAME).toHaveValue(stored);
    expect(BAR).toHaveCount(0);
    expect.verifySteps([]);
    await contains(NAME).edit("New name", { confirm: false });
    await press("alt+s");
    await animationFrame();
    expect.verifySteps([["save", [serverState.userId], { name: "New name" }], "reload"]);
    expect(BAR).toHaveCount(0);
});

test("a page that cannot be saved does not reload", async () => {
    mailModels.ResUsers._views.form = FORM.replace('<field name="name"/>', '<field name="name" required="1"/>');
    await open();
    await contains(NAME).clear();
    await contains(SAVE).click();
    await animationFrame();
    expect(BAR).toHaveCount(1);
    expect(".o_tecbase_field .o_field_invalid[name=name]").toHaveCount(1);
    expect(NAME).toBeFocused(); // so it is in view (run 8 F33)
    expect.verifySteps([]);
});

test("leaving with a change keeps it, and the side goes from one page to the other", async () => {
    await open();
    await contains(NAME).edit("Kept name");
    await contains(`${SIDE} button:contains(Notifications)`).click();
    await waitFor(".o_tecbase_title_page:contains(Notification settings)");
    expect.verifySteps([["save", [serverState.userId], { name: "Kept name" }], `read ${serverState.userId}`]);
    expect(`${SIDE} button[aria-current]`).toHaveText("Notifications");
    expect(`${SIDE} .o_back_button`).toHaveText("Back to apps"); // the Profile page is no step before
});

test("the way back says Back to apps, with the Apps home as the step before and with no step", async () => {
    await start();
    await getService("action").doAction("tecbase_theme.action_apps_home", { clearBreadcrumbs: true });
    await getService("action").doAction("tecbase_theme.action_profile");
    await waitFor(".o_tecbase_title_page:contains(Profile)");
    expect(`${SIDE} .o_back_button`).toHaveText("Back to apps");
    await getService("action").doAction("tecbase_theme.action_notifications", { clearBreadcrumbs: true });
    await waitFor(".o_tecbase_title_page:contains(Notification settings)");
    expect(`${SIDE} .o_back_button`).toHaveText("Back to apps");
    expect.verifySteps([`read ${serverState.userId}`, `read ${serverState.userId}`]);
});

test("the picture stays on the page while the browser reads a new one", async () => {
    const reading = Promise.withResolvers();
    patchWithCleanup(FileReader.prototype, {
        async readAsDataURL() {
            await reading.promise;
            super.readAsDataURL(...arguments);
        },
    });
    await open();
    await click(".o_tecbase_identity input[type=file]:first", { visible: false });
    await setInputFiles([new File(["a picture"], "pat.png", { type: "image/png" })]);
    await animationFrame();
    expect(".o_tecbase_picture img").toHaveCount(1);
    reading.resolve();
    await waitFor(".o_tecbase_picture img[data-src^='data:image/']");
});

test("the Notifications page: where messages go, the sounds and the channels", async () => {
    onRpc("/discuss/settings/custom_notifications", async (request) => {
        const { params } = await request.json();
        expect.step(params.custom_notifications);
    });
    await open("notifications");
    expect(".o_tecbase_row").toHaveCount(3);
    expect("[name=image_1920], [name=name]").toHaveCount(0);
    const closeTab = () => !window.dispatchEvent(new Event("beforeunload", { cancelable: true })); // true: the browser asks first
    expect(closeTab()).toBe(false);
    expect(BAR).toHaveCount(0);
    await contains("select[name=sound]").select("off");
    expect(BAR).toHaveCount(1);
    await contains("select[name=sound]").select("on"); // the stored value again
    expect(BAR).toHaveCount(0);
    await contains("select[name=channels]").select("all");
    expect(closeTab()).toBe(true);
    expect(BAR).toHaveCount(1);
    await contains(DISCARD).click();
    expect("select[name=channels]").toHaveValue("mentions");
    expect(BAR).toHaveCount(0);
    expect(closeTab()).toBe(false);
    expect.verifySteps([]);
    await contains("select[name=channels]").select("no_notif");
    await contains("select[name=sound]").select("off");
    await contains(SAVE).click();
    await animationFrame();
    expect.verifySteps(["no_notif", "reload"]);
    expect(BAR).toHaveCount(0);
    expect(getService("mail.store").settings.messageSound).toBe(false);
});

test("leaving the Notifications page with a choice keeps it", async () => {
    onRpc("/discuss/settings/custom_notifications", async (request) => {
        const { params } = await request.json();
        expect.step(params.custom_notifications);
    });
    await open("notifications");
    await contains("select[name=channels]").select("all");
    await contains(`${SIDE} button:contains(Profile & appearance)`).click();
    await waitFor(".o_tecbase_identity");
    expect.verifySteps(["all", `read ${serverState.userId}`]);
});

test("the Business links are for users with Settings rights alone", async () => {
    await start();
    patchWithCleanup(user, { isSystem: false }); // after the mount: the mock server's state rebuilds user
    await getService("action").doAction("tecbase_theme.action_profile");
    await waitFor(".o_tecbase_account_main .o_form_renderer");
    expect(`${SIDE} nav`).toHaveCount(1);
    expect(`${SIDE} .o_tecbase_business`).toHaveCount(0);
    patchWithCleanup(user, { isSystem: true });
    await getService("action").doAction("tecbase_theme.action_notifications");
    await waitFor(`${SIDE} .o_tecbase_business`);
    expect(queryAllTexts(`${SIDE} .o_tecbase_business button`)).toEqual(["Business details", "Members & permissions", "Apps"]);
    expect.verifySteps([`read ${serverState.userId}`, `read ${serverState.userId}`]);
});

test("the Business card's links open their pages by their action, with tecbase's Teams link in the side's links (fix round 4, F27)", async () => {
    businessLinks.splice(-1, 0, { icon: "group", name: "Teams", action: "sales_team.crm_team_action_config" }); // as tecbase's account_links.js
    after(() => businessLinks.splice(businessLinks.findIndex((link) => link.icon === "group"), 1));
    onRpc("ir.ui.menu", "get_tecbase_home", () => []);
    await start();
    patchWithCleanup(getService("action"), {
        doAction(action, options) {
            if (action === "tecbase_theme.action_overview") {
                return super.doAction(action, options);
            }
            expect.step(typeof action === "string" ? action : [action.res_model, action.res_id]);
            return true;
        },
    });
    await getService("action").doAction("tecbase_theme.action_overview");
    await waitFor(".o_tecbase_account_card footer");
    expect(queryAllTexts(`${SIDE} .o_tecbase_business button`)).toEqual(["Business details", "Members & permissions", "Teams", "Apps"]);
    for (const name of ["Business details", "Members", "Apps"]) {
        await contains(`.o_tecbase_account_card footer button:contains(${name})`).click();
    }
    expect.verifySteps([["res.company", 1], "base.action_res_users", "base_setup.action_general_configuration"]);
});

test("a picture under Appearance changes the mode", async () => {
    await open();
    expect("[data-look=system] input").toBeChecked();
    await contains(".o_tecbase_looks [data-look=dark]").click();
    expect(browser.localStorage.getItem("tecbase.appearance")).toBe("dark");
    expect.verifySteps(["reload"]);
});

test("the Overview (run 8b T-14): the user's own values and the business's, from the head of the side; its links open the pages", async () => {
    serverState.timezone = "Asia/Kuala_Lumpur";
    serverState.companies = [{ id: 1, name: "Kedai Maju Jaya", currency_id: 1 }];
    browser.localStorage.setItem("tecbase.appearance", "dark");
    const pyEnv = await startServer();
    pyEnv["res.users"].write([serverState.userId], { notification_type: "inbox" });
    pyEnv["res.company"].write([1], { city: "Kuala Lumpur" });
    onRpc("ir.ui.menu", "get_tecbase_home", () => [
        { id: "sell", name: "Sell", apps: [{ id: 5, name: "Sales", icon: "/web/image/ir.ui.menu/5/web_icon_data", lines: [] }, { id: 6, name: "CRM", icon: "/web/image/ir.ui.menu/6/web_icon_data", lines: [] }] },
        { id: "other", name: "Other", apps: [{ id: 7, name: "Inventory", icon: "/web/image/ir.ui.menu/7/web_icon_data", lines: [] }] },
    ]);
    onRpc("res.users", "search_count", ({ args }) => {
        expect.step(["members", args[0]]);
    });
    await start();
    await getService("action").doAction("tecbase_theme.action_profile");
    await waitFor(".o_tecbase_account_main .o_form_renderer");
    await contains(`${SIDE} .o_tecbase_account_head`).click(); // Account settings, Overview
    await waitFor(".o_tecbase_title_page:contains(Overview)");
    expect(queryAllTexts(".o_tecbase_title_bar li")).toEqual(["Account settings", "Overview"]);
    expect(`${SIDE} .o_tecbase_account_head`).toHaveAttribute("aria-current", "page");
    expect(queryAllTexts(".o_tecbase_account_card h2")).toEqual(["Your account", "Kedai Maju Jaya"]);
    const rows = (card) => queryAllTexts(`.o_tecbase_account_card:nth-child(${card}) dl > div`).map((row) => row.replace("\n", ": "));
    expect(rows(1)).toEqual(["Sign-in email: admin", "Appearance: Dark", "Notifications: In TecBase"]); // the mock session's login
    expect(".o_tecbase_account_card:nth-child(2) header p").toHaveText("Kuala Lumpur");
    expect(".o_tecbase_account_apps > span").toHaveText("3 apps installed");
    expect(".o_tecbase_account_apps img").toHaveCount(3);
    expect(".o_tecbase_account_apps img[alt=CRM][data-src='/web/image/ir.ui.menu/6/web_icon_data']").toHaveCount(1);
    expect(rows(2).at(-1)).toBe("Time zone: Asia/Kuala Lumpur (GMT+8)");
    expect(rows(2)[0]).toMatch(/^Members: \d+$/);
    expect(".o_tecbase_account_card").toHaveCount(2); // no Billing
    // the hero (fix round 3, F25): the name, the sign-in and the business, and Edit profile; the Business card's links for a Settings user
    expect(".o_tecbase_account_hero h2").toHaveText(serverState.partnerName);
    expect(".o_tecbase_account_hero p").toHaveText("admin · Owner of Kedai Maju Jaya");
    expect(queryAllTexts(".o_tecbase_account_card:nth-child(2) footer button")).toEqual(["Business details", "Members", "Apps"]);
    expect.verifySteps(["reload", `read ${serverState.userId}`, ["members", [["share", "=", false]]]]); // Dark's cookie at the start, the Profile's form, then the members
    await contains(".o_tecbase_account_card footer button:contains(Profile & appearance)").click();
    await waitFor(".o_tecbase_title_page:contains(Profile)");
    expect(`${SIDE} .o_back_button`).toHaveText("Back to apps"); // the account pages replace each other
    await contains(`${SIDE} .o_tecbase_account_head`).click();
    await contains(".o_tecbase_account_card footer button:contains(Notifications)").click();
    await waitFor(".o_tecbase_title_page:contains(Notification settings)");
    await contains(`${SIDE} .o_tecbase_account_head`).click();
    await contains(".o_tecbase_account_hero .btn:contains(Edit profile)").click();
    await waitFor(".o_tecbase_title_page:contains(Profile)");
    expect.verifySteps([`read ${serverState.userId}`, ["members", [["share", "=", false]]], `read ${serverState.userId}`, ["members", [["share", "=", false]]], `read ${serverState.userId}`]);
});
