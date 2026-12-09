import { Component } from "@odoo/owl";
import { browser, location } from "@web/core/browser/browser";
import { cookie } from "@web/core/browser/cookie";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";

// Appearance is kept in this browser (D3): "light" or "dark" here; no entry means System.
const STORAGE_KEY = "tecbase.appearance";

/** Writes the color_scheme cookie that Odoo reads to load the dark bundle; true when the page must reload. */
function applyAppearance(choice) {
    const dark = browser.matchMedia("(prefers-color-scheme: dark)").matches;
    const wanted = choice || (dark ? "dark" : "light");
    const shown = cookie.get("color_scheme") === "dark" ? "dark" : "light";
    if (cookie.get("color_scheme") !== wanted) {
        cookie.set("color_scheme", wanted);
    }
    // A cookie the browser refuses must not reload the page again and again.
    return wanted !== shown && cookie.get("color_scheme") === wanted;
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

// System follows the browser's light or dark setting on each load.
registry.category("services").add("tecbase_appearance", {
    start() {
        if (applyAppearance(browser.localStorage.getItem(STORAGE_KEY))) {
            location.reload();
        }
    },
});
