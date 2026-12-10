import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { queryAll } from "@odoo/hoot-dom";
import { defineMailModels, start } from "@mail/../tests/mail_test_helpers";
import { contains, defineActions, onRpc } from "@web/../tests/web_test_helpers";

describe.current.tags("mobile");
defineMailModels();
// The start page is the Apps home (run 5): the mock server gives its action and an empty home.
defineActions([{ id: 9001, xml_id: "tecbase_theme.action_apps_home", type: "ir.actions.client", tag: "tecbase.apps_home" }]);
beforeEach(() => onRpc("ir.ui.menu", "get_tecbase_home", () => []));

test("at phone size, the burger menu shows exactly Profile, Notification settings, availability, Appearance and Log out", async () => {
    await start();
    await contains(".o_mobile_menu_toggle", { root: document.body }).click();
    const entries = queryAll(".o_user_menu_mobile > *", { root: document.body }).map((el) => {
        if (el.matches(".o_tecbase_appearance")) {
            return "Appearance";
        }
        if (/^(Online|Away|Do Not Disturb|Offline)$/.test(el.textContent.trim())) {
            return "availability";
        }
        return el.textContent.trim();
    });
    expect(entries).toEqual(["Profile", "Notification settings", "availability", "Appearance", "Log out"]);
});
