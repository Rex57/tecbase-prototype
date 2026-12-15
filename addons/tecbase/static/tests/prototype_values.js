import { inState, rgba } from "@tecbase/../tests/contrast";

// The prototype's values (run 8a, D8): one row for each part and state, with the line of ui-reference/tecbase-crm-ui that
// gives them (measured in a browser: run 7, mini/d18-measured.md). `same` holds in both modes. A row is read on its
// `screen` (tours/prototype_values_tour.js opens them); `probe` is markup put on that screen first; `pseudo` reads a pseudo-element. A value that is not the
// prototype's own has a `note` that says why.
const ADD = ".o_list_button_add"; // a primary button
const CANCEL = ".o_statusbar_buttons .btn-secondary:not(.dropdown-toggle)";
const CLOSE = ".modal .btn-close";
const PRIMARY = { "background-color": "#205ad2", "border-top-color": "#205ad2", color: "#fff", opacity: "1" };
const SECONDARY = {
    light: { "background-color": "#fff", "border-top-color": "#e2e7ee", color: "#13161b" },
    dark: { "background-color": "#172130", "border-top-color": "#2e3d51", color: "#e7edf6" },
};
const SECONDARY_HOVER = {
    light: { ...SECONDARY.light, "background-color": "#f0f3f6" },
    dark: { ...SECONDARY.dark, "background-color": "#202c3d" },
};
const SIZE = {
    height: "38px", "padding-top": "9px", "padding-left": "14px", "font-size": "13px", "font-weight": "500", "line-height": "18px", "border-top-left-radius": "7px",
};
const FOCUS = {
    same: { "outline-style": "solid", "outline-width": "2px", "outline-offset": "3px", "box-shadow": "none" },
    light: { "outline-color": "#3878fd" },
    dark: { "outline-color": "#91b6ff" },
};

