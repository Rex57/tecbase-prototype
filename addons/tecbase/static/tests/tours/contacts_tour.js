import { waitUntil } from "@odoo/hoot-dom";
import { registry } from "@web/core/registry";
import { checkTicks } from "@tecbase/../tests/tours/screens_tour";

// Run 8 T-9: the number follows the search, a click on a row opens its contact, and Add contact a new one, in the Pop-up.
const count = (text) => ({ content: `the number says ${text}`, trigger: `.o_tecbase_contact_count:contains(/^${text}$/)` });

registry.category("web_tour.tours").add("tecbase_contacts", {
    steps: () => [
        { content: "the search's hint", trigger: ".o_searchview_input[placeholder='Search contacts']" },
        { content: "search", trigger: ".o_searchview_input", run: "edit Tour Contact" },
        { content: "the name", trigger: ".o_searchview_autocomplete .o-dropdown-item:contains(Name)", run: "click" },
        count("2 contacts"),
        { content: "two rows, each with View profile", trigger: ".o_list_view:has(.o_data_row:contains(Tour Contact A):contains(View profile)):has(.o_data_row:contains(Tour Contact B))" },
        { content: "a contact without a salesperson; a click on the cell opens it", trigger: ".o_data_row:contains(Tour Contact B) td[name=user_id] .text-muted:contains(/^Unassigned$/)", run: "click" },
        { content: "its contact in the Pop-up", trigger: ".modal .o_form_view [name=name] .o_input:value(Tour Contact B)" },
        { content: "close", trigger: ".modal .btn-close", run: "click" },
        { content: "Add contact", trigger: "body:not(:has(.modal)) .o_tecbase_title_actions .btn-primary:contains(Add contact)", run: "click" },
        { content: "a new contact in the Pop-up", trigger: ".modal .o_form_view [name=name] .o_input:value(/^$/)", run: "edit Tour Contact C" },
        { content: "close: it saves", trigger: ".modal .btn-close", run: "click" },
        count("3 contacts"),
        { content: "the search off", trigger: ".o_tecbase_clear", run: "click" },
        { content: "more contacts", trigger: ".o_tecbase_contact_count:not(:contains(/^3 contacts$/))" },
        { content: "the hierarchy", trigger: ".o_switch_view.o_hierarchy", run: "click" },
        { content: "its button", trigger: ".o_hierarchy_button_add:contains(/^Add contact$/)" },
    ],
});

// Run 8 F36: the search's menu stands under the search box, from its start, with an empty box and with a facet in it.
const menuUnderBox = (content) => ({
    content,
    trigger: ".o_search_bar_menu",
    async run() {
        const rect = (selector) => document.querySelector(selector).getBoundingClientRect();
        const places = () => [rect(".o_cp_searchview"), rect(".o_search_bar_menu")];
        const isUnder = ([box, menu]) => Math.abs(menu.left - box.left) <= 1 && menu.top >= box.bottom && menu.top <= box.bottom + 12 && menu.right <= window.innerWidth;
        await waitUntil(() => isUnder(places()), { timeout: 3000 }).catch(() => {}); // a facet can make the box higher: the menu follows it
        const [box, menu] = places();
        if (!isUnder([box, menu])) {
            throw new Error(`${content}: the box goes from ${box.left} to ${box.right} and ends at ${box.bottom}; the menu from ${menu.left} to ${menu.right}, at ${menu.top}`);
        }
    },
});
const ticks = (content, menu) => ({ content: `the tick of ${content}`, trigger: `${menu} .dropdown-item:is(.selected, .active)`, run: () => checkTicks(content, menu) }); // run 8 F41
registry.category("web_tour.tours").add("tecbase_contacts_search_menu", {
    steps: () => [
        ...(window.innerWidth < 700 ? [{ content: "the search of a phone", trigger: ".o_control_panel button:has(.oi[data-icon=search]):not(.o_cp_searchview button)", run: "click" }] : []),
        { content: "the menu", trigger: ".o_searchview_dropdown_toggler", run: "click" },
        menuUnderBox("an empty box"),
        { content: "a filter", trigger: ".o_search_bar_menu .o_menu_item:contains(Subject to VAT)", run: "click" },
        { content: "its facet", trigger: ".o_searchview_facet:contains(Subject to VAT)" },
        menuUnderBox("a facet in the box"),
        ticks("a filter", ".o_search_bar_menu .o_filter_menu"),
        { content: "a group", trigger: ".o_search_bar_menu .o_group_by_menu .o_menu_item:not(.o_accordion_toggle)", run: "click" },
        ticks("a group", ".o_search_bar_menu .o_group_by_menu"),
        { content: "a favourite", trigger: ".o_search_bar_menu .o_favorite_item:contains(Tour Segment)", run: "click" },
        ticks("a favourite", ".o_search_bar_menu .o_favorite_menu"),
        { content: "the menu closes", trigger: ".o_searchview_dropdown_toggler", run: "click" },
        { content: "the segments", trigger: "body:not(:has(.o_search_bar_menu)) .o_tecbase_segment:contains(Tour Segment)", run: "click" },
        ticks("a segment", ".o_tecbase_segment_menu"),
    ],
});
