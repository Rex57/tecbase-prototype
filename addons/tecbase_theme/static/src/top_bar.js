import { useBus } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { NavBar } from "@web/webclient/navbar/navbar";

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
