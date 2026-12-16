import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { queryAll, queryAllTexts } from "@odoo/hoot-dom";
import { defineMailModels, start } from "@mail/../tests/mail_test_helpers";
import { contains, defineActions, onRpc, patchWithCleanup } from "@web/../tests/web_test_helpers";
import { user } from "@web/core/user";
import { session } from "@web/session";

describe.current.tags("mobile");
defineMailModels();
// The start page is the Apps home (run 5): the mock server gives its action and an empty home.
defineActions([{ id: 9001, xml_id: "tecbase_theme.action_apps_home", type: "ir.actions.client", tag: "tecbase.apps_home" }]);
beforeEach(() => onRpc("ir.ui.menu", "get_tecbase_home", () => []));

async function burgerEntries(isSystem = true) {
    await start();
    patchWithCleanup(user, { isSystem }); // after start(): the mock server's state rebuilds user
    await contains(".o_mobile_menu_toggle", { root: document.body }).click();
    return queryAll(".o_user_menu_mobile > *", { root: document.body }).map((el) => {
        if (el.matches(".o_tecbase_appearance")) {
            return "Appearance";
        }
        if (/^(Online|Away|Do Not Disturb|Offline)$/.test(el.textContent.trim())) {
            return "availability";
        }
        return el.textContent.trim();
    });
}

test("at phone size, an admin's burger menu shows exactly Profile, Notification settings, availability, Appearance, Settings and Log out", async () => {
    expect(await burgerEntries()).toEqual(["Profile", "Notification settings", "availability", "Appearance", "Settings", "Log out"]);
});

test("at phone size, a user without Settings rights has no Settings entry", async () => {
    expect(await burgerEntries(false)).toEqual(["Profile", "Notification settings", "availability", "Appearance", "Log out"]);
});

test("at phone size, the head of the burger menu has the user's name and role (run 8a D14)", async () => {
    patchWithCleanup(session, { tecbase_role: "Owner" });
    await burgerEntries();
    expect(queryAllTexts(".o_burger_menu .o_burger_menu_username > *", { root: document.body })).toEqual([user.name, "Owner"]);
});
