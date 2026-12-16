import { onMounted, onWillUnmount, signal } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { useSubEnv } from "@web/owl2/utils";
import { SearchableSetting } from "@web/webclient/settings_form_view/settings/searchable_setting";
import { SettingsBlock } from "@web/webclient/settings_form_view/settings/settings_block";
import { SettingsPage } from "@web/webclient/settings_form_view/settings/settings_page";
import { SettingsFormController } from "@web/webclient/settings_form_view/settings_form_controller";

// The Settings page in the prototype's form (run 8 T-7; app-view.js, settings(d)): Odoo's form and its save, with the search, the
// apps and the sections of the open app at the side, and a bar with Save only after a change. The sections are the blocks that show, so
// a block of another module is there by itself.

/** The component is in the list (a signal) while it shows. */
function useListed(component, list) {
    if (list) {
        onMounted(() => list.set([...list(), component]));
        onWillUnmount(() => list.set(list().filter((other) => other !== component)));
    }
}

patch(SettingsFormController.prototype, {
    setup() {
        super.setup();
        this.display.controlPanel = false; // the title bar has the page's name
        this.inputRef = signal.ref(); // the search at the side, which takes no focus by itself
        useSubEnv({ tecbaseSearch: { ref: this.inputRef, onInput: (ev) => this.debounceSearch(ev.target.value) } });
    },

    /** In the app "Settings" the page has its menu's name, not the app's once more. */
    displayName() {
        return this.initialApp === "general_settings" ? _t("General Settings") : super.displayName();
    },
});

patch(SettingsPage.prototype, {
    setup() {
        super.setup();
        this.search = this.env.tecbaseSearch;
        this.blocks = signal([]);
        this.current = signal(null); // the section in view
        useSubEnv({ tecbaseBlocks: this.blocks });
    },

    /** The blocks with a title that show, from top to bottom; in a search those with a result. */
    get sections() {
        return this.blocks()
            .filter((block) => block.props.title && block.found)
            .sort((a, b) => (a.titleEl.compareDocumentPosition(b.titleEl) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1));
    },

    isCurrent(section) {
        const { sections } = this;
        return section === (sections.includes(this.current()) ? this.current() : sections[0]);
    },

    /** "1/3": the switches that are on, of all; without a switch the number of settings. */
    count(section) {
        const settings = section.settings();
        const switches = settings.filter(({ fieldType }) => fieldType === "boolean");
        const { data } = this.env.model.root;
        return switches.length ? `${switches.filter(({ props }) => data[props.fieldName]).length}/${switches.length}` : settings.length || "";
    },

    isInvalid(section) {
        const fields = section.settings().flatMap((setting) => [...(setting.settingRef()?.querySelectorAll(".o_field_widget[name]") || [])]);
        return fields.some((el) => this.env.model.root.isFieldInvalid(el.getAttribute("name")));
    },

    goTo(section) {
        const page = this.settingsRef();
        const { scrollTop } = page;
        section.titleEl.scrollIntoView({ block: "start" });
        this.jumped = page.scrollTop !== scrollTop; // the last sections cannot reach the top: the one clicked stays marked
        this.current.set(section);
    },

    onScroll() {
        if (this.jumped) {
            this.jumped = false;
            return;
        }
        const top = this.settingsRef().getBoundingClientRect().top + 90;
        this.current.set(this.sections.findLast(({ titleEl }) => titleEl.getBoundingClientRect().top < top) || null);
    },
});

patch(SettingsBlock.prototype, {
    setup() {
        super.setup();
        this.settings = signal([]);
        useListed(this, this.env.tecbaseBlocks);
        useSubEnv({ tecbaseSettings: this.settings });
    },

    get titleEl() {
        return this.settingsContainerTitleRef();
    },

    get found() {
        return !this.state.search.value || this.showAllContainer() || this.settings().some((setting) => setting.visible());
    },
});

patch(SearchableSetting.prototype, {
    setup() {
        super.setup();
        useListed(this, this.env.tecbaseSettings);
    },

    /** The slot at the right of the name: the field that is no switch, or everything of a setting without one. */
    get valueSlot() {
        if (!this.labelString || !this.props.addLabel || this.fieldType === "boolean") {
            return null;
        }
        return this.props.fieldName ? "fieldSlot" : "default";
    },
});
