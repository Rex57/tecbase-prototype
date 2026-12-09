import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { queryAllAttributes, queryAllTexts } from "@odoo/hoot-dom";
import { mockMatchMedia } from "@odoo/hoot-mock";
import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import {
    clearRegistry,
    contains,
    mountWithCleanup,
    patchWithCleanup,
} from "@web/../tests/web_test_helpers";
import { browser, location } from "@web/core/browser/browser";
import { cookie } from "@web/core/browser/cookie";
import { registry } from "@web/core/registry";
import { UserMenu } from "@web/webclient/user_menu/user_menu";
import { appearanceItem } from "@tecbase_theme/appearance";

const userMenuRegistry = registry.category("user_menuitems");

describe.current.tags("desktop");
defineMailModels();

beforeEach(() => {
    cookie.delete("color_scheme");
    cookie.delete("pos_color_scheme");
    browser.localStorage.removeItem("tecbase.appearance");
    clearRegistry(userMenuRegistry);
    userMenuRegistry.add("appearance", appearanceItem);
    patchWithCleanup(location, { reload: () => expect.step("reload") });
});

/** A browser where the user chose Light or Dark before. */
function chosenBefore(scheme) {
    browser.localStorage.setItem("tecbase.appearance", scheme);
    cookie.set("color_scheme", scheme);
}

async function openAppearance() {
    await mountWithCleanup(UserMenu);
    await contains("button.dropdown-toggle").click();
}

async function choose(label) {
    await openAppearance();
    await contains(`.o_tecbase_appearance button:contains(${label})`).click();
}

test("Dark sets the color_scheme cookie to dark and reloads", async () => {
    chosenBefore("light");
    await choose("Dark");
    expect(cookie.get("color_scheme")).toBe("dark");
    expect(cookie.get("pos_color_scheme")).toBe("dark"); // the POS reads its own cookie (D12)
    expect.verifySteps(["reload"]);
});

test("Light sets the color_scheme cookie to light and reloads", async () => {
    chosenBefore("dark");
    await choose("Light");
    expect(cookie.get("color_scheme")).toBe("light");
    expect(cookie.get("pos_color_scheme")).toBe("light");
    expect.verifySteps(["reload"]);
});

test("System in a browser that prefers dark sets the cookie to dark", async () => {
    chosenBefore("light");
    mockMatchMedia({ "prefers-color-scheme": "dark" });
    await choose("System");
    expect(cookie.get("color_scheme")).toBe("dark");
    expect.verifySteps(["reload"]);
});

test("System in a browser that prefers light sets the cookie to light", async () => {
    chosenBefore("dark");
    mockMatchMedia({ "prefers-color-scheme": "light" });
    await choose("System");
    expect(cookie.get("color_scheme")).toBe("light");
    expect.verifySteps(["reload"]);
});

test("on load, System follows a browser that prefers dark", async () => {
    mockMatchMedia({ "prefers-color-scheme": "dark" });
    await mountWithCleanup(UserMenu);
    expect(cookie.get("color_scheme")).toBe("dark");
    expect.verifySteps(["reload"]);
});

test("on load, System in a browser that prefers light keeps the light page", async () => {
    mockMatchMedia({ "prefers-color-scheme": "light" });
    await mountWithCleanup(UserMenu);
    expect(cookie.get("color_scheme")).toBe("light");
    expect.verifySteps([]);
});

test("on load, a cookie that cannot be written gives no reload loop", async () => {
    mockMatchMedia({ "prefers-color-scheme": "dark" });
    patchWithCleanup(cookie, { set() {} });
    await mountWithCleanup(UserMenu);
    expect.verifySteps([]);
});

test("with no Appearance cookie, the switch shows System as chosen", async () => {
    await openAppearance();
    expect(queryAllTexts(".o_tecbase_appearance button")).toEqual(["Light", "Dark", "System"]);
    expect(queryAllAttributes(".o_tecbase_appearance button", "aria-checked")).toEqual([
        "false",
        "false",
        "true",
    ]);
});
