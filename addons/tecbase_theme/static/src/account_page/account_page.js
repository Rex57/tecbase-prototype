import { Component, onMounted, onWillStart, proxy, signal, useProps } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";
import { imageUrl } from "@web/core/utils/urls";
import { createElement, parseXML, serializeXML } from "@web/core/utils/xml";
import { useSubEnv } from "@web/owl2/utils";
import { useSetupAction } from "@web/search/action_hook";
import { ContactImageField, contactImageField } from "@web/views/fields/contact_image/contact_image_field";
import { useStatusIndicator } from "@web/views/form/form_status_indicator/form_status_indicator";
import { View } from "@web/views/view";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";
import { AppearanceSwitch, STORAGE_KEY } from "../appearance";
import { useNoApp } from "../apps_home/apps_home";

// The account pages (run 8 D11; the prototype's profile.html and profile-notifications.html): the user's own record in Odoo's
// preferences form. The form stays the source: each of its tabs is a section, so a part of another module is there by itself.
export const ACCOUNT = "tecbase.account";
const { DateTime } = luxon;

/** Opens an account page; from one to the other the way back stays the screen before them. */
export function openAccountPage(action, page) {
    const here = action.currentController?.action.tag === ACCOUNT;
    return action.doAction(`tecbase_theme.action_${page}`, here ? { stackPosition: "replaceCurrentAction" } : {});
}

/** The links for users with Settings rights; tecbase adds the Teams, whose app is not in this module. A link with a card name is in the
 * Overview's Business card, under the prototype's name (settings-navigation.js: Business details, Members, Apps). */
export const businessLinks = [
    {
        icon: "tune",
        name: _t("Business details"),
        card: _t("Business details"),
        get action() {
            return { type: "ir.actions.act_window", name: String(this.name), res_model: "res.company", res_id: user.activeCompany.id, views: [[false, "form"]] };
        },
    },
    { icon: "badge", name: _t("Members & permissions"), card: _t("Members"), action: "base.action_res_users" },
    { icon: "apps", name: _t("Apps"), card: _t("Apps"), action: "base_setup.action_general_configuration" },
];

/** A title, its help and the nodes of a section. */
function section(name, title, help, nodes) {
    return createElement("div", { class: "o_tecbase_section", name }, [
        createElement("h2", [String(title)]),
        ...(help ? [createElement("p", [String(help)])] : []),
        ...nodes,
    ]);
}

/** A label over its field. Odoo has them as neighbours; the label is for a phone alone, and an icon stands in its place. */
function labelled(label) {
    const value = label.nextElementSibling;
    const invisible = value.getAttribute("invisible");
    label.removeAttribute("class");
    value.querySelectorAll("i").forEach((icon) => icon.remove());
    return createElement("div", { class: "o_tecbase_field", ...(invisible && { invisible }) }, [label, ...(value.matches("h1") ? value.childNodes : [value])]);
}

const widget = (name) => createElement("widget", { name });

const PAGES = {
    /** Odoo's preferences form in the prototype's order; what is not named here keeps its place in its own section. */
    profile(form) {
        const image = form.querySelector("field[name=image_1920]");
        image.setAttribute("widget", "tecbase_profile_picture");
        form.querySelectorAll("footer, widget[name=notification_alert], field[name=notification_type]").forEach((el) => el.remove()); // the Notifications page has them
        const head = form.querySelector(".o_form_header_details");
        const details = createElement("div", { class: "o_tecbase_fields" }, [...form.querySelectorAll(".o_form_header_details > label, label[for=lang]")].map(labelled));
        const others = [...head.children].filter((el) => !el.matches("h1, div:empty"));
        const pages = [...form.querySelectorAll("notebook > page")].map((page) => {
            const isSecurity = page.getAttribute("name") === "page_security";
            const part = section(page.getAttribute("name"), page.getAttribute("string"), isSecurity && _t("Manage access to your account."), [...page.childNodes]);
            if (page.hasAttribute("invisible")) {
                part.setAttribute("invisible", page.getAttribute("invisible"));
            }
            return part;
        });
        pages.sort((a, b) => (b.getAttribute("name") === "page_security") - (a.getAttribute("name") === "page_security"));
        form.querySelector("notebook").remove();
        head.remove();
        const sheet = form.querySelector("sheet");
        sheet.replaceWith(
            image,
            ...sheet.childNodes, // fields that do not show, which the others need
            section("appearance", _t("Appearance"), _t("Choose how TecBase looks on this device."), [widget("tecbase_appearance")]),
            section("details", _t("Personal details"), _t("Your name and account information."), [details, ...(others.length ? [createElement("group", others)] : [])]),
            ...pages,
            widget("tecbase_account_actions")
        );
    },

    notifications(form) {
        const type = form.querySelector("field[name=notification_type]");
        type.setAttribute("widget", "selection");
        const row = createElement("div", { class: "o_tecbase_row" }, [
            createElement("div", [createElement("h2", [String(_t("Messages and updates"))]), createElement("p", [String(_t("Choose where they reach you."))])]),
            type,
        ]);
        form.replaceChildren(widget("notification_alert"), row, widget("tecbase_notification_choices"));
    },
};

