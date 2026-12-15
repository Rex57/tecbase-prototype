import { Component, signal } from "@odoo/owl";
import { user } from "@web/core/user";
import { useBus, useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { menuService } from "@web/webclient/menus/menu_service";
import { WebClient } from "@web/webclient/webclient";

let opening = null; // the menu whose screen loads now

patch(menuService, {
    async start() {
        const menus = await super.start(...arguments);
        const { selectMenu } = menus;
        menus.selectMenu = async (menu) => {
            const mine = (opening = menus.getMenu(menu.id ?? menu));
            try {
                return await selectMenu(menu);
            } finally {
                opening = opening === mine ? null : opening;
            }
        };
        return menus;
    },
});

/**
 * The title bar (run 8a, D3; the prototype's .topbar): the app, Odoo's own trail of steps, and the company. A menu's screen
 * has the menu's name; every other page has Odoo's.
 */
export class TitleBar extends Component {
    static template = "tecbase_theme.TitleBar";

    setup() {
        this.action = useService("action");
        this.menu = useService("menu");
        this.company = user.activeCompany.name;
        this.steps = signal([]);
        useBus(this.env.bus, "ACTION_MANAGER:UI-UPDATED", ({ detail: mode }) => mode !== "new" && this.update());
    }

    update() {
        const { action, config, view } = this.action.currentController;
        const menu = this.menuOf(action);
        if (menu && config.breadcrumbs.length === 1 && view?.type !== "form") {
            action.display_name = menu.name; // its other views (list, board) take their name from it
            config.setDisplayName(menu.name);
        }
        this.steps.set(action.tag === "tecbase.apps_home" ? [] : config.breadcrumbs);
    }

    /** The menu that opened the action; for a page opened by its address, the app's first menu with that action. */
    menuOf(action) {
        if (opening && !opening.children.length && opening.id !== opening.appID) {
            return opening;
        }
        return this.menu
            .getAll()
            .find((menu) => menu.actionID === action.id && menu.appID === this.app?.id && menu.id !== menu.appID && !menu.children.length);
    }

    get app() {
        return this.menu.getCurrentApp();
    }

    get appHref() {
        return `/odoo/${this.app.actionPath || "action-" + this.app.actionID}`;
    }
}

patch(WebClient, { components: { ...WebClient.components, TitleBar } });
