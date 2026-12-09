import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { patch } from "@web/core/utils/patch";
import { session } from "@web/session";
import { UserMenu } from "@web/webclient/user_menu/user_menu";
import { preferencesItem } from "@web/webclient/user_menu/user_menu_items";

const userMenuRegistry = registry.category("user_menuitems");
// The TecBase user menu, in this order; every other entry (Help, Shortcuts, Install App, Share, odoo.com) stays out.
const TECBASE_ITEMS = ["profile", "notification_settings", "im_status", "appearance", "log_out"];

export function profileItem() {
    return { ...preferencesItem(), id: "profile", description: _t("Profile") };
}

export function notificationSettingsItem() {
    return { ...preferencesItem(), id: "notification_settings", description: _t("Notification settings") };
}

userMenuRegistry.add("profile", profileItem).add("notification_settings", notificationSettingsItem);

patch(UserMenu.prototype, {
    setup() {
        super.setup();
        this.tecbaseRole = session.tecbase_role; // decided on the server (D6)
    },
    getElements() {
        return TECBASE_ITEMS.filter((key) => userMenuRegistry.contains(key)).map((key) =>
            this.scope.run(() => userMenuRegistry.get(key)(this.env))
        );
    },
});