export const VALUES = [
    // Secondary first: its background is the widest gap (run 8a T-1).
    { part: "secondary button", screen: "form", selector: CANCEL, ...SECONDARY, source: "styles.css:62, theme.css:368" },
    { part: "secondary button", state: "hover", screen: "form", selector: CANCEL, ...SECONDARY_HOVER, source: "styles.css:63" },
    { part: "secondary button", state: "pressed", screen: "form", selector: CANCEL, ...SECONDARY_HOVER, same: { scale: "0.97" }, source: "styles.css:63, motion.css:42" },
    { part: "secondary button", state: "focus", screen: "form", selector: CANCEL, ...FOCUS, source: "styles.css:37" },
    { part: "secondary button size", screen: "form", selector: CANCEL, same: SIZE, source: "styles.css:62, interface.css:8" },
    { part: "primary button", screen: "list", selector: ADD, same: PRIMARY, source: "styles.css:64" },
    { part: "primary button", state: "hover", screen: "list", selector: ADD, same: { ...PRIMARY, "background-color": "#1a4caf" }, source: "styles.css:65" },
    { part: "primary button", state: "pressed", screen: "list", selector: ADD, same: { ...PRIMARY, "background-color": "#1a4caf", scale: "0.97" }, source: "styles.css:65, motion.css:42" },
    { part: "primary button", state: "focus", screen: "list", selector: ADD, ...FOCUS, source: "styles.css:37" },
    {
        part: "primary button", state: "disabled", screen: "list", selector: ADD, source: "interface.css:22, theme.css",
        same: { opacity: "1" },
        light: { "background-color": "#e9edf3", "border-top-color": "#dce3ec", color: "#67748a" },
        dark: { "background-color": "#202b3b", "border-top-color": "#34445a", color: "#abb8ca" },
        note: "the prototype's own Light text, 4.02:1: WCAG AA leaves out a disabled button",
    },
    { part: "primary button size", screen: "list", selector: ADD, same: SIZE, source: "styles.css:62, interface.css:8" },
    { part: "a dialog's primary button size", screen: "dialog", selector: ".modal-footer .btn-primary", same: SIZE, source: "styles.css:62, interface.css:8" },
    { part: "page", screen: "list", selector: ".o_action_manager > .o_action", light: { "background-color": "#f4f6f9" }, dark: { "background-color": "#172130" }, source: "theme.css:368-369" },
    { part: "page behind a board", screen: "pipeline", selector: ".o_kanban_renderer", light: { "background-color": "#f4f6f9" }, dark: { "background-color": "#172130" }, source: "theme.css:368-369" },
    { part: "line", screen: "list", selector: ".o_list_renderer", light: { "border-top-color": "#e2e7ee" }, dark: { "border-top-color": "#2e3d51" }, source: "theme.css:368, theme.css:9" },
    { part: "link", screen: "form", selector: ".o_field_x2many_list_row_add :is(a, button)", light: { color: "#205ad2" }, dark: { color: "#91b6ff" }, source: "styles.css:26, theme.css:11" },
    { part: "error text", screen: "pipeline", selector: ".o_kanban_record .text-danger", light: { color: "#ac3547" }, dark: { color: "#f396a7" }, source: "interface.css:6, theme.css:18" },
    {
        part: "placeholder", screen: "list", selector: ".o_searchview_input", pseudo: "::placeholder", source: "interface.css:24, theme.css:324",
        same: { opacity: "1" }, light: { color: "#677180" }, dark: { color: "#92a3bb" },
        note: "Light is darker than the prototype's #788393, which is 3.84:1 on white",
    },
    { part: "scrollbar", screen: "list", selector: ".o_content", same: { "scrollbar-width": "thin" }, light: { "scrollbar-color": "#d5dfed rgba(0, 0, 0, 0)" }, dark: { "scrollbar-color": "#40516a rgba(0, 0, 0, 0)" }, source: "styles.css:30, theme.css:326" },
    {
        part: "close X", screen: "dialog", selector: CLOSE, source: "run 7, mini/d18-measured.md (Close X)",
        same: { width: "30px", height: "30px", "border-top-left-radius": "7px", opacity: "1", filter: "none", "background-color": "transparent" },
        light: { color: "#626974" }, dark: { color: "#a5b3c6" },
    },
    { part: "close X", state: "hover", screen: "dialog", selector: CLOSE, light: { color: "#13161b", "background-color": "rgba(19, 22, 27, .04)" }, dark: { color: "#e7edf6", "background-color": "rgba(231, 237, 246, .04)" }, source: "run 7, mini/d18-measured.md (Close X)" },
    { part: "close X", state: "focus", screen: "dialog", selector: CLOSE, ...FOCUS, source: "styles.css:37" },
    { part: "checkbox", screen: "list", selector: "tbody .o_list_record_selector input", same: { width: "15px", height: "15px" }, source: "app-records.css:76" },
    { part: "checkbox", state: "checked", screen: "list", selector: "tbody .o_list_record_selector input", same: { "background-color": "#205ad2", "border-top-color": "#205ad2" }, source: "app-records.css:76, interface.css:28" },
    {
        part: "list cell", screen: "list", selector: ".o_data_row td.o_data_cell[name=partner_id]", source: "erp.css:100",
        same: { "padding-top": "12px", "padding-bottom": "12px", "padding-left": "14px", "padding-right": "14px", "font-size": "13px", "font-weight": "400" },
    },
    {
        part: "list frame", screen: "list", selector: ".o_list_renderer", source: "erp.css:97, theme.css:368-372", same: { "border-top-left-radius": "10px" },
        light: { "box-shadow": "rgba(16, 24, 40, 0.04) 0px 1px 2px 0px, rgba(16, 24, 40, 0.06) 0px 1px 3px 0px" }, dark: { "box-shadow": "none" },
    },
    {
        part: "list head", screen: "list", selector: "thead th[data-name=partner_id]", source: "erp.css:99, theme.css:374",
        same: { "font-size": "12px", "font-weight": "550", "padding-top": "10px", "padding-bottom": "10px", "padding-left": "14px", "padding-right": "14px" },
        light: { "background-color": "#f8fafc", color: "#626974" }, dark: { "background-color": "#101822", color: "#a5b3c6" },
    },
    { part: "list row", state: "hover", screen: "list", selector: ".o_data_row td.o_data_cell[name=partner_id]", light: { "background-color": "#f8fafc" }, dark: { "background-color": "rgba(28, 45, 71, .7)" }, source: "theme.css:375, app-records.css:79" },
    { part: "board column", screen: "pipeline", selector: ".o_kanban_group", same: { width: "272px", "padding-left": "8px", "padding-right": "8px", "border-top-left-radius": "12px" }, source: "app-records.css:100" },
    {
        part: "board card", screen: "pipeline", selector: ".o_kanban_record", source: "app-records.css:116",
        same: { "padding-top": "10px", "padding-left": "11px", "padding-right": "11px", "border-top-left-radius": "10px" }, light: { "border-top-color": "#e2e7ee" }, dark: { "border-top-color": "#2e3d51" },
    },
    { part: "board card's title", screen: "pipeline", selector: ".o_kanban_record .fs-5", same: { "font-size": "13.5px", "font-weight": "700" }, source: "app-records.css:119" },
    { part: "person picture", screen: "pipeline", selector: ".o_kanban_record .o_avatar img", same: { width: "22px", height: "22px", "border-top-left-radius": "50%" }, source: "app-view.css:46" },
    {
        part: "tag without a colour", screen: "lead", selector: ".o_tag.o_tag_color_0", source: "app-view.css:48",
        same: { "padding-top": "1px", "padding-left": "7px", "font-size": "11.5px", "font-weight": "400", "border-top-left-radius": "99px" },
        light: { "background-color": "#f0f3f6", color: "#13161b" }, dark: { "background-color": "#202c3d", color: "#e7edf6" },
    },
    {
        part: "red tag", screen: "lead", selector: ".o_tag.o_tag_color_1", source: "app-view.css:48; its colours are the user's choice (D7)",
        same: { "padding-top": "1px", "padding-left": "7px", "font-size": "11.5px", "border-top-left-radius": "99px", "background-color": "#fedbd5", color: "#6b1f15" },
    },
    {
        // No list of the five apps has a progress bar: Odoo's own markup stands for one.
        part: "progress bar", screen: "form", probe: '<div class="o_progressbar d-flex"><div class="progress"><div class="progress-bar"></div></div></div>', selector: ".o_progressbar .progress",
        same: { width: "70px", height: "6px", "border-top-left-radius": "3px" }, light: { "background-color": "#f0f3f6" }, dark: { "background-color": "#202c3d" }, source: "app-view.css:49",
    },
    {
        part: "menu", screen: "menu", selector: ".o-dropdown--menu", source: "product-navigation.css:28",
        same: { "border-top-left-radius": "10px", "padding-top": "6px", "padding-left": "6px", "box-shadow": "rgba(16, 27, 44, .149) 0px 14px 34px 0px" },
        light: { "border-top-color": "#e2e7ee" }, dark: { "border-top-color": "#2e3d51" },
    },
    {
        part: "menu item", screen: "menu", selector: ".o-dropdown--menu .dropdown-item", source: "product-navigation.css:29",
        same: { height: "36px", "padding-top": "8px", "padding-left": "10px", "font-size": "13px", "border-top-left-radius": "6px" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" },
    },
    {
        part: "menu item", state: "hover", screen: "menu", selector: ".o-dropdown--menu .dropdown-item", source: "product-navigation.css:30",
        light: { "background-color": "#edf2f9", color: "#13161b" }, dark: { "background-color": "#1c2d47", color: "#e7edf6" },
    },
];

/** A value with each colour in it written the same way: "#fff" and "rgb(255, 255, 255)" are one colour. */
const plain = (value) => value.replace(/#[0-9a-f]{3,8}\b|\b(?:rgba?|color|oklch)\([^)]*\)|\btransparent\b/gi, (colour) => rgba(colour).map((n) => Math.round(n * 1000) / 1000).join(","));

/** One line for each value of the rows that differs on the page, and for each part that the page does not show. */
export function valueFailures(rows, mode, root = document) {
    const failures = [];
    for (const { part, state, selector, pseudo, probe, same, [mode]: own } of rows) {
        const name = state ? `${part}, ${state}` : part;
        const place = probe && document.createElement("div");
        if (probe) {
            place.innerHTML = probe;
            root.querySelector(".o_content").append(place);
        }
        const el = [...root.querySelectorAll(selector)].find((found) => found.checkVisibility());
        if (!el) {
            failures.push(`${name}: not on the page (${selector})`);
            continue;
        }
        inState(el, state, () => {
            const style = getComputedStyle(el, pseudo);
            for (const [property, value] of Object.entries({ ...same, ...own })) {
                const shown = style.getPropertyValue(property);
                if (plain(shown) !== plain(value)) {
                    failures.push(`${name}: ${property} is ${shown}, the prototype's is ${value}`);
                }
            }
        });
        place?.remove();
    }
    return failures;
}
