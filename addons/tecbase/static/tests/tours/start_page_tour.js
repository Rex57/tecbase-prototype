import { registry } from "@web/core/registry";

// The start page after login (T-2, D4).
function login(name) {
    return [
        { content: "the login", trigger: "input#login", run: `edit ${name}` },
        { content: "the password", trigger: "input#password", run: `edit ${name}` },
        { content: "Log in", trigger: "form.oe_login_form button[type=submit]", run: "click", expectUnloadPage: true },
    ];
}

registry.category("web_tour.tours").add("tecbase_login_apps_home", {
    steps: () => [
        ...login("admin"),
        { content: "the Apps home is the start page", trigger: ".o_action_manager .o_tecbase_apps_home .ah-tile" },
    ],
});

registry.category("web_tour.tours").add("tecbase_login_home_action", {
    steps: () => [
        ...login("home_contacts"),
        { content: "the user's own Home Action: Contacts", trigger: ".o_action_manager .o_breadcrumb:contains(Contacts)" },
        { content: "not the Apps home", trigger: "body:not(:has(.o_tecbase_apps_home))" },
    ],
});

// The app switcher in the top bar opens the Apps home; back returns to the screen before it.
registry.category("web_tour.tours").add("tecbase_app_switcher", {
    steps: () => [
        { content: "the quotation list", trigger: ".o_list_view .o_data_row:contains(Switcher Customer)" },
        {
            // Odoo writes the first page's history state a moment after it loads; a back to an entry with no
            // state loads nothing (router.js popstate), so the click waits for it.
            content: "the list's history state is written",
            trigger: "body",
            async run() {
                while (!history.state) {
                    await new Promise((resolve) => setTimeout(resolve, 50));
                }
            },
        },
        { content: "the app switcher", trigger: ".o_main_navbar .o_tecbase_app_switcher", run: "click" },
        { content: "the Apps home", trigger: ".o_action_manager .o_tecbase_apps_home .ah-tile" },
        { content: "no app name and no app menus in the top bar", trigger: ".o_main_navbar:not(:has(.o_menu_brand, .o_menu_sections .dropdown-toggle, .o_menu_sections .dropdown-item))" },
        { content: "the browser's back button", trigger: "body", run: () => history.back() },
        { content: "the quotation list again", trigger: ".o_action_manager .o_list_view .o_data_row:contains(Switcher Customer)" },
        { content: "Sales is the top bar's app again", trigger: ".o_main_navbar .o_menu_brand:contains(Sales)" },
    ],
});
