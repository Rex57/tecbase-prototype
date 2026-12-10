import { Component, onWillStart, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

/** The Apps home (design: The look module): a greeting, then the user's apps by group, from ir.ui.menu.get_tecbase_home(). */
export class AppsHome extends Component {
    static template = "tecbase_theme.AppsHome";
    props = useProps({ ...standardActionServiceProps });

    setup() {
        this.orm = useService("orm");
        this.menu = useService("menu");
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
}

registry.category("actions").add("tecbase.apps_home", AppsHome);