/** The form of one page, from Odoo's preferences form. */
export function accountArch(arch, page) {
    const form = parseXML(arch);
    PAGES[page](form);
    return serializeXML(form);
}

/** The Overview's two cards (run 8b T-14; the prototype's settings-navigation.js:87-103, no Billing): read with the user's rights. */
async function overview(orm) {
    const [[me], [company], members, home] = await Promise.all([
        orm.read("res.users", [user.userId], ["notification_type"]),
        orm.read("res.company", [user.activeCompany.id], ["city"]),
        orm.searchCount("res.users", [["share", "=", false]]),
        orm.call("ir.ui.menu", "get_tecbase_home", []),
    ]);
    const apps = home.flatMap((group) => group.apps);
    const tz = user.tz;
    return {
        login: user.login,
        role: user.isSystem ? _t("%(login)s · Owner of %(business)s", { login: user.login, business: user.activeCompany.name })
            : _t("%(login)s · Member of %(business)s", { login: user.login, business: user.activeCompany.name }),
        look: { light: _t("Light"), dark: _t("Dark") }[browser.localStorage.getItem(STORAGE_KEY)] || _t("System"),
        notifications: me.notification_type === "inbox" ? _t("In TecBase") : _t("By email"),
        initials: user.activeCompany.name.split(/\s+/).map((word) => word[0]).slice(0, 2).join("").toUpperCase(),
        city: company.city || _t("Your business"),
        apps,
        appCount: apps.length === 1 ? _t("1 app installed") : _t("%s apps installed", apps.length),
        members,
        timeZone: tz ? `${tz.replaceAll("_", " ")} (GMT${DateTime.now().setZone(tz).toFormat("Z")})` : "—",
    };
}

export class AccountPage extends Component {
    static template = "tecbase_theme.AccountPage";
    static components = { View };
    props = useProps({ ...standardActionServiceProps });
    side = signal.ref();

    setup() {
        this.action = useService("action");
        const orm = useService("orm");
        const view = useService("view");
        this.page = this.props.action.params.page;
        this.userName = user.name;
        this.companyName = user.activeCompany.name;
        this.picture = imageUrl("res.partner", user.partnerId, "avatar_128", { unique: user.writeDate });
        this.pages = [
            { id: "profile", icon: "person", name: _t("Profile & appearance") },
            { id: "notifications", icon: "notifications", name: _t("Notifications") },
        ];
        this.businessLinks = user.isSystem ? businessLinks : []; // Odoo's rights refuse the others on the server
        this.cardLinks = this.businessLinks.filter((link) => link.card).map((link) => ({ link, name: link.card })); // by their own name, not their place (F27)
        useNoApp();
        onMounted(() => this.side().querySelector("[aria-current]").scrollIntoView({ block: "nearest", inline: "nearest" })); // on a phone the side is a strip (run 8 F35)
        useSubEnv({ config: { ...this.env.config, setDisplayName: () => {} } }); // the form would name the page after the user
        onWillStart(async () => {
            if (this.page === "overview") {
                this.overview = await overview(orm);
                return;
            }
            const { views } = await orm.call("res.users", "action_get"); // an employee has a form of their own
            const [viewId] = views.find(([, type]) => type === "form");
            const { fields, relatedModels, views: loaded } = await view.loadViews({ context: {}, resModel: "res.users", views: [[viewId, "form"]] });
            this.viewProps = {
                type: "form",
                resModel: "res.users",
                resId: user.userId,
                views: [[viewId, "form"]],
                arch: accountArch(loaded.form.arch, this.page),
                fields,
                relatedModels,
                display: { controlPanel: false },
                __beforeLeave__: this.env.__beforeLeave__, // View gives its form no other: a change would be lost on the way out
            };
        });
    }

