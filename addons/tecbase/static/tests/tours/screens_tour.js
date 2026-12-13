import { registry } from "@web/core/registry";
import { contrastFailures } from "@tecbase/../tests/contrast";
import { waitForContent } from "@tecbase/../tests/wait_content";

// The screen tour of an app (run 6, D4): the test gives the mode, the app's menus and some records (window.tecbaseScreen:
// mode, menus, records); each one opens with no error dialog, a view that is not empty, and no visible text under the contrast bar.
/** The checks on the screen shown: no error dialog, the screen asked for, not empty, no text under the contrast bar. */
async function check(where, opened) {
    // Let the view finish its first paint (charts, the sample data of an empty kanban).
    await new Promise((resolve) => requestAnimationFrame(() => setTimeout(resolve, 200)));
    const dialog = document.querySelector(".o_error_dialog")?.innerText.slice(0, 300);
    if (dialog) {
        throw new Error(`${where}: an error dialog: ${dialog}`);
    }
    const other = opened(); // the name of what shows instead, or nothing
    if (other !== undefined) {
        throw new Error(`${where}: the screen did not open (it shows "${other}")`);
    }
    // A slow view fills in late: wait up to 5 s before the screen counts as empty.
    if (!(await waitForContent(() => document.querySelector(".o_action_manager > .o_action")))) {
        throw new Error(`${where}: the screen is empty`);
    }
    const failures = contrastFailures(document.body);
    if (failures.length) {
        throw new Error(`${where}: ${failures.length} texts under the contrast bar:\n${failures.slice(0, 20).join("\n")}`);
    }
}

registry.category("web_tour.tours").add("tecbase_screens", {
    steps: () => {
        const dark = Boolean(document.querySelector("[href*='web.assets_web_dark'], [src*='web.assets_web_dark']"));
        const mode = dark ? "Dark" : "Light";
        const size = `${window.innerWidth}x${window.innerHeight}`;
        return [
            {
                content: `the page is in the mode the test asks for (${mode})`,
                trigger: ".o_main_navbar",
                run() {
                    if (dark !== (window.tecbaseScreen?.mode === "dark")) {
                        throw new Error(`the test asks for "${window.tecbaseScreen?.mode}" but the page is in ${mode}`);
                    }
                },
            },
            ...(window.tecbaseScreen?.menus || []).map(({ id, name }) => ({
                content: `${name} at ${size} in ${mode}`,
                trigger: ".o_main_navbar",
                timeout: 30000,
                async run() {
                    const where = `${name} at ${size} in ${mode}`;
                    const env = odoo.__WOWL_DEBUG__.root.env;
                    const before = env.services.action.currentController;
                    try {
                        await env.services.menu.selectMenu(id);
                    } catch (error) {
                        throw new Error(`${where}: the screen did not open: ${error.message}`);
                    }
                    // A failed load can leave the page on another screen with no dialog yet: the menu's action must show.
                    await check(where, () => {
                        const shown = env.services.action.currentController?.action;
                        const menu = env.services.menu.getMenu(id);
                        // A server action (Replenishment) shows the action it returns: a new screen is enough.
                        const server = menu.actionModel === "ir.actions.server" && env.services.action.currentController !== before;
                        return server || shown?.id === menu.actionID ? undefined : String(shown?.name);
                    });
                    // A menu that opens a dialog (target new): close it before the next menu.
                    document.querySelector(".modal .btn-close")?.click();
                    // The pivot view of the menu's action, too: its styles come from the lazy bundle (review round 1, F2).
                    const action = env.services.action.currentController?.action;
                    if (action?.target !== "new" && action?.views?.some(([, type]) => type === "pivot")) {
                        await env.services.action.switchView("pivot");
                        await check(`${where}, pivot`, () => {
                            const shown = env.services.action.currentController?.view?.type;
                            return shown === "pivot" ? undefined : shown;
                        });
                    }
                },
            })),
            // A record's form, full page (run 4 D19: the quotation's "Tax Excl.").
            ...(window.tecbaseScreen?.records || []).map(({ name, model, id }) => ({
                content: `${name} at ${size} in ${mode}`,
                trigger: ".o_main_navbar",
                timeout: 30000,
                async run() {
                    const where = `${name} at ${size} in ${mode}`;
                    const env = odoo.__WOWL_DEBUG__.root.env;
                    await env.services.action.doAction({ type: "ir.actions.act_window", res_model: model, res_id: id, views: [[false, "form"]] });
                    await check(where, () => {
                        const shown = env.services.action.currentController;
                        const { resModel, resId } = shown?.props || {};
                        return shown?.view?.type === "form" && resModel === model && resId === id ? undefined : `${shown?.view?.type} ${resModel} ${resId}`;
                    });
                },
            })),
        ];
    },
});
