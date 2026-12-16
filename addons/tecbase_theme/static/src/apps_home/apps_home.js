import { Component, onMounted, onWillStart, onWillUnmount, signal, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";
import { NavBar } from "@web/webclient/navbar/navbar";
import { WebClient } from "@web/webclient/webclient";

const noApp = signal(0); // the screens shown that belong to no app; one opens before the other closes

/** The screen belongs to no app: the top bar shows no app name and no app menus there (D14; run 8 D11). */
export function useNoApp() {
    onMounted(() => noApp.set(noApp() + 1));
    onWillUnmount(() => noApp.set(noApp() - 1));
}

/** The Apps home (design: The look module): a greeting, then the user's apps by group, from ir.ui.menu.get_tecbase_home(). */
export class AppsHome extends Component {
    static template = "tecbase_theme.AppsHome";
    props = useProps({ ...standardActionServiceProps });

    setup() {
        this.orm = useService("orm");
        this.menu = useService("menu");
        this.action = useService("action");
        this.canEditApps = user.isSystem; // D3: only users with Settings rights; the server refuses the others
        useNoApp();
        onWillStart(async () => {
            this.groups = await this.orm.call("ir.ui.menu", "get_tecbase_home", []);
        });
    }

    get greeting() {
        // The prototype's words for the time of day (apps-home.js).
        const hour = new Date().getHours();
        const hi = hour < 5 ? _t("Hi") : hour < 12 ? _t("Good morning") : hour < 18 ? _t("Good afternoon") : _t("Good evening");
        const first = (user.name || "").split(" ")[0];
        return first ? `${hi}, ${first}` : hi;
    }

    appCount(group) {
        return group.apps.length === 1 ? _t("1 app") : _t("%s apps", group.apps.length);
    }

    openApp(app) {
        return this.menu.selectMenu(app.id);
    }

    editApps() {
        // General Settings, whose first block is tecbase's "TecBase apps" switches
        return this.action.doAction("base_setup.action_general_configuration");
    }
}

registry.category("actions").add("tecbase.apps_home", AppsHome);

// The start page (D4): the Apps home in place of the first app; a user's own Home Action still wins, as Odoo loads it first.
patch(WebClient.prototype, {
    _loadDefaultApp() {
        return this.actionService.doAction("tecbase_theme.action_apps_home", { clearBreadcrumbs: true });
    },
});

patch(NavBar.prototype, {
    get currentApp() {
        return noApp() ? null : super.currentApp;
    },
});