    get back() {
        const step = this.env.config.breadcrumbs.at(-2);
        const isHome = /\/apps-home(\?|$)/.test(step?.url); // its path; without a step the button goes there too
        return step && !isHome ? _t("Back to %s", step.name) : _t("Back to apps");
    }

    openPage({ id }) {
        return id === this.page || openAccountPage(this.action, id);
    }
}
registry.category("actions").add(ACCOUNT, AccountPage);

/** The picture, the name and "Change picture" (.personal-identity). */
export class ProfilePicture extends ContactImageField {
    static template = "tecbase_theme.ProfilePicture";
}
registry.category("fields").add("tecbase_profile_picture", { ...contactImageField, component: ProfilePicture });

/** The three pictures (.appearance-options). */
export class AppearancePictures extends AppearanceSwitch {
    static template = "tecbase_theme.AppearancePictures";
}
registry.category("view_widgets").add("tecbase_appearance", { component: AppearancePictures });

/** The bar with Save of the Settings page, only after a change (run 8 D20). */
export class AccountActions extends Component {
    static template = "tecbase_theme.AccountActions";
    props = useProps(standardWidgetProps);

    setup() {
        this.action = useService("action");
        this.status = useStatusIndicator(this.props.record.model);
    }

    get isDirty() {
        return this.status.props().isDirty;
    }

    async save() {
        if (await this.props.record.save()) {
            await this.action.doAction("reload_context"); // as Odoo's "Update Preferences": the new language, name and picture
        } else {
            await new Promise(requestAnimationFrame); // Odoo marks the fields with an error in its next render
            document.querySelector(".o_tecbase_account_main .o_field_invalid :is(input, textarea, select, [contenteditable=true])")?.focus(); // it can be far above the button (run 8 F33)
        }
    }

    discard() {
        return this.props.record.discard();
    }
}
registry.category("view_widgets").add("tecbase_account_actions", { component: AccountActions });

/** Discuss's own two choices, which are not in the preferences form, and the bar for the whole page. */
export class NotificationChoices extends AccountActions {
    static template = "tecbase_theme.NotificationChoices";

    setup() {
        super.setup();
        const { self_user, settings } = useService("mail.store");
        this.settings = settings;
        this.saved = proxy({ sound: settings.messageSound ? "on" : "off", channels: self_user.res_users_settings_id.channelNotifications });
        this.state = proxy({ ...this.saved });
        useSetupAction({
            beforeLeave: () => this.store(), // as Odoo's form
            beforeUnload: (ev) => {
                if (this.isChosen) {
                    ev.preventDefault();
                    ev.returnValue = "Unsaved changes";
                }
            },
        });
    }

    get isChosen() {
        return this.state.sound !== this.saved.sound || this.state.channels !== this.saved.channels;
    }

    get isDirty() {
        return super.isDirty || this.isChosen;
    }

    async store() {
        const { sound, channels } = this.state;
        this.settings.messageSound = sound === "on";
        if (channels !== this.saved.channels) {
            await this.settings.setCustomNotifications(channels);
        }
        Object.assign(this.saved, { sound, channels });
    }

    async save() {
        await this.store();
        await super.save();
    }

    discard() {
        Object.assign(this.state, this.saved);
        return super.discard();
    }
}
registry.category("view_widgets").add("tecbase_notification_choices", { component: NotificationChoices });
