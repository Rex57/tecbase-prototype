import { registry } from "@web/core/registry";

// The web address /app (T-5, D6).
function address(pattern, content) {
    return {
        content,
        trigger: "body",
        async run() {
            // Odoo pushes the address after a tick: wait for it, at most 100 checks.
            for (let n = 0; n < 100 && !pattern.test(location.pathname); n++) {
                await new Promise((resolve) => setTimeout(resolve, 50));
            }
            if (!pattern.test(location.pathname)) {
                throw new Error(`the address is ${location.pathname}, not ${pattern}`);
            }
        },
    };
}

const LIST = /^\/app\/action-(base\.action_partner_form|\d+)$/;

registry.category("web_tour.tours").add("tecbase_app_address_list", {
    steps: () => [
        { content: "the customers", trigger: ".o_list_view .o_data_row:contains(Address Person)" },
        address(LIST, "the list's /app address"),
        {
            // Odoo writes the first page's history state a moment after it loads (see start_page_tour.js in tecbase).
            content: "the list's history state is written",
            trigger: "body",
            async run() {
                while (!history.state) {
                    await new Promise((resolve) => setTimeout(resolve, 50));
                }
            },
        },
        { content: "open the record", trigger: ".o_data_row:contains(Address Person) td.o_data_cell", run: "click" },
        { content: "its form (a pop-up with tecbase_form_dialog)", trigger: ".o_form_view .o_field_widget[name=name]" },
        address(/^\/app\/action-[^/]+\/\d+$/, "the record's /app address"),
        {
            content: "close it",
            trigger: ".o_dialog .modal-header .btn-close, .o_breadcrumb .o_back_button a, .o_breadcrumb li.breadcrumb-item:first-child a",
            run: "click",
        },
        { content: "the list again", trigger: "body:not(:has(.o_dialog)) .o_list_view .o_data_row:contains(Address Person)" },
        address(LIST, "the list's /app address after the close"),
        {
            content: "an /odoo link inside the app",
            trigger: "body",
            run() {
                window.__tecbaseNoReload = 1;
                const link = document.createElement("a");
                link.href = "/odoo/action-base.action_partner_category_form";
                link.textContent = "Tags link";
                link.className = "o_tecbase_test_link";
                document.body.append(link);
            },
        },
        { content: "click it", trigger: "a.o_tecbase_test_link", run: "click" },
        { content: "the tags", trigger: ".o_breadcrumb:contains(Tags)" },
        address(/^\/app\/action-/, "the link's /app address"),
        {
            content: "no page reload",
            trigger: "body",
            run() {
                if (window.__tecbaseNoReload !== 1) {
                    throw new Error("the page reloaded");
                }
            },
        },
        { content: "back", trigger: "body", run: () => history.back() },
        { content: "the customers again", trigger: ".o_list_view .o_data_row:contains(Address Person)" },
        address(LIST, "the list's /app address after back"),
        {
            // A link to "#..." stays the page's own (Odoo's link handler leaves it; the calendar's event is one).
            content: "a # link is not taken as a route",
            trigger: "body",
            run() {
                const link = document.createElement("a");
                link.href = "#tecbase";
                link.textContent = "hash link";
                document.body.append(link);
                let taken = null;
                window.addEventListener("click", (ev) => (taken = ev.defaultPrevented), { once: true });
                link.click();
                if (taken !== false) {
                    throw new Error("Odoo's link handler took a # link");
                }
            },
        },
    ],
});

registry.category("web_tour.tours").add("tecbase_app_address_direct", {
    steps: () => [
        { content: "the record opens", trigger: ".o_form_view .o_field_widget[name=name]" },
        address(/^\/app\/action-[^/]+\/\d+$/, "the record's /app address"),
    ],
});

registry.category("web_tour.tours").add("tecbase_app_address_menu", {
    steps: () => [
        { content: "a menu of the Settings app", trigger: ".o_main_navbar .o_menu_sections button:contains(Users & Companies)", run: "click" },
        { content: "Users", trigger: ".o-dropdown--menu .dropdown-item:contains(Users)", run: "click" },
        { content: "the users", trigger: ".o_breadcrumb:contains(Users)" },
        address(/^\/app\//, "the menu's /app address"),
    ],
});

// F1: the service worker controls /app pages (its offline page), so its scope is /app.
registry.category("web_tour.tours").add("tecbase_app_address_service_worker", {
    steps: () => [
        { content: "the Apps home", trigger: ".o_action_manager .o_tecbase_apps_home" },
        {
            content: "a service worker registration covers this /app page",
            trigger: "body",
            async run() {
                // ready resolves only for a page inside a registration's scope; the tour's own timeout bounds it.
                const registration = await navigator.serviceWorker.ready;
                if (!registration.scope.endsWith("/app")) {
                    throw new Error(`the scope is ${registration.scope}`);
                }
            },
        },
    ],
});

// D9: the user menu's Settings item opens the Settings page at /app/settings.
registry.category("web_tour.tours").add("tecbase_user_menu_settings", {
    steps: () => [
        { content: "the user menu", trigger: ".o_main_navbar .o_user_menu", run: "click" },
        { content: "Settings", trigger: ".o-dropdown--menu .dropdown-item[data-menu=settings]", run: "click" },
        { content: "the Settings page", trigger: ".o_action_manager .o_settings_container" },
        address(/^\/app\/settings/, "the address is /app/settings"),
    ],
});

registry.category("web_tour.tours").add("tecbase_app_address_login", {
    steps: () => [
        { content: "the login", trigger: "input#login", run: "edit admin" },
        { content: "the password", trigger: "input#password", run: "edit admin" },
        { content: "Log in", trigger: "form.oe_login_form button[type=submit]", run: "click", expectUnloadPage: true },
        { content: "the Apps home", trigger: ".o_action_manager .o_tecbase_apps_home" },
        address(/^\/app(\/|$)/, "the address after login starts with /app"),
    ],
});
