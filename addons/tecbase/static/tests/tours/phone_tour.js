import { registry } from "@web/core/registry";

const sheet = ".o_tecbase_menu_sheet";

// D5: at phone size the menu button opens the prototype's menu sheet: the app's menus, then the apps by group.
registry.category("web_tour.tours").add("tecbase_menu_sheet", {
    steps: () => [
        { content: "open the menu", trigger: ".o_menu_toggle", run: "click" },
        { content: "the sheet starts with CRM's menus", trigger: `${sheet} section:first-child h2:contains(CRM)` },
        { content: "CRM's own entries", trigger: `${sheet} section:first-child .o_tecbase_menu_sheet_link:contains(My Pipeline)` },
        { content: "then the app groups", trigger: `${sheet} section:last-child .o_tecbase_menu_sheet_group:contains(Sales)` },
        { content: "Odoo's side menu does not show", trigger: "body:not(:has(.o_app_menu_sidebar))" },
        { content: "open Sales from the sheet", trigger: `${sheet} section:last-child [data-menu-xmlid='sale.sale_menu_root']`, run: "click" },
        {
            content: "Sales is open and the sheet is closed",
            trigger: `body:not(:has(${sheet}))`,
            run() {
                const app = odoo.__WOWL_DEBUG__.root.env.services.menu.getCurrentApp();
                if (app?.xmlid !== "sale.sale_menu_root") {
                    throw new Error(`the app is "${app?.name}", not Sales`);
                }
            },
        },
    ],
});

// At 640 px and less the record pop-up fills the screen, with the labels above the fields (app-records.css:331).
registry.category("web_tour.tours").add("tecbase_phone_popup", {
    steps: () => [
        { content: "a lead of the pipeline", trigger: ".o_kanban_record:contains(Phone Lead)", run: "click" },
        {
            content: "the pop-up fills the screen, labels above their fields",
            trigger: ".o_tecbase_popup .o_form_label:visible",
            async run() {
                // At phone size the pop-up slides in: measure where it stops.
                await Promise.all(document.getAnimations().map((animation) => animation.finished));
                const popup = document.querySelector(".o_tecbase_popup");
                const box = popup.getBoundingClientRect();
                const radius = getComputedStyle(popup).borderTopLeftRadius;
                const off = [box.left, box.top, box.width - innerWidth, box.height - innerHeight].some((d) => Math.abs(d) > 1);
                if (off || radius !== "0px") {
                    throw new Error(`the pop-up is ${box.width}x${box.height} at ${box.left},${box.top} with radius ${radius}, not the ${innerWidth}x${innerHeight} screen`);
                }
                // Run 8a F20: the smart buttons stop where the fields stop, 16 px before the edge (or the scrollbar).
                const smarts = popup.querySelector(".o_tecbase_smarts .oe_stat_button").getBoundingClientRect().right;
                const sheet = popup.querySelector(".o_form_sheet");
                const fields = sheet.getBoundingClientRect().right - parseFloat(getComputedStyle(sheet).paddingRight);
                if (Math.abs(smarts - fields) > 2) {
                    throw new Error(`the smart buttons end at ${smarts} px, the fields at ${fields} of ${innerWidth}`);
                }
                for (const label of popup.querySelectorAll("label.o_form_label[for]")) {
                    const input = popup.querySelector(`[id="${label.htmlFor}"]`);
                    const [l, i] = [label.getBoundingClientRect(), input?.getBoundingClientRect()];
                    // Beside its field, a label's middle is lower than the field's top; above it, higher.
                    if (l?.height && i?.height && (l.top + l.bottom) / 2 > i.top) {
                        throw new Error(`the label "${label.innerText.trim()}" is beside its field, not above it`);
                    }
                }
            },
        },
    ],
});

// Run 8a F31: the menu of the views and the search button have the line icons of the wide screen.
registry.category("web_tour.tours").add("tecbase_phone_line_icons", {
    steps: () => [
        { trigger: ".o_kanban_record:contains(Phone Lead)" },
        { content: "open the menu of the views", trigger: ".o_cp_switch_buttons button", run: "click" },
        {
            content: "no glyph of the icon font",
            trigger: ".o-dropdown--menu .oi[data-icon=reorder]",
            run() {
                const icons = [...document.querySelectorAll(".o-dropdown--menu .oi, .o_control_panel .btn .oi[data-icon=search]")];
                const filled = icons.filter((icon) => getComputedStyle(icon, "::before").fontSize !== "0px").map((icon) => icon.dataset.icon);
                if (icons.length < 4 || filled.length) {
                    throw new Error(`of ${icons.length} icons these are glyphs: ${filled.join(", ")}`);
                }
            },
        },
    ],
});
