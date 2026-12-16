import { registry } from "@web/core/registry";

// Run 8 T-9: the number follows the search, a click on a row opens its contact, and Add contact a new one, in the Pop-up.
const count = (text) => ({ content: `the number says ${text}`, trigger: `.o_tecbase_contact_count:contains(/^${text}$/)` });

registry.category("web_tour.tours").add("tecbase_contacts", {
    steps: () => [
        { content: "search", trigger: ".o_searchview_input", run: "edit Tour Contact" },
        { content: "the name", trigger: ".o_searchview_autocomplete .o-dropdown-item:contains(Name)", run: "click" },
        count("2 contacts"),
        { content: "two rows, each with View profile", trigger: ".o_list_view:has(.o_data_row:contains(Tour Contact A):contains(View profile)):has(.o_data_row:contains(Tour Contact B))" },
        { content: "a row", trigger: ".o_data_row .o_tecbase_contact:contains(Tour Contact B)", run: "click" },
        { content: "its contact in the Pop-up", trigger: ".modal .o_form_view [name=name] .o_input:value(Tour Contact B)" },
        { content: "close", trigger: ".modal .btn-close", run: "click" },
        { content: "Add contact", trigger: "body:not(:has(.modal)) .o_tecbase_title_actions .btn-primary:contains(Add contact)", run: "click" },
        { content: "a new contact in the Pop-up", trigger: ".modal .o_form_view [name=name] .o_input:value(/^$/)", run: "edit Tour Contact C" },
        { content: "close: it saves", trigger: ".modal .btn-close", run: "click" },
        count("3 contacts"),
        { content: "the search off", trigger: ".o_tecbase_clear", run: "click" },
        { content: "more contacts", trigger: ".o_tecbase_contact_count:not(:contains(/^3 contacts$/))" },
    ],
});
