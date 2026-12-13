import { describe, expect, test } from "@odoo/hoot";
import { queryAllTexts } from "@odoo/hoot-dom";
import { defineMailModels, start } from "@mail/../tests/mail_test_helpers";
import { contains, defineActions, onRpc } from "@web/../tests/web_test_helpers";

describe.current.tags("mobile");
defineMailModels();
// The start page is the Apps home (run 5): the mock server gives its action.
defineActions([{ id: 9001, xml_id: "tecbase_theme.action_apps_home", type: "ir.actions.client", tag: "tecbase.apps_home" }]);

test("at phone size, the menu button opens the menu sheet with a heading per Apps home group", async () => {
    const calls = [];
    onRpc("ir.ui.menu", "get_tecbase_home", ({ args }) => {
        calls.push(args);
        const app = (id, name) => ({ id, name, xmlid: "", color: false, icon: false, lines: [] });
        return [
            { id: "sales", name: "Sales", apps: [app(901, "CRM")] },
            { id: "supply_chain", name: "Supply chain", apps: [app(902, "Purchase")] },
        ];
    });
    await start();
    calls.length = 0; // the Apps home, the start page, loads it too
    await contains(".o_menu_toggle", { root: document.body }).click();
    expect(calls).toEqual([[]]);
    expect(queryAllTexts(".o_tecbase_menu_sheet .o_tecbase_menu_sheet_group", { root: document.body })).toEqual(["Sales", "Supply chain"]);
    expect(".o_app_menu_sidebar").toHaveCount(0, { root: document.body });
});
