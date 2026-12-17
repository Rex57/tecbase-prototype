import { inState, rgba } from "@tecbase/../tests/contrast";

// The prototype's values (run 8a, D8): one row for each part and state, with the line of ui-reference/tecbase-crm-ui that
// gives them (measured in a browser: run 7, mini/d18-measured.md). `same` holds in both modes. A row is read on its
// `screen` (tours/prototype_values_tour.js opens them); `probe` is markup put on that screen first; `pseudo` reads a pseudo-element. A value that is not the
// prototype's own has a `note` that says why.
const ADD = ".o_list_button_add"; // a primary button
const CANCEL = ".o_statusbar_buttons .btn-secondary:not(.dropdown-toggle)";
const CLOSE = ".modal .btn-close";
const JOURNAL = ".o_account_kanban .o_kanban_record:has(.o_tecbase_warn):has(.o_tecbase_late)"; // the sales journal of the test's documents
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

const LOCKED = ".o_inner_group .o_cell_custom .o_field_widget[name=date_order]";
const INPUT = ".o_inner_group [name=email_from] input";
const CHOICE = ".o_inner_group [name=user_id] input";
/** The row for the same record on Odoo's full page and in the Pop-up (the module tecbase_form_dialog). */
const both = (row) => ["lead", "popup"].map((screen) => ({ ...row, part: screen === "popup" ? `${row.part} in the Pop-up` : row.part, screen }));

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
    ...["pipeline", "tills", "operations"].map((screen) => ({ part: `page behind a board (${screen})`, screen, selector: ".o_kanban_renderer", light: { "background-color": "#f4f6f9" }, dark: { "background-color": "#172130" }, source: "theme.css:368-369" })),
    { part: "line", screen: "list", selector: ".o_list_renderer", light: { "border-top-color": "#e2e7ee" }, dark: { "border-top-color": "#2e3d51" }, source: "theme.css:368, theme.css:9" },
    { part: "link", screen: "form", selector: ".o_field_x2many_list_row_add :is(a, button)", light: { color: "#205ad2" }, dark: { color: "#91b6ff" }, source: "styles.css:26, theme.css:11" },
    // Run 8b D6: "+ Add a line" of the set-up lists (app-records.js:198), measured in a browser at 1440 (run 8b T-7).
    {
        part: "Add a line", screen: "addLine", selector: ".o_tecbase_add_line .btn-link", source: "app-records.css:7, styles.css:26, theme.css:11",
        same: { "font-size": "13px", "font-weight": "400", "line-height": "19.5px", "column-gap": "5px" }, light: { color: "#205ad2" }, dark: { color: "#91b6ff" },
    },
    { part: "Add a line's icon", screen: "addLine", selector: ".o_tecbase_add_line svg", same: { width: "15px", height: "15px", "stroke-width": "1.65px" }, source: "app-records.css:4, styles.css:43" },
    { part: "Add a line's row", screen: "addLine", selector: ".o_tecbase_add_line td:last-child", same: { "padding-top": "8px", "padding-left": "14px", height: "39.25px" }, source: "app-records.css:88" },
    // Run 8b D9: a document's Effect (erp-modules.js:44: a small in its cell), here a quotation's "No stock or money effect".
    { part: "Effect text", screen: "list", selector: ".o_data_row td[name=tecbase_effect]", same: { "font-size": "11.5px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "erp.css:102" },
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
    { part: "record's name in a list", screen: "list", selector: ".o_data_row td.o_data_cell[name=name] :is(span, div), .o_data_row td.o_data_cell[name=name]", same: { "font-weight": "700" }, source: "app-view.js (strong)" },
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
    // Run 8a T-3: the record, its chatter and the dialogs. both(): on Odoo's full page and in the Pop-up.
    {
        part: "Pop-up", screen: "popup", selector: ".o_tecbase_popup", source: "app-records.css:189",
        same: { "border-top-left-radius": "16px", width: "1320px", height: "846px" }, light: { "background-color": "#fafbfc" }, dark: { "background-color": "#101822" },
    },
    { part: "the page behind the Pop-up", screen: "popup", selector: ".modal", same: { "background-color": "rgba(15, 23, 42, .4)" }, source: "app-records.css:190" },
    {
        part: "Pop-up's top bar", screen: "popup", selector: ".o_tecbase_popup .modal-header", source: "app-records.css:192",
        same: { height: "51px", "padding-top": "10px", "padding-left": "14px" }, light: { "background-color": "#fff", "border-bottom-color": "#e2e7ee" }, dark: { "background-color": "#172130", "border-bottom-color": "#2e3d51" },
    },
    { part: "Pop-up's title", screen: "popup", selector: ".o_tecbase_popup .modal-title", same: { "font-size": "14px", "font-weight": "700" }, source: "app-records.css:193" },
    ...both({
        part: "sheet", selector: ".o_form_sheet", source: "app-records.css:207",
        same: { "border-top-left-radius": "12px", "border-top-width": "1px", "padding-top": "22px", "padding-left": "26px", "padding-bottom": "26px", "max-width": "1040px" },
        light: { "background-color": "#fff", "border-top-color": "#e2e7ee" }, dark: { "background-color": "#172130", "border-top-color": "#2e3d51" },
    }),
    ...both({ part: "record's title", selector: ".o_form_sheet h1 .o_input", same: { "font-size": "24px", "font-weight": "600", "letter-spacing": "-0.3px" }, source: "app-records.css:220" }),
    ...both({ part: "label", selector: ".o_inner_group .o_form_label", same: { "font-size": "13px", "font-weight": "500" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "app-records.css:229" }),
    ...both({ part: "label column", selector: ".o_inner_group .o_wrap_label", same: { width: "150px" }, source: "app-records.css:228" }),
    ...both({
        part: "input", selector: INPUT, source: "app-records.css:231",
        same: { height: "32px", "padding-left": "8px", "font-size": "13.5px", "font-weight": "400", "border-top-left-radius": "6px", "border-bottom-left-radius": "0px", "border-top-color": "transparent" },
        light: { "border-bottom-color": "#e2e7ee" }, dark: { "border-bottom-color": "#2e3d51" },
    }),
    // A locked field: its text starts where an input's does, 9 px with the input's border, on the line of its label.
    ...["order", "orderPopup"].map((screen) => ({ part: `locked field (${screen})`, screen, selector: LOCKED, same: { "padding-top": "5px", "padding-left": "9px" }, source: "app-records.css:228-231" })),
    {
        part: "hint of a note", screen: "lead", selector: ".o_notebook .o-we-hint", pseudo: "::after", source: "interface.css:24, theme.css:324", same: { opacity: "1" }, light: { color: "#677180" }, dark: { color: "#92a3bb" },
        note: "the placeholder's colour",
    },
    ...["h2 > span", "#probability > span"].map((selector) => ({ part: `word between a lead's revenues (${selector})`, screen: "lead", selector: `.o_form_sheet ${selector}`, same: { "font-size": "13.5px", "font-weight": "400" }, source: "app-records.css:231" })),
    { part: "input", state: "hover", screen: "lead", selector: INPUT, light: { "border-bottom-color": "#626974" }, dark: { "border-bottom-color": "#a5b3c6" }, source: "app-records.css:232" },
    { part: "input", state: "typing", screen: "lead", selector: INPUT, same: { "border-top-color": "#205ad2", "border-bottom-color": "#205ad2", "border-bottom-left-radius": "6px" }, source: "app-records.css:233" },
    ...both({
        part: "choice field", selector: CHOICE, source: "dropdowns.css, run 7 mini/d18-measured.md (Select)",
        same: { height: "36px", "padding-left": "11px", "border-top-left-radius": "7px", "border-bottom-left-radius": "7px" },
        light: { "background-color": "#fff", "border-top-color": "#d5deea", "border-bottom-color": "#d5deea" }, dark: { "background-color": "#172130", "border-top-color": "#3a4b63", "border-bottom-color": "#3a4b63" },
    }),
    { part: "choice field", state: "hover", screen: "lead", selector: CHOICE, light: { "border-top-color": "#9cb3d2" }, dark: { "border-top-color": "#34445a" }, source: "run 7 mini/d18-measured.md (Select)" },
    {
        part: "group heading", screen: "form", probe: '<div class="o_horizontal_separator mb-3 text-uppercase fw-bolder small mt-4">Delivery</div>', selector: ".o_horizontal_separator", source: "app-records.css:226",
        same: { "font-size": "12px", "font-weight": "600", "letter-spacing": "0.48px", "margin-top": "10px", "margin-bottom": "4px", "padding-bottom": "4px", "box-shadow": "none", "border-bottom-width": "1px" },
        light: { color: "#626974" }, dark: { color: "#a5b3c6" },
    },
    { part: "status bar", screen: "form", selector: ".o_statusbar_status", same: { height: "32px", "border-top-left-radius": "8px" }, light: { "border-top-color": "#e2e7ee" }, dark: { "border-top-color": "#2e3d51" }, source: "app-records.css:202" },
    {
        part: "status bar's current step", screen: "form", selector: ".o_statusbar_status .o_arrow_button_current", source: "app-records.css:206", same: { "font-size": "12.5px", "font-weight": "600", height: "30px", "clip-path": "none" },
        light: { "background-color": "#edf2f9", color: "#205ad2" }, dark: { "background-color": "#1c2d47", color: "#91b6ff" },
    },
    {
        part: "status bar's step", state: "hover", screen: "lead", selector: ".o_statusbar_status .o_arrow_button:not(.o_arrow_button_current, :disabled)", source: "app-records.css:205",
        light: { "background-color": "rgba(19, 22, 27, .04)", color: "#13161b" }, dark: { "background-color": "rgba(231, 237, 246, .04)", color: "#e7edf6" },
    },
    {
        part: "chosen tab", screen: "form", selector: ".o_notebook_headers .nav-link.active", same: { height: "36px", "padding-left": "14px", "font-size": "13px", "font-weight": "600", "border-top-left-radius": "8px" }, source: "app-records.css:238-239",
        light: { color: "#13161b", "border-top-color": "#e2e7ee" }, dark: { color: "#e7edf6", "border-top-color": "#2e3d51" },
    },
    { part: "tab", state: "hover", screen: "form", selector: ".o_notebook_headers .nav-link:not(.active)", same: { "font-weight": "400", "border-top-color": "transparent" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-records.css:238" },
    {
        part: "smart button", screen: "popup", selector: ".oe_stat_button", source: "app-records.css:213",
        same: { height: "48px", "min-width": "128px", "padding-left": "14px", "border-top-width": "0px", "border-top-left-radius": "0px", "font-size": "14px", "font-weight": "400" },
    },
    { part: "smart button", state: "hover", screen: "popup", selector: ".oe_stat_button", light: { "background-color": "rgba(19, 22, 27, .04)" }, dark: { "background-color": "rgba(231, 237, 246, .04)" }, source: "app-records.css:214" },
    ...both({ part: "smart button's number", selector: ".oe_stat_button .o_stat_value", same: { "font-size": "13.5px" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "app-records.css:217" }),
    ...both({ part: "smart button's name", selector: ".oe_stat_button .o_stat_text", same: { "font-size": "12px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-records.css:216" }),
    {
        part: "ribbon", screen: "form", probe: '<div class="ribbon ribbon-top-right"><span class="text-bg-success">Paid</span></div>', selector: ".ribbon span", source: "app-records.css:208",
        same: { "font-size": "11.5px", "font-weight": "700", "letter-spacing": "0.69px", "box-shadow": "none", "text-shadow": "none", "background-color": "#067647" },
        note: "Dark keeps Light's green: white on the prototype's #6ce9a6 is 1.5:1",
    },
    {
        part: "head of the lines", screen: "form", selector: ".o_field_x2many_list thead th.o_list_number_th:not(.o_handle_cell)", source: "app-records.css:243",
        same: { "font-size": "13px", "font-weight": "500", "padding-top": "7px", "padding-left": "8px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" },
    },
    { part: "line", screen: "form", selector: ".o_field_x2many_list .o_data_row td.o_list_number:not(.o_handle_cell)", same: { "font-size": "13px", "padding-top": "4px", "padding-left": "8px" }, source: "app-records.css:244" },
    { part: "total", screen: "form", selector: ".oe_subtotal_footer_separator", same: { "font-size": "16px", "font-weight": "700", "padding-top": "6px" }, source: "app-records.css:261" },
    ...both({
        part: "chatter", selector: ".o-mail-Form-chatter.o-aside", source: "app-records.css:268", same: { width: "380px", "padding-top": "14px", "padding-left": "16px", "border-left-width": "1px" },
        light: { "background-color": "#fff", "border-left-color": "#e2e7ee" }, dark: { "background-color": "#172130", "border-left-color": "#2e3d51" },
    }),
    ...both({ part: "chatter button", selector: ".o-mail-Chatter-sendMessage", ...SECONDARY, same: { height: "36px", "font-size": "12.5px", "font-weight": "500", "border-top-left-radius": "7px" }, source: "app-records.css:270, interface.css:8" }),
    { part: "chatter button's room", screen: "lead", selector: ".o-mail-Chatter-sendMessage", same: { "padding-left": "7px" }, source: "run 4 D19", note: "the prototype's is 14 px, and its icons go to a second row; here Followers stays on the row of the buttons" },
    {
        part: "composer", screen: "composer", selector: ".o-mail-Composer", source: "app-records.css:272", same: { "border-top-left-radius": "10px", "padding-top": "10px", "padding-left": "10px" },
        light: { "background-color": "#fafbfc", "border-top-color": "#e2e7ee" }, dark: { "background-color": "#101822", "border-top-color": "#2e3d51" },
    },
    { part: "composer's text", screen: "composer", selector: ".o-mail-Composer-input", same: { "min-height": "70px", "padding-left": "8px", "font-size": "13px" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "app-records.css:273" },
    { part: "composer's text box", screen: "composer", selector: ".o-mail-Composer-inputContainer", same: { "border-top-left-radius": "7px" }, light: { "background-color": "#fff" }, dark: { "background-color": "#172130" }, source: "app-records.css:273" },
    { part: "message's picture", screen: "lead", selector: ".o-mail-Message-avatar", same: { width: "22px", height: "22px", "border-top-left-radius": "50%" }, source: "app-view.css:46" },
    { part: "message's author", screen: "lead", selector: ".o-mail-Message-author strong", same: { "font-size": "13px", "font-weight": "700" }, source: "app-records.css:290" },
    { part: "message's time", screen: "lead", selector: ".o-mail-Message-date", same: { "font-size": "11.5px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-records.css:293" },
    {
        part: "note", screen: "lead", selector: ".o-mail-Message-body.o-note", source: "app-records.css:294", same: { "padding-top": "6px", "padding-left": "9px", "border-top-left-radius": "8px", "font-size": "13px" },
        light: { "background-color": "rgba(19, 22, 27, .04)" }, dark: { "background-color": "rgba(231, 237, 246, .04)" },
    },
    { part: "day of the messages", screen: "lead", selector: ".o-mail-DateSection > span", same: { "font-size": "11.5px", "font-weight": "400" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-records.css:288" },
    { part: "dialog", screen: "dialog", selector: ".modal-content", same: { "border-top-left-radius": "14px" }, light: { "background-color": "#fff" }, dark: { "background-color": "#172130" }, source: "app-records.css:304" },
    { part: "the page behind a dialog", screen: "dialog", selector: ".modal", same: { "background-color": "rgba(15, 23, 42, .4)" }, source: "app-records.css:305" },
    { part: "dialog's head", screen: "dialog", selector: ".modal-header", same: { "padding-top": "14px", "padding-left": "18px", "border-bottom-width": "1px" }, light: { "border-bottom-color": "#e2e7ee" }, dark: { "border-bottom-color": "#2e3d51" }, source: "app-records.css:307" },
    { part: "dialog's title", screen: "dialog", selector: ".modal-title", same: { "font-size": "16px", "font-weight": "600", "letter-spacing": "-0.3px" }, source: "app-records.css:308" },
    { part: "dialog's body", screen: "dialog", selector: ".modal-body", same: { "padding-top": "16px", "padding-left": "18px" }, source: "app-records.css:310" },
    { part: "dialog's foot", screen: "dialog", selector: ".modal-footer", same: { "padding-top": "12px", "padding-left": "18px", "border-top-width": "1px" }, light: { "border-top-color": "#e2e7ee" }, dark: { "border-top-color": "#2e3d51" }, source: "app-records.css:311" },
    // Run 8a T-5: the title bar and the list bar.
    {
        part: "title bar", screen: "list", selector: ".o_tecbase_title_bar", source: "styles.css:518", same: { height: "54px", "padding-left": "28px", "padding-right": "28px", "border-bottom-width": "1px" },
        light: { "background-color": "#fff", "border-bottom-color": "#e2e7ee" }, dark: { "background-color": "#172130", "border-bottom-color": "#2e3d51" },
    },
    { part: "title bar's app", screen: "list", selector: ".o_tecbase_title_app a", same: { "font-size": "12px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "product-navigation.css:39" },
    { part: "title bar's page", screen: "list", selector: ".o_tecbase_title_page h1", same: { "font-size": "17.5px", "font-weight": "600", "letter-spacing": "-0.35px" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "styles.css:519" },
    {
        part: "title bar's company", screen: "list", selector: ".o_tecbase_title_company", source: "styles.css:520", same: { "font-size": "12px", "padding-left": "18px", "border-left-width": "1px" },
        light: { color: "#626974", "border-left-color": "#e2e7ee" }, dark: { color: "#a5b3c6", "border-left-color": "#2e3d51" },
    },
    { part: "list bar", screen: "list", selector: ".o_control_panel", same: { "padding-top": "20px", "padding-left": "28px", "padding-bottom": "16px", "border-bottom-width": "0px" }, light: { "background-color": "#f4f6f9" }, dark: { "background-color": "#172130" }, source: "app-records.css:17, styles.css (.page)" },
    { part: "list bar's page name", screen: "list", selector: ".o_control_panel .o_last_breadcrumb_item", same: { "font-size": "15px", "font-weight": "700" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "app-records.css:21" },
    ...[["list bar's gear", ".o_cp_action_menus .btn"], ["page counter's arrow", ".o_pager_next"]].flatMap(([part, selector]) => [
        { part, screen: "list", selector, same: { width: "30px", height: "30px", "border-top-left-radius": "7px", "border-top-width": "0px", "background-color": "transparent" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-records.css (.or-icon)" },
    ]),
    { part: "page counter", screen: "list", selector: ".o_pager_counter", same: { "font-size": "12.5px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-records.css:37" },
    { part: "search box", state: "typing", screen: "list", selector: ".o_cp_searchview", same: { height: "38px", "border-top-left-radius": "9px", "border-top-color": "#205ad2" }, light: { "background-color": "#fff" }, dark: { "background-color": "#172130" }, source: "app-records.css:24-25", note: "Odoo puts the cursor in the search when a list opens" },
    { part: "filter in the search box", screen: "pipeline", selector: ".o_searchview_facet", same: { height: "24px", "border-top-left-radius": "6px", "font-size": "12.5px", "background-color": "rgba(32, 90, 210, .1)" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "app-records.css:29" },
    { part: "chosen view button", screen: "list", selector: ".o_switch_view.active", same: { width: "32px", height: "28px", "border-top-left-radius": "7px" }, light: { "background-color": "#edf2f9", color: "#205ad2" }, dark: { "background-color": "#1c2d47", color: "#91b6ff" }, source: "app-records.css:38-41" },
    {
        part: "search menu", screen: "search", selector: ".o_search_bar_menu", source: "app-records.css:43", same: { width: "720px", "border-top-left-radius": "12px", "padding-top": "6px", "box-shadow": "rgba(15, 23, 42, .16) 0px 12px 32px 0px" },
        light: { "background-color": "#fff", "border-top-color": "#e2e7ee" }, dark: { "background-color": "#172130", "border-top-color": "#2e3d51" },
    },
    { part: "search menu's heading", screen: "search", selector: ".o_search_bar_menu .o_dropdown_title", same: { "font-size": "12px", "font-weight": "600", "letter-spacing": "0.48px", "text-transform": "uppercase" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-records.css:48" },
    { part: "search menu's item", screen: "search", selector: ".o_search_bar_menu .o_menu_item", same: { "font-size": "13px", "border-top-left-radius": "6px" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "app-records.css:51" },
    // Run 8a T-6: the top bar; its colours are the same in both modes.
    { part: "top bar's app", screen: "list", selector: ".o_menu_brand", same: { height: "36px", "padding-left": "6px", "padding-right": "10px", "border-top-left-radius": "8px", "font-size": "14.5px", "font-weight": "600", "letter-spacing": "-0.1px", color: "#fff" }, source: "product-navigation.css:75" },
    { part: "top bar's menu", screen: "list", selector: ".o_menu_sections .dropdown-toggle:not(.o_tecbase_current)", same: { height: "36px", "padding-left": "7px", "border-top-left-radius": "6px", "font-size": "13px", color: "#b8c5d8" }, source: "product-navigation.css:18" },
    { part: "top bar's menu", state: "hover", screen: "list", selector: ".o_menu_sections .dropdown-toggle:not(.o_tecbase_current)", same: { "background-color": "rgba(255, 255, 255, .08)", color: "#fff" }, source: "product-navigation.css:19" },
    { part: "top bar's menu arrow", screen: "list", selector: ".o_menu_sections .o-dropdown-caret", pseudo: "::after", same: { width: "14px", height: "14px", opacity: "0.75" }, source: "product-navigation.css:20" },
    ...["o_tecbase_appearance_button", "o_tecbase_search_button", "dropdown-toggle:has(> [data-icon=forum])", "dropdown-toggle:has(> [data-icon=schedule])"].flatMap((tool) => [
        { part: `top bar's ${tool}`, screen: "list", selector: `.o_menu_systray .${tool}`, same: { width: "36px", height: "36px", "border-top-left-radius": "6px", color: "#b8c5d8" }, source: "navigation-tools.css:3" },
        { part: `top bar's ${tool}`, state: "hover", screen: "list", selector: `.o_menu_systray .${tool}`, same: { "background-color": "rgba(255, 255, 255, .08)", color: "#fff" }, source: "navigation-tools.css:4" },
        { part: `icon of the top bar's ${tool}`, screen: "list", selector: `.o_menu_systray .${tool} > .oi`, pseudo: "::before", same: { width: "19px", height: "19px" }, source: "navigation-tools.css:5" },
    ]),
    { part: "top bar's person picture", screen: "list", selector: ".o_user_menu .o-mail-DiscussAvatar", same: { width: "30px", height: "30px" }, source: "account.css:6" },
    // Run 8a T-7: the figure cards.
    {
        part: "figure card", screen: "pipeline", selector: ".o_tecbase_figure", source: "erp.css:26, theme.css:372",
        same: { "padding-top": "14px", "padding-left": "16px", "border-top-left-radius": "10px", "border-top-width": "1px", "row-gap": "3px" },
        light: { "background-color": "#fff", "border-top-color": "#e2e7ee", "box-shadow": "rgba(16, 24, 40, 0.04) 0px 1px 2px 0px, rgba(16, 24, 40, 0.06) 0px 1px 3px 0px" },
        dark: { "background-color": "#172130", "border-top-color": "#2e3d51", "box-shadow": "none" },
    },
    { part: "list bar under the figure cards", screen: "pipeline", selector: ".o_tecbase_figures + .o_control_panel", same: { "padding-top": "16px" }, source: "app-records.css:17" },
    { part: "figure card's label", screen: "pipeline", selector: ".o_tecbase_figure > span", same: { "font-size": "12px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "erp.css:28" },
    { part: "figure", screen: "pipeline", selector: ".o_tecbase_figure > strong", same: { "font-size": "24px", "font-weight": "600", "letter-spacing": "-0.5px" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "erp.css:29" },
    { part: "figure in red", screen: "pipeline", selector: ".o_tecbase_figure [data-tone=bad]", light: { color: "#ac3547" }, dark: { color: "#f396a7" }, source: "app-view.css:5" },
    { part: "figure card's note", screen: "pipeline", selector: ".o_tecbase_figure > small", same: { "font-size": "11.5px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "erp.css:30" },
    // Run 8b T-1: the Dashboard view's panels (erp.css .erp-panel, app-view.css .av-panel, .av-bars, .av-columns), on Sales / Reporting / Sales.
    {
        part: "dashboard panel", screen: "salesDashboard", selector: ".o_tecbase_panel", source: "erp.css:15, theme.css:372",
        same: { "padding-top": "16px", "padding-left": "16px", "border-top-left-radius": "10px", "border-top-width": "1px" },
        light: { "background-color": "#fff", "border-top-color": "#e2e7ee", "box-shadow": "rgba(16, 24, 40, 0.04) 0px 1px 2px 0px, rgba(16, 24, 40, 0.06) 0px 1px 3px 0px" },
        dark: { "background-color": "#172130", "border-top-color": "#2e3d51", "box-shadow": "none" },
    },
    { part: "dashboard panel's title", screen: "salesDashboard", selector: ".o_tecbase_panel h2", same: { "font-size": "14px", "font-weight": "600", "margin-bottom": "12px" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "app-view.css:78, erp.css:6, :16" },
    { part: "dashboard panels", screen: "salesDashboard", selector: ".o_tecbase_panels", same: { "row-gap": "14px", "column-gap": "14px" }, source: "app-view.css:76" },
    { part: "row of a bars panel", screen: "salesDashboard", selector: ".o_tecbase_bars li", same: { "font-size": "12.5px", "column-gap": "10px" }, source: "app-view.css:81" },
    // Run 8b T-11: an item below its reorder level on the stock page's Items (erp-modules.js:58-59: tr.is-low, small.erp-warn).
    {
        part: "note Below reorder level", screen: "salesDashboard", probe: '<div class="o_tecbase_panel"><table class="o_tecbase_mini"><tbody><tr class="o_tecbase_low"><td>Bolt</td><td>7<small>Below reorder level</small></td></tr></tbody></table></div>', selector: ".o_tecbase_low small",
        same: { display: "block", "font-size": "11.5px" }, light: { color: "#b54708" }, dark: { color: "#fdb022" }, source: "erp.css:102, :190, theme.css:20",
    },
    {
        part: "mark of a row below its reorder level", screen: "salesDashboard", probe: '<div class="o_tecbase_panel"><table class="o_tecbase_mini"><tbody><tr class="o_tecbase_low"><td>Bolt</td><td>7<small>Below reorder level</small></td></tr></tbody></table></div>', selector: ".o_tecbase_low td:first-child",
        light: { "box-shadow": "#b54708 3px 0px 0px 0px inset" }, dark: { "box-shadow": "#fdb022 3px 0px 0px 0px inset" }, source: "erp.css:189, theme.css:20",
    },
    // Run 8b fix round 3 (F22): the stock page's Movements (erp-modules.js:60: td.erp-in, td.erp-out) and Items (erp-modules.js:58: .erp-link, small).
    ...[["in", "+5", "#067647", "#6ce9a6", "--status-ready"], ["out", "-2", "#ac3547", "#f396a7", "--field-error"]].map(([tone, text, light, dark, variable]) => ({
        part: `quantity ${tone === "in" ? "into" : "out of"} stock`, screen: "salesDashboard", probe: `<div class="o_tecbase_panel"><table class="o_tecbase_mini"><tbody><tr><td class="o_tecbase_${tone}">${text}</td></tr></tbody></table></div>`,
        selector: `.o_tecbase_mini .o_tecbase_${tone}`, same: { "font-weight": "600" }, light: { color: light }, dark: { color: dark }, source: `erp.css (.erp-${tone}), interface.css:6, theme.css:18-19 (${variable})`,
    })),
    {
        part: "item's name", screen: "salesDashboard", probe: '<div class="o_tecbase_panel"><table class="o_tecbase_mini"><tbody><tr><td><button class="btn btn-link o_tecbase_record">Bolt</button><small class="o_tecbase_code">PB</small></td></tr></tbody></table></div>',
        selector: ".o_tecbase_mini .o_tecbase_record", same: { "font-weight": "550", "text-decoration-line": "underline", "text-underline-offset": "2px" }, light: { color: "#205ad2" }, dark: { color: "#91b6ff" }, source: "erp.css (.erp-link), theme.css:11",
    },
    { part: "location card's type and address", screen: "salesDashboard", probe: '<div class="o_tecbase_panel"><h2>WH/Stock</h2><p class="o_tecbase_panel_meta">Internal · Shah Alam</p></div>', selector: ".o_tecbase_panel_meta", same: { "font-size": "12.5px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "erp.css (.erp-meta)" },
    { part: "track of a bar", screen: "salesDashboard", selector: ".o_tecbase_bars i", same: { height: "8px", "border-top-left-radius": "4px" }, light: { "background-color": "#f0f3f6" }, dark: { "background-color": "#202c3d" }, source: "app-view.css:83, styles.css:19, theme.css:7" },
    { part: "bar (the Sales colour)", screen: "salesDashboard", selector: ".o_tecbase_bars b", same: { height: "8px", "border-top-left-radius": "4px", "background-color": "#2f6bf0" }, source: "app-view.css:84, workspace-context.js (sales)" },
    { part: "value of a bar", screen: "salesDashboard", selector: ".o_tecbase_bars em", same: { "font-weight": "600", "font-style": "normal" }, source: "app-view.css:85" },
    { part: "columns", screen: "salesDashboard", selector: ".o_tecbase_columns", same: { height: "170px", "padding-top": "22px" }, source: "app-view.css:86" },
    { part: "column (the Sales colour)", screen: "salesDashboard", selector: ".o_tecbase_column b", same: { width: "34px", "border-top-left-radius": "4px", "border-bottom-left-radius": "0px", "background-color": "#2f6bf0" }, source: "app-view.css:88, workspace-context.js (sales)" },
    { part: "month under a column", screen: "salesDashboard", selector: ".o_tecbase_column span", same: { "font-size": "11px", "margin-top": "6px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-view.css:89" },
    { part: "number of selected rows", screen: "selected", selector: ".o_selection_box .list-group-item", same: { "font-size": "13px", "background-color": "transparent" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "app-records.css:22" },
    // Run 8a, fix round 1: what the first review found beside the prototype.
    // Run 8 T-4: the To do strip of the Invoicing Dashboard.
    {
        part: "To do strip", screen: "dashboard", selector: ".o_tecbase_todo", source: "app-overview.css (.ov-todo)",
        same: { "margin-top": "32px", "padding-top": "12px", "padding-left": "16px", "border-top-width": "1px", "border-top-left-radius": "12px", "box-shadow": "none", "font-size": "13px" },
        light: { "background-color": "#fff", "border-top-color": "#e2e7ee", color: "#13161b" }, dark: { "background-color": "#172130", "border-top-color": "#2e3d51", color: "#e7edf6" },
    },
    { part: "To do strip's heading", screen: "dashboard", selector: ".o_tecbase_todo h2", same: { "font-size": "13px", "font-weight": "650", "margin-bottom": "6px" }, source: "app-overview.css (.ov-todo h2)" },
    { part: "To do line", screen: "dashboard", selector: ".o_tecbase_todo li + li", same: { height: "53px", "padding-top": "7px", "border-top-width": "1px" }, light: { "border-top-color": "rgba(226, 231, 238, .7)" }, dark: { "border-top-color": "rgba(46, 61, 81, .7)" }, source: "app-overview.css (.ov-todo li)" },
    { part: "To do line's text", screen: "dashboard", selector: ".o_tecbase_todo strong", same: { "font-size": "13px", "font-weight": "700" }, source: "app-overview.css (.ov-todo li>span)" },
    { part: "To do line's note", screen: "dashboard", selector: ".o_tecbase_todo small", same: { "font-size": "10.8333px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-overview.css (.ov-todo li small)" },
    { part: "To do line's icon", screen: "dashboard", selector: ".o_tecbase_todo .oi", pseudo: "::before", same: { width: "15px", height: "15px", "font-size": "0px" }, source: "app-overview.css (.ov-todo .icon)" },
    { part: "To do line's button", screen: "dashboard", selector: ".o_tecbase_todo .btn", same: SIZE, ...SECONDARY, source: "styles.css:62" },
    // Run 8 T-9: the Contacts page.
    { part: "number of contacts", screen: "contacts", selector: ".o_tecbase_contact_count", same: { "font-size": "12px", "padding-left": "12px", "border-left-width": "1px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "contacts.css (.ct-total)" },
    { part: "Import", screen: "contacts", selector: ".o_tecbase_import", same: SIZE, ...SECONDARY, source: "styles.css:62" },
    { part: "Add contact", screen: "contacts", selector: ".o_tecbase_title_actions .btn-primary", same: { ...SIZE, ...PRIMARY }, source: "styles.css:64" },
    { part: "Segment", screen: "contacts", selector: ".o_tecbase_segments", same: { "font-size": "12px", "padding-bottom": "12px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "contacts.css (.ct-segmentbar)" },
    { part: "Advanced filters", screen: "contacts", selector: ".o_tecbase_advanced", same: { "font-size": "12px", "padding-top": "12px", "border-top-width": "1px" }, source: "contacts.css (.ct-filter-details)" },
    { part: "contact's picture", screen: "contacts", selector: ".o_tecbase_contact img", same: { width: "36px", height: "36px", "border-top-left-radius": "10px" }, source: "contacts-demo.css (.cd-avatar)" },
    { part: "View profile", screen: "contacts", selector: ".o_tecbase_contact small", same: { "font-size": "11.5px", "margin-top": "4px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "contacts-demo.css (.cd-contact-button small)" },
    // Run 8 T-10: the account pages.
    { part: "account side", screen: "profile", selector: ".o_tecbase_account_side", same: { width: "256px", "padding-top": "18px", "padding-left": "12px" }, light: { "background-color": "#fff", "border-right-color": "#e2e7ee" }, dark: { "background-color": "#172130", "border-right-color": "#2e3d51" }, source: "account-settings.css (.acct-nav), theme.css:371" },
    { part: "account side's heading", screen: "profile", selector: ".o_tecbase_account_side h2", same: { "font-size": "11px", "font-weight": "600", "letter-spacing": "0.5px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "account-settings.css (.acct-nav h2)" },
    { part: "account link", screen: "profile", selector: ".o_tecbase_account_side nav button:not([aria-current])", same: { "font-size": "13px", "min-height": "34px", "padding-left": "10px", "border-top-left-radius": "8px" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "account-settings.css (.acct-nav a)" },
    { part: "open account link", screen: "profile", selector: ".o_tecbase_account_side [aria-current]", same: { "font-weight": "600" }, light: { color: "#205ad2", "background-color": "#edf2f9" }, dark: { color: "#91b6ff", "background-color": "#1c2d47" }, source: "account-settings.css (.acct-nav a[aria-current])" },
    // Run 8b T-14: the Overview's cards (account-settings.css, settings-workspace.html).
    { part: "account card", screen: "overview", selector: ".o_tecbase_account_card", same: { "padding-top": "20px", "padding-left": "20px", "border-top-left-radius": "14px", "border-top-width": "1px" }, light: { "background-color": "#fff", "border-top-color": "#e2e7ee" }, dark: { "background-color": "#172130", "border-top-color": "#2e3d51" }, source: "account-settings.css (.acct-card), theme.css:371" },
    { part: "account card's icon", screen: "overview", selector: ".o_tecbase_account_card header .oi", same: { width: "38px", height: "38px", "border-top-left-radius": "10px" }, light: { color: "#205ad2", "background-color": "#edf2f9" }, dark: { color: "#91b6ff", "background-color": "#1c2d47" }, source: "account-settings.css (.acct-card>header>.icon)" },
    { part: "account card's title", screen: "overview", selector: ".o_tecbase_account_card h2", same: { "font-size": "15px", "font-weight": "650" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "account-settings.css (.acct-card h2)" },
    { part: "account card's help", screen: "overview", selector: ".o_tecbase_account_card header p", same: { "font-size": "12.5px", "margin-top": "3px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "account-settings.css (.acct-card header p)" },
    { part: "account card's row", screen: "overview", selector: ".o_tecbase_account_card dl > div", same: { "font-size": "13px", "padding-top": "9px", "border-top-width": "1px" }, light: { "border-top-color": "#e2e7ee" }, dark: { "border-top-color": "#2e3d51" }, source: "account-settings.css (.acct-card dl>div)" },
    { part: "account card's label", screen: "overview", selector: ".o_tecbase_account_card dt", light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "account-settings.css (.acct-card dt)" },
    { part: "account card's value", screen: "overview", selector: ".o_tecbase_account_card dd", same: { "font-weight": "550" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "account-settings.css (.acct-card dd)" },
    { part: "account card's link", screen: "overview", selector: ".o_tecbase_go", same: { "font-size": "13px", "font-weight": "550" }, light: { color: "#205ad2" }, dark: { color: "#91b6ff" }, source: "account-settings.css (.acct-go)" },
    // Run 8b fix round 3 (F25): the Overview's hero.
    { part: "account hero", screen: "overview", selector: ".o_tecbase_account_hero", same: { "padding-bottom": "22px", "border-bottom-width": "1px", "column-gap": "16px" }, light: { "border-bottom-color": "#e2e7ee" }, dark: { "border-bottom-color": "#2e3d51" }, source: "account-settings.css (.acct-hero)" },
    { part: "account hero's picture", screen: "overview", selector: ".o_tecbase_account_hero img", same: { width: "56px", height: "56px", "border-top-left-radius": "50%" }, source: "account-settings.css (.acct-avatar.is-big)" },
    { part: "account hero's name", screen: "overview", selector: ".o_tecbase_account_hero h2", same: { "font-size": "20px", "font-weight": "650", "letter-spacing": "-0.3px" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "account-settings.css (.acct-hero h2)" },
    { part: "account hero's line", screen: "overview", selector: ".o_tecbase_account_hero p", same: { "font-size": "13px", "margin-top": "3px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "account-settings.css (.acct-hero p)" },
    { part: "Edit profile", screen: "overview", selector: ".o_tecbase_account_hero .btn", same: SIZE, ...SECONDARY, source: "account-settings.css (.acct-hero .btn), styles.css:62" },
    { part: "installed app", screen: "overview", selector: ".o_tecbase_account_apps img", same: { width: "30px", height: "30px", "border-top-left-radius": "8px" }, source: "account-settings.css (.acct-apps i)" },
    { part: "profile picture", screen: "profile", selector: ".o_tecbase_picture img", same: { width: "64px", height: "64px", "border-top-left-radius": "50%" }, source: "account.css (.personal-picture-button .account-avatar)" },
    { part: "profile name", screen: "profile", selector: ".o_tecbase_identity h2", same: { "font-size": "17.5px" }, source: "account.css (.personal-identity h2)" },
    { part: "profile section", screen: "profile", selector: ".o_tecbase_section", same: { "padding-top": "24px", "border-top-width": "1px" }, source: "account.css (.personal-section)" },
    { part: "profile section's title", screen: "profile", selector: ".o_tecbase_section h2", same: { "font-size": "14px", "font-weight": "600", "margin-bottom": "6px" }, source: "account.css (.personal-section h2)" },
    { part: "profile field", screen: "profile", selector: ".o_tecbase_field [name=name] input", same: { "min-height": "40px", "font-size": "13px" }, source: "account.css (.personal-field input)" },
    { part: "chosen look", screen: "profile", selector: ".o_tecbase_looks label:has(:checked)", same: { "padding-top": "7px", "border-top-left-radius": "10px" }, light: { "border-top-color": "#205ad2", "background-color": "#edf2f9" }, dark: { "border-top-color": "#91b6ff", "background-color": "#1c2d47" }, source: "theme.css:331-333" },
    { part: "bar with Save", screen: "profile", selector: ".o_tecbase_save_bar", same: { position: "fixed", bottom: "20px", "border-top-left-radius": "12px", "padding-left": "16px", "font-size": "13px" }, light: { "background-color": "#fff" }, dark: { "background-color": "#172130" }, source: "app-view.css:169" },
    // Run 8 T-5: the journal cards.
    {
        part: "journal card", screen: "dashboard", selector: JOURNAL, source: "app-overview.css (.ov-card)",
        same: { "padding-top": "14px", "padding-left": "16px", "padding-bottom": "14px", "border-top-left-radius": "12px", "border-top-width": "1px", "font-size": "13px" },
        light: { "background-color": "#fff", "border-top-color": "#e2e7ee" }, dark: { "background-color": "#172130", "border-top-color": "#2e3d51" },
    },
    { part: "journal card's icon", screen: "dashboard", selector: `${JOURNAL} .o_tecbase_operation_icon`, same: { width: "34px", height: "34px", "border-top-left-radius": "9px", "background-color": "rgba(214, 51, 108, .13)", color: "#d6336c" }, source: "app-overview.css (.ov-ico), workspace-context.js:114" },
    { part: "glyph of the journal card's icon", screen: "dashboard", selector: `${JOURNAL} .o_tecbase_operation_icon`, pseudo: "::before", same: { width: "18px", height: "18px" }, source: "app-overview.css (.ov-ico .icon)" },
    { part: "journal card's title", screen: "dashboard", selector: `${JOURNAL} .o_tecbase_operation_name a`, same: { "font-size": "14.5px", "font-weight": "650" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "app-overview.css (.ov-title h2)" },
    { part: "journal card's kind", screen: "dashboard", selector: `${JOURNAL} .o_tecbase_operation_name small`, same: { "font-size": "12px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-overview.css (.ov-title small)" },
    { part: "journal card's first button", screen: "dashboard", selector: `${JOURNAL} button[name=action_create_new]`, same: { ...SIZE, ...PRIMARY }, source: "styles.css:62, :64" },
    { part: "journal card's second button", screen: "dashboard", selector: `${JOURNAL} .o_widget_account_file_uploader .btn`, same: SIZE, ...SECONDARY, source: "styles.css:62" },
    ...[["", { light: { color: "#205ad2" }, dark: { color: "#91b6ff" } }], [".o_tecbase_late", { light: { color: "#ac3547" }, dark: { color: "#f396a7" } }]].map(([row, colours]) => ({
        part: `label of a journal card's line ${row}`, screen: "dashboard", selector: `${JOURNAL} .row .row${row || ":not([class*=o_tecbase])"} a`, same: { "font-size": "13px" }, ...colours, source: "app-overview.css (.ov-figs)",
    })),
    ...[
        ["", { light: { color: "#13161b" }, dark: { color: "#e7edf6" } }, { light: { color: "#626974" }, dark: { color: "#a5b3c6" } }],
        [".o_tecbase_late", { light: { color: "#ac3547" }, dark: { color: "#f396a7" } }],
        [".o_tecbase_warn", { light: { color: "#b54708" }, dark: { color: "#fdb022" } }],
    ].flatMap(([row, count, amount = count]) => [["b", count, "700"], ["span", amount, "400"]].map(([part, colours, weight]) => ({
        part: `${part === "b" ? "count" : "amount"} of a journal card's line ${row}`, screen: "dashboard", selector: `${JOURNAL} .row .row${row || ":not([class*=o_tecbase])"} .col-auto ${part}`,
        same: { "font-size": "13px", "font-weight": weight, "font-variant-numeric": "tabular-nums" }, ...colours, source: "app-overview.css (.ov-figs)",
    }))),
    { part: "journal card's graph (the tour tecbase_journal_cards reads that the marks have this colour)", screen: "dashboard", selector: `${JOURNAL} canvas`, same: { color: "#d6336c", height: "78px" }, source: "app-overview.css (.ov-bars), workspace-context.js:114" },
    // Run 8, fix round 1 (F8, F15, F18, N5).
    ...["", ".o_tecbase_late"].map((row) => ({
        part: `label of a journal card's line ${row}`, state: "hover", screen: "dashboard", selector: `${JOURNAL} .row .row${row || ":not([class*=o_tecbase])"} a`, same: { "text-decoration-line": "underline" }, source: "app-overview.css:54",
    })),
    { part: "colour stripe of a journal card", screen: "dashboard", selector: `${JOURNAL}.o_kanban_record_colored`, pseudo: "::after", same: { "clip-path": "inset(0px -24px 0px 0px round 12px)", top: "-1px", bottom: "-1px" }, source: "app-overview.css (.ov-card)", note: "the prototype has no stripe: Odoo's, with the card's corners" },
    ...[["expenses", "category of an expense", "product_id"], ["entries", "journal of an entry", "journal_id"]].map(([screen, part, name]) => ({
        part, screen, selector: `.o_data_row [name=${name}] .o_many2one > span`, source: "app-view.css:48",
        same: { "padding-left": "7px", "padding-top": "1px", "border-top-left-radius": "99px", "font-size": "11.5px" },
        light: { "background-color": "#f0f3f6", color: "#13161b" }, dark: { "background-color": "#202c3d", color: "#e7edf6" },
    })),
    ...["invoices", "entries"].map((screen) => ({
        part: `partner of a draft in ${screen}`, screen, selector: ".o_data_row:has(.text-bg-info) [name=partner_id]", light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "app-view.css (.av-table td)",
    })),
    ...["action_invoice_sent", "action_print_pdf"].map((name) => ({ part: `${name} of a posted invoice`, screen: "invoice", selector: `.o_statusbar_buttons button[name=${name}]`, ...SECONDARY, source: "styles.css:62" })),
    { part: "payment button of a posted invoice", screen: "invoice", selector: ".o_statusbar_buttons button[name=action_register_payment]", same: PRIMARY, source: "styles.css:64" },
    { part: "caption of the journal card's graph", screen: "dashboard", selector: `${JOURNAL} .o_tecbase_graph_note`, same: { "font-size": "11.5px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-overview.css (.ov-card>footer>small)" },
    { part: "board column's title", screen: "pipeline", selector: ".o_kanban_group .o_column_title", same: { "font-size": "13.5px", "font-weight": "600" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "app-records.css:106" },
    { part: "board column's head", screen: "pipeline", selector: ".o_kanban_group .o_kanban_header_title", same: { "align-items": "center" }, source: "app-records.css:105" },
    { part: "board column's count", screen: "pipeline", selector: ".o_tecbase_column_count", same: { "font-size": "12px", "font-weight": "400" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-records.css:107" },
    { part: "menu with sections", screen: "sections", selector: ".o-dropdown--menu", same: { width: "240px" }, source: "product-navigation.css:28" },
    {
        part: "heading of a menu's section", screen: "sections", selector: ".o-dropdown--menu .dropdown-menu_group", source: "product-navigation.css:101",
        same: { "font-size": "11.5px", "font-weight": "600", "border-top-width": "1px", "margin-top": "10px", "margin-left": "10px", "padding-top": "8px", "padding-left": "0px" },
        light: { color: "#626974", "border-top-color": "#e2e7ee" }, dark: { color: "#a5b3c6", "border-top-color": "#2e3d51" },
    },
    { part: "menu item in a section", screen: "sections", selector: ".o-dropdown--menu .o_dropdown_menu_group_entry", same: { "padding-left": "10px" }, source: "product-navigation.css:29" },
    { part: "person's menu", screen: "person", selector: ".o_tecbase_person_menu", same: { width: "304px", right: "12px", "margin-top": "4px", top: "54px", "border-top-left-radius": "12px" }, source: "account.css (.account-menu)" },
    ...["profile", "notification_settings", "settings", "logout"].map((item) => ({ part: `icon of the person's menu (${item})`, screen: "person", selector: `.o_tecbase_person_menu [data-menu=${item}]`, pseudo: "::before", same: { width: "18px", height: "18px" }, source: "account.css (.account-menu>a .icon)" })),
    { part: "Log out, under a line", screen: "person", selector: ".o_tecbase_person_menu [data-menu=logout]", same: { "border-top-width": "1px", "margin-top": "6px" }, source: "account.css (.account-signout)" },
    ...["search", "more_vert", "filter_alt", "arrow_forward_ios", "reorder", "oi_view-pivot", "schedule"].map((name) => ({
        part: `line icon of the list bar (${name})`, screen: "list", selector: `.o_control_panel .oi[data-icon="${name}"]`, pseudo: "::before", same: { width: name === "filter_alt" ? "12px" : "15px", "font-size": "0px" }, source: "app-records.css:4, :30",
    })),
    { part: "mark of a row without an activity", screen: "list", selector: ".o-mail-ActivityButton .oi[data-icon=schedule]", light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-records.css:93" },
    { part: "icon of a row without an activity", screen: "list", selector: ".o-mail-ActivityButton .oi[data-icon=schedule]", pseudo: "::before", same: { width: "15px", height: "15px", "font-size": "0px" }, source: "app-records.css:4" },
    { part: "the pipeline's team", screen: "pipeline", selector: ".o_cp_team_switcher", same: { "font-size": "15px", "font-weight": "700" }, source: "app-records.css:21" },
    { part: "arrow of the pipeline's team", screen: "pipeline", selector: ".o_cp_team_switcher", pseudo: "::after", same: { width: "14px", height: "14px" }, source: "product-navigation.css:20" },
    { part: "line between the status bar's steps", screen: "form", selector: ".o_statusbar_status .o_arrow_button:not(.o_last, .d-none)", same: { "border-left-width": "1px" }, light: { "border-left-color": "#e2e7ee" }, dark: { "border-left-color": "#2e3d51" }, source: "app-records.css:203" },
    ...["order", "orderPopup"].map((screen) => ({ part: `smart button's number (${screen})`, screen, selector: ".oe_stat_button .o_stat_value", same: { "font-weight": "700" }, source: "app-records.css:217" })),
    { part: "smart buttons in the sheet", screen: "orderPopup", selector: ".o_form_sheet > .o_tecbase_smarts", same: { height: "49px", "margin-top": "-22px", "margin-left": "-26px", "margin-bottom": "16px", "border-bottom-width": "1px" }, source: "app-records.css:211" },
    { part: "small button", screen: "form", selector: ".o_form_view .btn-sm", same: { "border-top-left-radius": "7px" }, source: "styles.css:62, interface.css:8" },
    {
        part: "choices under a field", screen: "choices", selector: ".o-autocomplete--dropdown-menu", source: "product-navigation.css:28",
        same: { "border-top-left-radius": "10px", "box-shadow": "rgba(16, 27, 44, .149) 0px 14px 34px 0px" }, light: { "background-color": "#fff", "border-top-color": "#e2e7ee" }, dark: { "background-color": "#172130", "border-top-color": "#2e3d51" },
    },
    { part: "chosen one of the choices", screen: "choices", selector: ".o-autocomplete--dropdown-menu .ui-state-active", light: { "background-color": "#edf2f9" }, dark: { "background-color": "#1c2d47" }, source: "product-navigation.css:30" },
    { part: "rows of the search", screen: "palette", selector: ".modal-content.o_command_palette > .modal-body", same: { "padding-left": "0px", "padding-top": "0px" }, source: "the prototype has no such window: its rows go from side to side, as in Odoo" },
    { part: "field of the search", screen: "palette", selector: ".o_command_palette_search input", same: { "outline-style": "none", "box-shadow": "none" }, source: "app-records.css:26" },
    { part: "line under the field of the search", screen: "palette", selector: ".o_command_palette_search", same: { "border-bottom-color": "#205ad2" }, source: "app-records.css:25" },
    { part: "sides of Quotations' counters", screen: "list", selector: ".o_website_sale_dashboard", same: { "padding-left": "0px", "padding-right": "0px" }, source: "styles.css (.page)", note: "in the page's 28 px" },
    { part: "sides of a record's list bar", screen: "form", selector: ".o_control_panel", same: { "padding-left": "28px", "padding-right": "28px" }, source: "styles.css (.page)" },
    { part: "sides of a record's sheet", screen: "form", selector: ".o_form_sheet_bg", same: { "padding-left": "28px", "padding-right": "28px" }, source: "styles.css (.page)" },
    ...[["pivot", ".o_pivot_buttons", "margin"], ["pivot", ".o_content .o_pivot", "margin"], ["graph", ".o_graph_renderer > div:first-child", "margin"], ["graph", ".o_graph_canvas_container", "margin"], ["calendar", ".o_content", "padding"]].map(([screen, selector, side]) => ({
        part: `sides of a ${screen} (${selector})`, screen, selector, same: { [`${side}-left`]: "28px", [`${side}-right`]: "28px" }, source: "styles.css (.page)",
    })),
    ...["tills", "operations", "dashboard"].map((screen) => ({ part: `menu of a card (${screen})`, screen, selector: ".o_dropdown_kanban .btn", same: { visibility: "visible" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-overview.css (.ov-card)" })),
    { part: "number on the Apps home", screen: "apps", selector: ".ah-facts span", light: { "background-color": "#f0f3f6" }, dark: { "background-color": "#202c3d" }, source: "apps-home.css (.ah-facts span)" },
    { part: "company's picture", screen: "company", selector: "[name=image_1920] img", same: { "border-top-left-radius": "8px", "object-fit": "contain" }, source: "owner's D11: people are round; a logo is whole" },
    { part: "person's picture", screen: "contact", selector: "[name=image_1920] img", same: { "border-top-left-radius": "50%" }, source: "app-view.css:46" },
    // Run 8a, fix round 2.
    ...[
        ["list", ".o_optional_columns .oi"], ["palette", ".o_command_palette_search .oi"], ["order", ".oe_stat_button .o_button_icon"], ["orderPopup", ".oe_stat_button .o_button_icon"],
        ["lead", ".o-mail-Chatter-topbar .oi[data-icon=search]"], ["lead", ".o-mail-Chatter-topbar .oi[data-icon=attach_file]"], ["lead", ".o-mail-Followers-button .oi[data-icon=person]"],
    ].map(([screen, selector]) => ({ part: `line icon (${selector})`, screen, selector, pseudo: "::before", same: { "font-size": "0px" }, source: "app-records.css:4, :217" })),
    { part: "word between the journal and the currency", screen: "invoice", selector: "[name=in_and_refresh_button_div] > div:first-child", same: { "padding-top": "5px" }, source: "app-records.css:228-230" },
    // Run 8 T-7: the Settings page, after a change.
    { part: "page behind the settings", screen: "settings", selector: ".o_base_settings_view .o_form_renderer", light: { "background-color": "#f4f6f9" }, dark: { "background-color": "#172130" }, source: "theme.css:368-369" },
    { part: "side of the settings", screen: "settings", selector: ".o_tecbase_settings_side", same: { width: "220px", position: "sticky", top: "12px", "row-gap": "12px" }, source: "app-view.css:137-138" },
    { part: "search of the settings", screen: "settings", selector: ".o_tecbase_settings_search", same: { height: "34px", "border-top-left-radius": "8px" }, light: { "background-color": "#fff", "border-top-color": "#e2e7ee" }, dark: { "background-color": "#172130", "border-top-color": "#2e3d51" }, source: "app-view.css:13" },
    { part: "section of the settings", screen: "settings", selector: ".o_tecbase_settings_side nav button:not([aria-current])", same: { "font-size": "13px", "padding-top": "7px", "padding-left": "10px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-view.css:141" },
    { part: "section of the settings", state: "hover", screen: "settings", selector: ".o_tecbase_settings_side nav button:not([aria-current])", light: { color: "#13161b", "background-color": "#f0f3f6" }, dark: { color: "#e7edf6", "background-color": "#202c3d" }, source: "app-view.css:143" },
    { part: "number of a section", screen: "settings", selector: ".o_tecbase_settings_side nav button span", same: { "font-size": "11.5px", opacity: "1" }, source: "app-view.css:142", note: "not the prototype's opacity .8, which is under WCAG AA in Light" },
    { part: "section in view", screen: "settings", selector: ".o_tecbase_settings_side nav button[aria-current]", same: { "font-weight": "550", "border-left-color": "#205ad2", "border-left-width": "2px", "border-top-left-radius": "0px", "border-top-right-radius": "7px" }, light: { "background-color": "#edf2f9", color: "#13161b" }, dark: { "background-color": "#1c2d47", color: "#e7edf6" }, source: "app-view.css:144" },
    { part: "title of a section", screen: "settings", selector: ".app_settings_block h2", same: { "font-size": "13px", "font-weight": "650", "text-transform": "uppercase", "background-color": "transparent" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-view.css:150" },
    { part: "card of a section", screen: "settings", selector: ".o_settings_container", same: { "border-top-left-radius": "10px", "padding-left": "18px", "padding-top": "0px" }, light: { "background-color": "#fff", "border-top-color": "#e2e7ee" }, dark: { "background-color": "#172130", "border-top-color": "#2e3d51" }, source: "erp.css:15, app-view.css:154" },
    { part: "setting", screen: "settings", selector: ".o_setting_box ~ .o_setting_box", same: { "padding-top": "14px", "padding-bottom": "14px", "column-gap": "24px", "border-top-width": "1px" }, source: "app-view.css:155" },
    { part: "name of a setting", screen: "settings", selector: ".o_setting_right_pane > .o_form_label", same: { "font-size": "13.5px", "font-weight": "550" }, light: { color: "#13161b" }, dark: { color: "#e7edf6" }, source: "app-view.css:159" },
    { part: "help of a setting", screen: "settings", selector: ".o_setting_right_pane > .text-muted", same: { "font-size": "12.5px" }, light: { color: "#626974" }, dark: { color: "#a5b3c6" }, source: "app-view.css:160" },
    { part: "switch that is on", screen: "settings", selector: ".o_setting_left_pane .form-check-input:checked", same: { width: "36px", height: "20px", "border-top-left-radius": "99px", "background-color": "#205ad2" }, source: "app-view.css:174-177" },
    { part: "switch that is off", screen: "settings", selector: ".o_setting_left_pane .form-check-input:not(:checked)", same: { width: "36px", height: "20px" }, light: { "background-color": "#a8aeb7" }, dark: { "background-color": "#647286" }, source: "app-view.css:174" },
    { part: "bar with Save", screen: "settings", selector: ".o_tecbase_save_bar", same: { position: "fixed", bottom: "20px", "border-top-left-radius": "12px", "padding-left": "16px", "font-size": "13px" }, light: { "background-color": "#fff" }, dark: { "background-color": "#172130" }, source: "app-view.css:169" },
    { part: "sides of the activity view", screen: "activity", selector: ".o_content", same: { "padding-left": "28px", "padding-right": "28px" }, source: "styles.css (.page)" },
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
