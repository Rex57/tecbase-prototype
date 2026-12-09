import { describe, expect, test } from "@odoo/hoot";
import { queryAll } from "@odoo/hoot-dom";
import { defineMailModels, start } from "@mail/../tests/mail_test_helpers";
import { contains } from "@web/../tests/web_test_helpers";

describe.current.tags("mobile");
defineMailModels();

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
