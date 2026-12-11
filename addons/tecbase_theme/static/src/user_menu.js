import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { patch } from "@web/core/utils/patch";
import { session } from "@web/session";
import { UserMenu } from "@web/webclient/user_menu/user_menu";
import { preferencesItem } from "@web/webclient/user_menu/user_menu_items";

const userMenuRegistry = registry.category("user_menuitems");
// The TecBase user menu, in this order; every other entry (Help, Shortcuts, Install App, Share, odoo.com) stays out.
const TECBASE_ITEMS = ["profile", "notification_settings", "im_status", "appearance", "settings", "log_out"];

export function profileItem() {
    return { ...preferencesItem(), id: "profile", description: _t("Profile") };
}

export function notificationSettingsItem() {
    return { ...preferencesItem(), id: "notification_settings", description: _t("Notification settings") };
}

// D9: General Settings (its path is "settings"), for users with Settings rights; Odoo's rights still refuse the others.
export function settingsItem(env) {
    return {
        type: "item",
        id: "settings",
        description: _t("Settings"),
        hide: !user.isSystem,
        // clearBreadcrumbs: the address is /app/settings, not /app/<the page before>/settings
        callback: () => env.services.action.doAction("base_setup.action_general_configuration", { clearBreadcrumbs: true }),
    };
}

userMenuRegistry
    .add("profile", profileItem)
    .add("notification_settings", notificationSettingsItem)
    .add("settings", settingsItem);

patch(UserMenu.prototype, {
    setup() {
        super.setup();
        this.tecbaseRole = session.tecbase_role; // decided on the server (D6)
    },
    getElements() {
        return TECBASE_ITEMS.filter((key) => userMenuRegistry.contains(key)).map((key) =>
            this.scope.run(() => userMenuRegistry.get(key)(this.env))
        ).filter((item) => !item.hide);
    },
});
