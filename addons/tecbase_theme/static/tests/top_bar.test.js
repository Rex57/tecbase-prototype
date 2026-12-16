import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { queryAll, queryAllTexts, queryOne } from "@odoo/hoot-dom";
import { defineMailModels, start } from "@mail/../tests/mail_test_helpers";
import {
    clearRegistry,
    contains,
    defineActions,
    mockService,
    mountWithCleanup,
    onRpc,
    patchWithCleanup,
    serverState,
} from "@web/../tests/web_test_helpers";
import { registry } from "@web/core/registry";
import { session } from "@web/session";
import { user } from "@web/core/user";
import { UserMenu } from "@web/webclient/user_menu/user_menu";
import { notificationSettingsItem, profileItem, settingsItem } from "@tecbase_theme/user_menu";

describe.current.tags("desktop");
defineMailModels();
// The start page is the Apps home (run 5): the mock server gives its action and an empty home.
defineActions([{ id: 9001, xml_id: "tecbase_theme.action_apps_home", type: "ir.actions.client", tag: "tecbase.apps_home" }]);
beforeEach(() => onRpc("ir.ui.menu", "get_tecbase_home", () => []));

/** What a user sees in the open user menu, one name per entry. */
function userMenuEntries() {
    return queryAll(".dropdown-menu > *:not(.o_tecbase_account)").map((el) => {
        if (el.matches(".o_tecbase_appearance")) {
            return "Appearance";
        }
        if (/^(Online|Away|Do Not Disturb|Offline)$/.test(el.textContent.trim())) {
            return "availability";
        }
        return el.textContent.trim();
    });
}

test("an admin's user menu shows exactly Profile, Notification settings, availability, Appearance, Settings and Log out", async () => {
    await start();
    await contains(".o_user_menu").click();
    expect(userMenuEntries()).toEqual([
        "Profile",
        "Notification settings",
        "availability",
        "Appearance",
        "Settings",
        "Log out",
    ]);
});

test("a user without Settings rights has no Settings entry", async () => {
    await start();
    patchWithCleanup(user, { isSystem: false }); // after start(): the mock server's state rebuilds user
    await contains(".o_user_menu").click();
    expect(userMenuEntries()).toEqual(["Profile", "Notification settings", "availability", "Appearance", "Log out"]);
});

test("the top bar shows the TecBase logo and name", async () => {
    await start();
    expect(".o_main_navbar .o_tecbase_brand img").toHaveCount(1);
    expect(".o_main_navbar .o_tecbase_brand").toHaveText("tecbase");
    // The prototype puts the logo and name before the app switcher.
    expect(".o_main_navbar .o_tecbase_brand + .o_navbar_apps_menu").toHaveCount(1);
});

describe("menu items", () => {
    beforeEach(() => {
        clearRegistry(registry.category("user_menuitems"));
    });

    for (const [item, key, label] of [
        [profileItem, "profile", "Profile"],
        [notificationSettingsItem, "notification_settings", "Notification settings"],
    ]) {
        test(`${label} opens the current user's preferences`, async () => {
            onRpc("res.users", "action_get", ({ model, method }) => {
                expect.step(`${model}.${method}`);
                return { name: "Change My Preferences", res_id: 0 };
            });
            mockService("action", {
                async doAction(action) {
                    expect.step(`${action.name} ${action.res_id}`);
                    return true;
                },
            });
            registry.category("user_menuitems").add(key, item);
            await mountWithCleanup(UserMenu);
            await contains("button.dropdown-toggle").click();
            await contains(`.dropdown-menu .dropdown-item:contains(${label})`).click();
            expect.verifySteps(["res.users.action_get", `Change My Preferences ${serverState.userId}`]);
        });
    }

    test("Settings opens the general settings (D9)", async () => {
        mockService("action", {
            async doAction(action, options) {
                expect.step([action, options]);
                return true;
            },
        });
        registry.category("user_menuitems").add("settings", settingsItem);
        await mountWithCleanup(UserMenu);
        await contains("button.dropdown-toggle").click();
        await contains(".dropdown-menu .dropdown-item:contains(Settings)").click();
        expect.verifySteps([["base_setup.action_general_configuration", { clearBreadcrumbs: true }]]);
    });

    test("the top bar shows the picture alone; the user's name and role are the head of its menu (run 8a D14)", async () => {
        serverState.partnerName = "Darren Chan";
        patchWithCleanup(session, { tecbase_role: "Owner" });
        await mountWithCleanup(UserMenu);
        expect(queryOne(".o_user_menu img.o_user_avatar")).not.toBe(null);
        expect(".o_user_menu").toHaveText("");
        await contains("button.dropdown-toggle").click();
        expect(queryAllTexts(".dropdown-menu > .o_tecbase_account:first-child span")).toEqual(["Darren Chan", "Owner"]);
    });
});

// Run 8a D4: the title bar names the company, so the switcher shows only when there is a choice.
for (const companies of [1, 2]) {
    test(`the company switcher with ${companies} companies`, async () => {
        serverState.companies = Array.from({ length: companies }, (_, i) => ({ id: i + 1, name: `Company ${i + 1}`, sequence: i, parent_id: false, child_ids: [] }));
        await start();
        expect(".o_main_navbar .o_switch_company_menu").toHaveCount(companies - 1);
        if (companies > 1) {
            // Odoo's company icon, with the name as its title: there is no room for the name.
            expect(".o_switch_company_menu > .oi[data-icon=business]").toBeVisible();
            expect(".o_switch_company_menu").toHaveText("");
            expect(".o_switch_company_menu").toHaveAttribute("title", "Company 1");
        }
    });
}
