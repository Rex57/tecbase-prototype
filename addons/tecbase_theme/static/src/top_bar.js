import { Component } from "@odoo/owl";
import { cookie } from "@web/core/browser/cookie";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { useBus, useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { NavBar } from "@web/webclient/navbar/navbar";
import { systrayItem as companySwitcher } from "@web/webclient/switch_company_menu/switch_company_menu";
import { AppearanceSwitch } from "./appearance";

// D11: the prototype's top bar marks the current menu (product-navigation.css .gn-top.active).
patch(NavBar.prototype, {
    setup() {
        super.setup();
        useBus(this.env.bus, "ACTION_MANAGER:UI-UPDATED", () => this.render());
    },

    async onNavBarDropdownItemSelection(menu) {
        // Two menus may share one action: the one the user clicked gets the line (a page opened by its address has none clicked).
        this.clickedMenu = menu && this.currentAppSections.some((section) => holdsMenu(section, menu.id)) ? menu : null;
        await super.onNavBarDropdownItemSelection(menu);
        this.render(); // the action may stay the same: no UI-UPDATED then
    },

    /** True when the shown action is the menu's, or one of its sub-menus' (a menu with sub-menus opens no action: CRM > Configuration has one). */
    isCurrentSection(section) {
        const actionId = this.actionService.currentController?.action.id;
        if (this.clickedMenu && this.clickedMenu.actionID === actionId) {
            return holdsMenu(section, this.clickedMenu.id);
        }
        const holds = (menu) => (menu.childrenTree.length ? menu.childrenTree.some(holds) : menu.actionID === actionId);
        return Boolean(actionId) && holds(section);
    },
});

const holdsMenu = (section, id) => section.id === id || section.childrenTree.some((child) => holdsMenu(child, id));

// Run 8a D4: the prototype's tools (navigation-tools.css .nu-tool), at the left of Odoo's chat and activity icons.
/** Light or Dark, whichever is not shown: the same choice as the user menu's Appearance. */
export class AppearanceButton extends AppearanceSwitch {
    static template = "tecbase_theme.AppearanceButton";

    get dark() {
        return cookie.get("color_scheme") === "dark";
    }

    get label() {
        return this.dark ? _t("Switch to light mode") : _t("Switch to dark mode");
    }
}

/** Odoo's command palette at its menu search. */
export class SearchButton extends Component {
    static template = "tecbase_theme.SearchButton";

    setup() {
        this.command = useService("command");
    }
}

registry
    .category("systray")
    .add("tecbase_theme.appearance", { Component: AppearanceButton }, { sequence: 31 })
    .add("tecbase_theme.search", { Component: SearchButton }, { sequence: 30 });

// The title bar names the company: the switcher shows only when there is a choice.
companySwitcher.isDisplayed = () => user.allowedCompaniesWithAncestors.length > 1;
