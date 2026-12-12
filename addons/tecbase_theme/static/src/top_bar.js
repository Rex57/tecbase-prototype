import { useBus } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { NavBar } from "@web/webclient/navbar/navbar";

// D11: the prototype's top bar marks the current menu (product-navigation.css .gn-top.active).
patch(NavBar.prototype, {
    setup() {
        super.setup();
        useBus(this.env.bus, "ACTION_MANAGER:UI-UPDATED", () => this.render());
    },

    /** True when the shown action is the menu's, or one of its sub-menus' (a menu with sub-menus opens no action: CRM > Configuration has one). */
    isCurrentSection(section) {
        const actionId = this.actionService.currentController?.action.id;
        const holds = (menu) => (menu.childrenTree.length ? menu.childrenTree.some(holds) : menu.actionID === actionId);
        return Boolean(actionId) && holds(section);
    },
});
