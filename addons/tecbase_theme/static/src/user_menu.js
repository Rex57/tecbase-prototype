import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { patch } from "@web/core/utils/patch";
import { session } from "@web/session";
import { BurgerMenu } from "@web/webclient/burger_menu/burger_menu";
import { UserMenu } from "@web/webclient/user_menu/user_menu";
import { openAccountPage } from "./account_page/account_page";

const userMenuRegistry = registry.category("user_menuitems");
// The TecBase user menu, in this order; every other entry (Help, Shortcuts, Install App, Share, odoo.com) stays out.
const TECBASE_ITEMS = ["profile", "notification_settings", "im_status", "appearance", "settings", "log_out"];

export function profileItem(env) {
    return { type: "item", id: "profile", description: _t("Profile"), callback: () => openAccountPage(env.services.action, "profile") };
}

export function notificationSettingsItem(env) {
    return { type: "item", id: "notification_settings", description: _t("Notification settings"), callback: () => openAccountPage(env.services.action, "notifications") };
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

for (const { prototype } of [UserMenu, BurgerMenu]) { // the phone's head is the burger menu's
    patch(prototype, {
        setup() {
            super.setup();
            this.tecbaseRole = session.tecbase_role; // decided on the server (D6)
        },
    });
}

patch(UserMenu.prototype, {
    getElements() {
        return TECBASE_ITEMS.filter((key) => userMenuRegistry.contains(key)).map((key) =>
            this.scope.run(() => userMenuRegistry.get(key)(this.env))
        ).filter((item) => !item.hide);
    },
});
