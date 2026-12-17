import { Component } from "@odoo/owl";
import { browser, location } from "@web/core/browser/browser";
import { cookie } from "@web/core/browser/cookie";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";

// Appearance is kept in this browser (D3): "light" or "dark" here; no entry means System.
export const STORAGE_KEY = "tecbase.appearance";

/** Writes the color_scheme cookie that Odoo reads to load the dark bundle, and the POS's own pos_color_scheme (D12); true when the page must reload. Runs in the till too. */
function applyAppearance(choice) {
    const dark = browser.matchMedia("(prefers-color-scheme: dark)").matches;
    const wanted = choice || (dark ? "dark" : "light");
    const page = location.pathname.startsWith("/pos/") ? "pos_color_scheme" : "color_scheme"; // the cookie of this page
    const shown = cookie.get(page) === "dark" ? "dark" : "light";
    for (const name of ["color_scheme", "pos_color_scheme"]) {
        if (cookie.get(name) !== wanted) {
            cookie.set(name, wanted);
        }
    }
    // A cookie the browser refuses must not reload the page again and again.
    return wanted !== shown && cookie.get(page) === wanted;
}

export class AppearanceSwitch extends Component {
    static template = "tecbase_theme.AppearanceSwitch";

    setup() {
        this.choices = [
            { id: "light", label: _t("Light") },
            { id: "dark", label: _t("Dark") },
            { id: "system", label: _t("System") },
        ];
        this.current = browser.localStorage.getItem(STORAGE_KEY) || "system";
    }

    choose(id) {
        if (id === "system") {
            browser.localStorage.removeItem(STORAGE_KEY);
        } else {
            browser.localStorage.setItem(STORAGE_KEY, id);
        }
        applyAppearance(id === "system" ? null : id);
        location.reload();
    }
}

export function appearanceItem() {
    return {
        type: "component",
        contentComponent: AppearanceSwitch,
        sequence: 68,
    };
}

registry.category("user_menuitems").add("appearance", appearanceItem);

// System follows the browser's light or dark setting on each load, and when it changes (the till reads its cookie at load).
registry.category("services").add("tecbase_appearance", {
    start() {
        const apply = () => {
            if (applyAppearance(browser.localStorage.getItem(STORAGE_KEY))) {
                location.reload();
            }
        };
        apply();
        browser.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", apply);
    },
});
