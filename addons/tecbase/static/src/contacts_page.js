import { Component, onMounted, onWillUnmount, proxy, signal, t, useProps } from "@odoo/owl";
import { importRecordsItem, ImportRecords } from "@base_import/import_records/import_records";
import { titleExtra } from "@tecbase_theme/title_bar/title_bar";
import { Dialog } from "@web/core/dialog/dialog";
import { CheckBox } from "@web/core/checkbox/checkbox";
import { Dropdown } from "@web/core/dropdown/dropdown";
import { DropdownItem } from "@web/core/dropdown/dropdown_item";
import { _t } from "@web/core/l10n/translation";
import { imageUrl } from "@web/core/utils/urls";
import { registry } from "@web/core/registry";
import { useAutofocus, useBus, useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { useLayoutEffect } from "@web/owl2/utils";
import { buildM2OFieldDescription, Many2OneField } from "@web/views/fields/many2one/many2one_field";
import { ControlPanel } from "@web/search/control_panel/control_panel";
import { SearchBar } from "@web/search/search_bar/search_bar";
import { formatInteger } from "@web/views/fields/formatters";
import { charField, CharField } from "@web/views/fields/char/char_field";
import { KanbanController } from "@web/views/kanban/kanban_controller";
import { ListController } from "@web/views/list/list_controller";
import { ListRenderer } from "@web/views/list/list_renderer";

// The Contacts page (run 8 D10; the prototype's contacts.html): Odoo's list and board of the contacts, with the number, Import and
// Add contact in the title bar, and Segment, Advanced filters, Columns and Export in the list bar. Each one calls Odoo's own part.
const CONTACTS = "contacts.action_contacts";

export class ContactsTitle extends Component {
    static template = "tecbase.ContactsTitle";
    props = useProps({ page: t.object() });

    importRecords() {
        const { actionService, env } = this.props.page;
        ImportRecords.prototype.importRecords.call({ action: actionService, env });
    }
}

/** Columns (the list's own column choice, as a button) and Export (Odoo's export). */
export class ContactsTools extends Component {
    static template = "tecbase.ContactsTools";
    static components = { CheckBox, Dropdown, DropdownItem };
    props = useProps({ page: t.object() });
}

/** The name of a new segment. */
export class SegmentDialog extends Component {
    static template = "tecbase.SegmentDialog";
    static components = { Dialog };
    props = useProps({ close: t.function(), save: t.function(), names: t.array() });
    input = signal.ref();

    setup() {
        this.title = _t("New segment");
        this.state = proxy({ name: "" });
        useAutofocus({ ref: this.input });
    }

    /** The list has a segment with this name: the two would look the same (run 8 F38). */
    get isTaken() {
        const same = (name) => name.trim().toLowerCase();
        return this.props.names.some((name) => same(name) === same(this.state.name));
    }

    async save() {
        const description = this.state.name.trim();
        if (description && !this.isTaken) {
            await this.props.save(description);
            this.props.close();
        }
    }
}

/** Segment (Odoo's saved searches) and Advanced filters (Odoo's filter editor). */
export class ContactsFilters extends Component {
    static template = "tecbase.ContactsFilters";
    static components = { Dropdown, DropdownItem };

    setup() {
        this.dialog = useService("dialog");
        this.segments = signal([]);
        this.isFiltered = signal(false);
        this.readSearch();
        useBus(this.env.searchModel, "update", () => this.readSearch());
    }

    readSearch() {
        const { searchModel } = this.env;
        this.segments.set(searchModel.getSearchItems((item) => item.type === "favorite" && !item.isInvalid));
        this.isFiltered.set(searchModel.facets.length > 0);
    }

    get active() {
        return this.segments().find((segment) => segment.isActive);
    }

    /** One segment; none of them without an argument. */
    choose(segment = this.active) {
        if (segment && (segment.id !== this.active?.id || arguments.length === 0)) {
            this.env.searchModel.toggleSearchItem(segment.id);
        }
    }

    newSegment() {
        const save = (description) => this.env.searchModel.createNewFavorite({ description, isDefault: false, isShared: false, embeddedActionId: false });
        this.dialog.add(SegmentDialog, { save, names: this.segments().map(({ description }) => description) });
    }
}

for (const { prototype } of [ListController, KanbanController]) {
    patch(prototype, {
        setup() {
            super.setup(...arguments);
            if (this.env.config.actionXmlId !== CONTACTS || this.env.inDialog) {
                return;
            }
            this.env.config.contactsPage = this;
            this.canImport = importRecordsItem.isDisplayed(this.env);
            this.contactCount = signal("");
            useLayoutEffect((text) => this.contactCount.set(text), () => [this.contactCountText]);
            const extra = { Component: ContactsTitle, page: this };
            onMounted(() => titleExtra.set(extra));
            onWillUnmount(() => titleExtra() === extra && titleExtra.set(null)); // the next screen may have set its own
        },

        get contactCountText() {
            const { root, useSampleModel } = this.model;
            const count = useSampleModel ? 0 : root.recordCount ?? root.count;
            const number = formatInteger(count) + (!useSampleModel && root.hasLimitedCount ? "+" : "");
            return count === 1 ? _t("%s contact", number) : _t("%s contacts", number);
        },
    });
}

patch(ListRenderer.prototype, {
    setup() {
        super.setup(...arguments);
        if (this.env.config?.contactsPage) {
            this.env.config.contactsPage.renderer = this; // it holds the column choice
        }
    },
});

patch(ControlPanel.prototype, {
    get contactsPage() {
        return this.env.config.contactsPage;
    },
    get contactsTools() {
        return ContactsTools;
    },
    get contactsFilters() {
        return ContactsFilters;
    },
});

patch(SearchBar.prototype, {
    get hint() {
        return this.env.config.actionXmlId === CONTACTS && !this.env.inDialog ? _t("Search contacts") : _t("Search...");
    },
});

/** The name of a contact in the list, with its picture and "View profile". */
export class ContactName extends CharField {
    static template = "tecbase.ContactName";

    get picture() {
        const { resModel, resId, data } = this.props.record;
        return imageUrl(resModel, resId, "avatar_128", { unique: data.write_date });
    }
}
registry.category("fields").add("tecbase_contact_name", {
    ...charField,
    component: ContactName,
    fieldDependencies: [{ name: "write_date", type: "datetime" }],
});

/** The salesperson; an empty cell shows the field's hint (run 8 F37). */
export class Assignee extends Many2OneField {
    static template = "tecbase.Assignee";
}
registry.category("fields").add("tecbase_assignee", buildM2OFieldDescription(Assignee));
