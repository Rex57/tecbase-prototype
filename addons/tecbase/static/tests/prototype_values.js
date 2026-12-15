import { inState, rgba } from "@tecbase/../tests/contrast";

// The prototype's values (run 8a, D8): one row for each part and state, with the line of ui-reference/tecbase-crm-ui that
// gives them (measured in a browser: run 7, mini/d18-measured.md). `same` holds in both modes. A row is read on its
// `screen` (tours/prototype_values_tour.js opens them); `pseudo` reads a pseudo-element. A value that is not the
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
];

/** A value with each colour in it written the same way: "#fff" and "rgb(255, 255, 255)" are one colour. */
const plain = (value) => value.replace(/#[0-9a-f]{3,8}\b|\b(?:rgba?|color|oklch)\([^)]*\)|\btransparent\b/gi, (colour) => rgba(colour).map((n) => Math.round(n * 1000) / 1000).join(","));

/** One line for each value of the rows that differs on the page, and for each part that the page does not show. */
export function valueFailures(rows, mode, root = document) {
    const failures = [];
    for (const { part, state, selector, pseudo, same, [mode]: own } of rows) {
        const name = state ? `${part}, ${state}` : part;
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
    }
    return failures;
}
