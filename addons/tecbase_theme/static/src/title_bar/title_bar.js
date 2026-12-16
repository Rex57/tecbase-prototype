import { Component, signal } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { user } from "@web/core/user";
import { useBus, useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { menuService } from "@web/webclient/menus/menu_service";
import { FormController } from "@web/views/form/form_controller";
import { WebClient } from "@web/webclient/webclient";
import { ACCOUNT } from "../account_page/account_page";

let opening = null; // the menu whose screen loads now

/** What a screen adds to the title bar while it shows: { Component, page }, or null (run 8 T-9). */
export const titleExtra = signal(null);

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
 * has the menu's name; every other page has Odoo's. An account page belongs to no app, and its way back stands at its side.
 */
export class TitleBar extends Component {
    static template = "tecbase_theme.TitleBar";
    extra = titleExtra;

    setup() {
        this.action = useService("action");
        this.menu = useService("menu");
        this.company = user.activeCompany.name;
        this.steps = signal([]);
        this.isAccount = signal(false);
        useBus(this.env.bus, "ACTION_MANAGER:UI-UPDATED", ({ detail: mode }) => mode !== "new" && this.update());
    }

    update() {
        const { action, config, view } = this.action.currentController;
        const menu = this.menuOf(action);
        if (menu && config.breadcrumbs.length === 1 && view?.type !== "form") {
            action.display_name = menu.name; // its other views (list, board) take their name from it
            config.setDisplayName(menu.name);
        }
        this.isAccount.set(action.tag === ACCOUNT);
        this.steps.set(action.tag === "tecbase.apps_home" ? [] : config.breadcrumbs);
    }

    /** The menu that opened the action; for a page opened by its address, the app's first menu with that action. */
    menuOf(action) {
        const page = (menu) => menu.id !== menu.appID && !menu.children.length;
        const own = this.menu.getAll().filter((menu) => menu.actionID === action.id && menu.appID === (opening || this.app)?.appID && page(menu));
        // A menu with a server action can open the screen of another menu (Register: the Dashboard), which keeps its name.
        return opening && page(opening) && (!own.length || own.includes(opening)) ? opening : own[0];
    }

    get app() {
        return this.menu.getCurrentApp();
    }

    get appHref() {
        return `/app/${this.app.actionPath || "action-" + this.app.actionID}`;
    }
}

// A record that has no number yet has the name "/" (a new transfer): its page, its browser tab and the next steps say "New".
patch(FormController.prototype, {
    displayName() {
        const name = super.displayName(...arguments);
        return name === "/" ? _t("New") : name;
    },
});

patch(WebClient, { components: { ...WebClient.components, TitleBar } });
