import { describe, expect, test } from "@odoo/hoot";
import { click, queryAll, queryOne } from "@odoo/hoot-dom";
import { animationFrame } from "@odoo/hoot-mock";
import { Component, xml } from "@odoo/owl";
import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import { assignDialogTestEnv, getService, mountWithCleanup } from "@web/../tests/web_test_helpers";
import { TitlePlugin } from "@web/core/browser/title_plugin";
import { getColor } from "@web/core/colors/colors";
import { Dialog } from "@web/core/dialog/dialog";
import { ClientErrorDialog, RPCErrorDialog, WarningDialog } from "@web/core/errors/error_dialogs";
import { ActionDialog } from "@web/webclient/actions/action_dialog";

describe.current.tags("desktop");
defineMailModels();

/** The whole text of an error dialog, its technical details open. */
async function dialogText(Dialog, props) {
    assignDialogTestEnv();
    await mountWithCleanup(Dialog, {
        props: { message: "Boom", name: "ERROR_NAME", traceback: "a traceback", close() {}, ...props },
    });
    if (queryAll("main summary").length) {
        await click("main summary");
        await animationFrame();
    }
    return queryOne(".o_dialog").textContent;
}

test("the default tab title is TecBase", async () => {
    class Empty extends Component {
        static template = xml`<div/>`;
    }
    await mountWithCleanup(Empty);
    expect(getService(TitlePlugin).title()).toBe("TecBase");
});

test("a dialog without a title of its own has the name TecBase", async () => {
    assignDialogTestEnv();
    for (const DialogClass of [Dialog, ActionDialog]) {
        await mountWithCleanup(DialogClass, { props: { slots: { default: {} } } });
        expect(".modal-title:last").toHaveText("TecBase");
    }
});

test("the server error dialog has no Odoo in its title", async () => {
    const text = await dialogText(RPCErrorDialog, { type: "server" });
    expect(text).toMatch(/Server Error/);
    expect(text).not.toMatch(/Odoo/);
});

test("a server error with a known exception keeps Odoo's title for it", async () => {
    const text = await dialogText(RPCErrorDialog, { type: "server", exceptionName: "odoo.exceptions.UserError" });
    expect(text).toMatch(/Invalid Operation/);
    expect(text).not.toMatch(/Server Error/);
});

test("the client error dialog has no Odoo in its title", async () => {
    const text = await dialogText(ClientErrorDialog, {});
    expect(text).toMatch(/Client Error/);
    expect(text).not.toMatch(/Odoo/);
});

test("the warning dialog has no Odoo in its title", async () => {
    await dialogText(WarningDialog, {});
    expect(".modal-title").toHaveText("Warning");
});

test("the dashboard cards' graphs are TecBase blue, not Odoo's purple", () => {
    expect(getColor(3, "light", "odoo")).toBe("#205ad2"); // the line of a till card
    expect(getColor(3, "dark", "odoo")).toBe("#91b6ff");
});
