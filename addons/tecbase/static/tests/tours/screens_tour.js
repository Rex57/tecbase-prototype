import { waitUntil } from "@odoo/hoot-dom";
import { registry } from "@web/core/registry";
import { contrastFailures, hoverFailures } from "@tecbase/../tests/contrast";
import { animationsEnd, cutFailures, waitForContent } from "@tecbase/../tests/wait_content";

// The screen tour of an app (run 6, D4): the test gives the mode, the app's menus and some records (window.tecbaseScreen:
// mode, menus, lists, records, dialogs, reports, settings, brand); each one opens with no error dialog, a view that is not empty, and no visible text under the contrast bar.
const PARTS = "td[name=product_and_description], .o_field_widget[name=has_existing_bill]"; // a document's lines, an expense
const DIALOG = ".modal .o_action"; // the screen of an action with target "new"

/** waitUntil that logs its time, "tecbase wait <what> <ms>" (run 8b fix round 3, F26): the flake check reads the slowest time seen of each wait. */
export async function loggedWait(what, condition, options) {
    const start = performance.now();
    try {
        return await waitUntil(condition, options);
    } finally {
        console.log(`tecbase wait ${what} ${Math.round(performance.now() - start)}`);
    }
}

/** The screen shown: no error dialog, the screen asked for, not empty, no animation that still runs. */
async function shows(where, opened, screen = ".o_action_manager") {
    // Let the view finish its first paint (charts, the sample data of an empty kanban).
    await new Promise((resolve) => requestAnimationFrame(() => setTimeout(resolve, 200)));
    const dialog = document.querySelector(".o_error_dialog")?.innerText.slice(0, 300);
    if (dialog) {
        throw new Error(`${where}: an error dialog: ${dialog}`);
    }
    const other = opened(); // the name of what shows instead, or nothing
    if (other !== undefined) {
        throw new Error(`${where}: the screen did not open (it shows "${other}")`);
    }
    // A slow view fills in late: wait up to 5 s before the screen counts as empty.
    if (!(await waitForContent(() => document.querySelector(screen)))) {
        throw new Error(`${where}: the screen is empty`);
    }
    await animationsEnd(); // a search facet and Odoo's "Loading…" fade in and out
}

/** No text, value or placeholder of a field, or tooltip names Odoo (run 8 T-8). */
export function checkBrand(where) {
    const shown = [...document.querySelectorAll("input, textarea, [title], [data-tooltip]")].filter((el) => el.checkVisibility());
    const texts = [...document.body.innerText.split("\n"), ...shown.flatMap((el) => [el.value || el.placeholder, el.title, el.dataset.tooltip])];
    const named = texts.filter((text) => /odoo/i.test(text || ""));
    if (named.length) {
        throw new Error(`${where}: ${named.length} texts name Odoo:\n${named.join("\n")}`);
    }
}

/** The checks on the screen shown, and no text under the contrast bar. */
export async function check(where, opened, screen) {
    await shows(where, opened, screen);
    if (window.tecbaseScreen.brand) {
        checkBrand(where);
    }
    const failures = [...contrastFailures(document.body), ...hoverFailures(document.body)];
    if (failures.length) {
        throw new Error(`${where}: ${failures.length} texts under the contrast bar:\n${failures.slice(0, 20).join("\n")}`);
    }
}

/** The tick of each chosen item of an open menu is whole: inside its item and before its text (run 8 F41), in the middle of its height (F44). */
export function checkTicks(where, menu) {
    const items = [...document.querySelectorAll(`${menu} .dropdown-item:is(.selected, .active)`)].filter((el) => el.checkVisibility());
    const cut = items.filter((item) => {
        const { left, width, transform } = getComputedStyle(item, "::before");
        const start = parseFloat(left) + new DOMMatrix(transform).e; // from the item's left side
        const text = document.createRange();
        text.selectNodeContents(item);
        return !(start >= 0 && item.getBoundingClientRect().left + start + parseFloat(width) <= text.getBoundingClientRect().left);
    });
    if (!items.length || cut.length) {
        throw new Error(`${where}: ${items.length} chosen items in ${menu}; the tick is cut at: ${cut.map((item) => item.innerText.trim()).join(", ")}`);
    }
    for (const item of items) {
        const { top, height, transform } = getComputedStyle(item, "::before");
        const text = document.createRange(); // its name alone, not an icon beside it
        const texts = document.createTreeWalker(item, NodeFilter.SHOW_TEXT, (node) => (node.data.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP));
        text.selectNodeContents(texts.nextNode());
        const name = text.getBoundingClientRect();
        const [tick, middle] = [parseFloat(top) + new DOMMatrix(transform).f + parseFloat(height) / 2, name.top + name.height / 2 - item.getBoundingClientRect().top];
        if (Math.abs(tick - middle) > 1) {
            throw new Error(`${where}: the tick of ${item.innerText.trim()} stands at ${tick} px, the middle of its name at ${middle}`);
        }
    }
}

/** The title bar (run 8a T-5): the app, the page's name, and the company on a wide screen; nothing of it is past the screen's edge. */
export function checkTitle(where, app, page) {
    const bar = document.querySelector(".o_tecbase_title_bar");
    const shown = [...(bar?.querySelectorAll(".o_tecbase_title_app, .o_tecbase_title_page") || [])].map((el) => el.innerText.trim());
    if (shown.join(" > ") !== `${app} > ${page}`) {
        throw new Error(`${where}: the title bar shows "${shown.join(" > ")}", not "${app} > ${page}"`);
    }
    const company = bar.querySelector(".o_tecbase_title_company").checkVisibility();
    if (company !== window.innerWidth > 1050 || bar.scrollWidth > window.innerWidth) {
        throw new Error(`${where}: the title bar is ${bar.scrollWidth} px wide${company ? ", with the company" : ""}`);
    }
}

/** The top bar (run 8a T-6): one row, with no button or link past the screen's edge or over another one. */
function checkTopBar(where) {
    const items = [...document.querySelectorAll(".o_main_navbar :is(a, button)")]
        .filter((el) => el.checkVisibility())
        .map((el) => ({ name: el.title || el.innerText.trim() || el.className, ...el.getBoundingClientRect().toJSON() }))
        .sort((a, b) => a.left - b.left);
    const wrong = items.filter(({ left, right, top, bottom }, i) => left < -1 || right > window.innerWidth + 1 || top < 0 || bottom > 53 || right > items[i + 1]?.left + 1);
    if (items.length < 5 || wrong.length) {
        throw new Error(`${where}: ${items.length} items in the top bar; cut or over the next one: ${wrong.map(({ name }) => name).join(", ")}`);
    }
}

/** The New button of a list or a board names what it makes (run 8a D9). No text: no one may create there. "New" also stands for a screen with no button. */
function checkNewButton(where, text) {
    const button = document.querySelector(":is(.o_control_panel_main_buttons, .o_tecbase_title_actions) :is(.o_list_button_add, .o-kanban-button-new)"); // Contacts has it in the title bar
    if (button ? button.innerText.trim() !== text : text && text !== "New") {
        throw new Error(`${where}: the New button says "${button?.innerText.trim()}", not "${text}"`);
    }
}

/** "+ Add a line" (run 8b D6): the end of a list of the table, after its last row, and on no other list. A screen without a list shows none. */
function checkAddLine(where, named) {
    const table = document.querySelector(".o_action_manager .o_list_view .o_list_table");
    const row = table?.querySelector(":scope > tbody > .o_tecbase_add_line");
    if (table && named !== Boolean(row)) {
        throw new Error(`${where}: ${named ? "no" : "a"} "Add a line" row`);
    }
    if (row?.matches(":has(~ .o_data_row)")) {
        throw new Error(`${where}: "Add a line" is not after the last row`);
    }
}

/** The Effect column (run 8b D9) on the lists of the table: there, and its texts whole (they wrap). A screen without a list (a phone's board) has none. */
function checkEffect(where) {
    const table = document.querySelector(".o_action_manager .o_list_view .o_list_table");
    if (table && !table.querySelector("th[data-name=tecbase_effect]")) {
        throw new Error(`${where}: no Effect column`);
    }
    const cut = [...(table?.querySelectorAll(".o_data_row td[name=tecbase_effect]") || [])].find((cell) => cell.scrollWidth > cell.clientWidth + 1 || lacks(cell) > 0.05);
    if (cut) {
        throw new Error(`${where}: the Effect "${cut.innerText.trim()}" is cut`);
    }
}

/** The cell with the name of the record in a list's row. */
function nameCell(row) {
    return row?.querySelector(".o_tecbase_name")?.closest("td") || row?.querySelector(".o_data_cell:is(.o_list_char, .o_list_many2one, .o_list_text)");
}

/** The name of the first record in a list (run 8a F1, F28): not cut while its column has less than the 110 px of a number. */
function checkName(where) {
    const cell = nameCell(document.querySelector(".o_list_view .o_data_row"));
    const { paddingLeft, paddingRight } = cell ? getComputedStyle(cell) : {};
    const width = cell?.clientWidth - parseFloat(paddingLeft) - parseFloat(paddingRight);
    if (width < 109 && cell.scrollWidth > cell.clientWidth) {
        throw new Error(`${where}: the name "${cell.innerText.trim()}" is cut in a column of ${width} px`);
    }
}

/** A list's frame ends under its last row with content or total (run 8a F19, F30); an empty list keeps the whole screen. */
function checkFrame(where) {
    const frame = document.querySelector(".o_action_manager .o_content > .o_list_renderer:not(:has(.o_view_nocontent))");
    const last = [...(frame?.querySelectorAll("tr") || [])].filter((row) => row.innerText.trim() || row.querySelector("input, img, .oi")).at(-1);
    // clientHeight: without the scrollbar of a list that is wider than the screen
    const empty = last && frame.getBoundingClientRect().top + frame.clientTop + frame.clientHeight - last.getBoundingClientRect().bottom;
    if (empty > 3) {
        throw new Error(`${where}: ${empty} px of empty frame under the list`);
    }
}

/** The px that a cell's text needs, and those that the cell has for it. */
function widths(cell) {
    const walker = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT, (node) => (node.data.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP));
    const text = document.createRange();
    for (let node = walker.nextNode(), first = true; node; node = walker.nextNode(), first = false) {
        if (first) {
            text.setStart(node, 0);
        }
        text.setEnd(node, node.length);
    }
    const { paddingLeft, paddingRight } = getComputedStyle(cell);
    return [text.getBoundingClientRect().width, cell.getBoundingClientRect().width - parseFloat(paddingLeft) - parseFloat(paddingRight)];
}

/** The column of a list's cell: its field, or for a total the header above it. */
function columnOf(cell) {
    const { right } = cell.getBoundingClientRect();
    const head = () => [...cell.closest("table").querySelectorAll("thead th")].find((th) => Math.abs(th.getBoundingClientRect().right - right) < 1);
    return cell.getAttribute("name") || `total of ${head()?.innerText.trim()}`;
}

/** The px that a cell's text has too little, to a part of a pixel: 0.2 px too little cuts its last letters. */
function lacks(cell) {
    const [needs, has] = widths(cell);
    return needs - has;
}

/** The dates, amounts, totals, barcodes and numbers of entries ("POSC/2026/00006", run 8 F2) in the rows under an element that are cut (run 8a F35, F40, F43, F46): nothing of them may hide. */
function checkAmounts(where, root) {
    const short = [...(root?.querySelectorAll(".o_data_row .o_data_cell, tfoot .o_list_number") || [])]
        .filter((cell) => cell.innerText.trim() && (cell.matches(".o_list_number, [name=barcode]") || (cell.matches("[name=name]") && /^\S+\/\d{4}\/\S+$/.test(cell.innerText.trim())) || /^[A-Z][a-z]{2} \d{1,2}\b/.test(cell.innerText.trim()))) // "Dec 28, 2025, 10:45 PM"
        .filter((cell) => lacks(cell) > 0.05 || [cell, ...cell.querySelectorAll("*")].some((el) => el.clientWidth && el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).overflowX !== "visible"));
    if (short.length) {
        throw new Error(`${where}: ${short.length} dates, amounts or numbers are cut: ${short.map((cell) => `"${cell.innerText.trim()}" (${columnOf(cell)})`).join(", ")}`);
    }
}

/** The cells of a list (run 8a F26, F29, F35): no status, date or amount is cut, and the Order buttons of Replenishment and the activity mark of Purchase Orders show without a sideways scroll. */
function checkCells(where) {
    const frame = document.querySelector(".o_action_manager .o_content > .o_list_renderer:not(:has(.o_view_nocontent))"); // no sample data: its texts are random
    const cut = [...(frame?.querySelectorAll(".o_data_row .o_field_badge .badge") || [])].filter((badge) => lacks(badge) > 0.05 || badge.scrollWidth > badge.clientWidth + 1);
    if (cut.length) {
        throw new Error(`${where}: ${cut.length} statuses are cut: "${cut[0].innerText}" (${columnOf(cut[0].closest("td"))})`);
    }
    checkAmounts(where, frame);
    // Who spent it, who paid and the category, in the managers' lists of expenses (run 8 F6), All Expenses with its side panel too (run 8b T-15).
    const people = [...(frame?.matches(".hr_expense") ? frame.querySelectorAll(".o_data_row :is([name=employee_id], [name=payment_mode], [name=product_id])") : [])].filter((cell) => cell.scrollWidth > cell.clientWidth || lacks(cell) > 0.05);
    if (people.length) {
        throw new Error(`${where}: "${people[0].innerText.trim()}" (${columnOf(people[0])}) is cut`);
    }
    // The Contacts page (run 8 T-9): the name, the address, the phone number and the salesperson are whole.
    const contact = [...(document.querySelector(".o_tecbase_contacts_bar") && frame ? frame.querySelectorAll(".o_data_row :is([name=complete_name] strong, [name=email], [name=phone], [name=user_id])") : [])].filter((el) => el.scrollWidth > el.clientWidth || (el.matches("td") && lacks(el) > 0.05));
    if (contact.length) {
        throw new Error(`${where}: "${contact[0].innerText.trim()}" (${contact[0].closest("td").getAttribute("name")}) is cut`);
    }
    // The customers lists of CRM and Sales (run 8b review F5): the customer's name is whole, and the salesperson's beside its picture (fix round 5, F29).
    const customer = [...(frame?.querySelector("th[data-name=tecbase_sales_year]") ? frame.querySelectorAll(".o_data_row :is(td[name=complete_name], td[name=user_id])") : [])]
        .find((cell) => lacks(cell) > 0.05 || [cell, ...cell.querySelectorAll("*")].some((el) => el.clientWidth && el.scrollWidth > el.clientWidth));
    if (customer) {
        throw new Error(`${where}: "${customer.innerText.trim()}" (${customer.getAttribute("name")}) is cut`);
    }
    // Their Type (fix round 4, F28): at 1440 every chip is whole; at 1366 a chip that does not fit ends in "..." and Odoo's tooltip (its title) has its whole text.
    for (const chip of frame?.querySelector("th[data-name=tecbase_sales_year]") ? frame.querySelectorAll(".o_data_row td[name=category_id] .o_tag") : []) {
        const text = chip.querySelector(".o_tag_badge_text");
        // at 1440 with 4 px to spare (fix round 6, F30): the column's width differs by a part of a pixel from one list to the other
        const spare = widths(chip.closest("td"))[1] - (chip.getBoundingClientRect().width - text.clientWidth + text.scrollWidth); // the room of the column, less the chip's whole width
        if (window.innerWidth >= 1440 && spare < 4) {
            throw new Error(`${where}: the type "${text.innerText.trim()}" has ${spare.toFixed(1)} px to spare in its column, under 4`);
        }
        if (text.scrollWidth > text.clientWidth && (window.innerWidth >= 1440 || getComputedStyle(text).textOverflow !== "ellipsis" || chip.dataset.tooltip !== text.innerText.trim())) {
            throw new Error(`${where}: the type "${text.innerText.trim()}" is cut${window.innerWidth >= 1440 ? "" : " with no ellipsis and its whole text as its title"}`);
        }
    }
    const logo = [...(frame?.querySelectorAll('.o_data_row img[src*="/res.company/"]') || [])].find((img) => getComputedStyle(img).objectFit !== "contain"); // run 8 F34
    if (logo) {
        throw new Error(`${where}: the logo ${logo.src} is cut`);
    }
    const phone = [...(frame?.querySelectorAll(".o_data_row td[name=work_phone]") || [])].find((cell) => lacks(cell) > 0.05); // run 8 T-11
    if (phone) {
        throw new Error(`${where}: "${phone.innerText.trim()}" (work_phone) is cut`);
    }
    // Product Variants (run 8 F16): the title "Free to Use" is whole.
    const free = frame?.querySelector("th[data-name=free_qty]");
    if (free && lacks(free) > 0.05) {
        throw new Error(`${where}: the title "${free.innerText.trim()}" is cut`);
    }
    // The till "Restaurant" of Sessions (run 8a F44).
    for (const till of [...(frame?.querySelectorAll(".o_data_row [name=config_id]") || [])].filter((cell) => cell.innerText.trim() === "Restaurant")) {
        if (lacks(till) > 0.05) {
            throw new Error(`${where}: the till "Restaurant" is cut: ${lacks(till).toFixed(1)} px too wide for its column`);
        }
    }
    const activity = window.innerWidth >= 1440 ? ", .o_purchase_order .o_data_row:first-child [name=activity_ids]" : ""; // at 1366 the company column leaves no room for it
    for (const part of frame?.querySelectorAll(`.o_data_row:first-child .o_replenish_buttons${activity}`) || []) {
        const { right } = part.getBoundingClientRect();
        if (right > frame.getBoundingClientRect().right) {
            throw new Error(`${where}: "${part.innerText.trim() || part.getAttribute("name")}" ends ${right - frame.getBoundingClientRect().right} px past the list`);
        }
    }
}

/** A board without columns and the counters above a list stand 28 px from the sides, as the list bar (run 8a F33); beside a search panel, 28 px from the board's own side (run 8 T-11). */
function checkSides(where) {
    const cards = [...document.querySelectorAll(".o_action_manager .o_kanban_ungrouped .o_kanban_record:not(.o_kanban_ghost)")];
    const counters = [...document.querySelectorAll(".o_purchase_dashboard > .row > * > *")];
    for (const parts of [cards, counters].filter(({ length }) => length)) {
        const [left, right] = [Math.min(...parts.map((el) => el.getBoundingClientRect().left)), Math.max(...parts.map((el) => el.getBoundingClientRect().right))];
        const end = document.querySelector(".o_action_manager .o_content").clientWidth - 28; // without a scrollbar
        const beside = document.querySelector(".o_action_manager .o_search_panel") && parts[0].closest(".o_kanban_renderer");
        const start = (beside ? beside.getBoundingClientRect().left : 0) + 28;
        if (Math.abs(left - start) > 1 || right > end + 1 || (parts === counters && right < end - 1)) {
            throw new Error(`${where}: ${parts[0].className} goes from ${left} to ${right}, not from ${start} to ${end}`);
        }
    }
}

/** The contract of an employee (run 8a F34): each date on one line, and the link not over them. */
function checkContract(where) {
    const [start, end] = document.querySelectorAll("[name=contract_dates] .o_field_widget button.o_input");
    const link = document.querySelector("[name=contract_dates] .o_widget_button_new_contract button")?.getBoundingClientRect();
    const dates = [start, end].filter(Boolean).map((el) => el.getBoundingClientRect());
    if (dates.some(({ height }) => height > 36) || (link && dates.some(({ right, bottom }) => link.left < right && link.top < bottom - 1))) {
        throw new Error(`${where}: a contract date breaks or lies under "New Contract"`);
    }
}

/** A record's form: no amount in its lines, button or choice that is cut, 240 px for the description of an invoice's line (F1; a sales order's has
    197 and a purchase order's 158, N20, F45), no empty grey box in the history (F3). */
function checkRecord(where, model) {
    for (const lines of document.querySelectorAll(".o_form_view .o_field_x2many_list")) {
        checkAmounts(where, lines);
    }
    if (window.innerWidth >= 1440) {
        noCut(where, ".o_form_view");
        checkContract(where);
        // Run 8 T-3, F5: the amount of an invoice's or a sales order's line is in view. With the analytic column, a setting of the Business, the lines scroll.
        for (const cell of document.querySelectorAll(".o_field_x2many_list:not(:has(th[data-name=analytic_distribution])) .o_data_row td:is([name=price_subtotal], [name=price_total])")) {
            const past = cell.getBoundingClientRect().right - cell.closest(".o_list_renderer").getBoundingClientRect().right;
            if (["account.move", "sale.order"].includes(model) && past > 0.5) {
                throw new Error(`${where}: the amount "${cell.innerText.trim()}" ends ${past} px past the lines`);
            }
        }
        for (const cell of document.querySelectorAll(".o_field_x2many_list .o_data_row td[name=product_and_description]")) {
            const { paddingLeft, paddingRight } = getComputedStyle(cell);
            const width = cell.clientWidth - parseFloat(paddingLeft) - parseFloat(paddingRight);
            if (width < ({ "sale.order": 197, "purchase.order": 158 }[model] || 240) - 1) {
                throw new Error(`${where}: the description "${cell.innerText.trim().slice(0, 30)}" has ${width} px`);
            }
        }
    }
    const boxes = [...document.querySelectorAll(".o-mail-Message-body")].filter((body) => !body.innerText.trim() && !body.querySelector("img") && getComputedStyle(body).backgroundColor !== "rgba(0, 0, 0, 0)");
    if (boxes.length) {
        throw new Error(`${where}: ${boxes.length} empty boxes in the message history`);
    }
}

/** The category of an expense is whole while its field is in edit too. */
function checkCategory(where) {
    const input = document.querySelector(".o_form_view [name=product_id] input"); // none when the expense is approved
    input?.focus();
    if (input?.scrollWidth > input?.clientWidth) {
        throw new Error(`${where}: the category "${input.value}" in edit is ${input.scrollWidth - input.clientWidth} px too wide for its field`);
    }
    input?.blur();
}

/** The quantity "400,000.00" of an order's or an invoice's line is whole at rest, in bold and while its line is edited (run 8a F45, run 8 T-2). */
async function checkEdit(where) {
    const cell = [...document.querySelectorAll(".o_form_view .o_data_row td:is([name=sol_qty], [name=product_qty], [name=quantity])")].find((td) => td.innerText.trim() === "400,000.00");
    if (!cell) {
        throw new Error(`${where}: no line with the quantity 400,000.00 to edit`);
    }
    console.log(`lines measured: ${where}: ${columns(cell.closest("table"))}`);
    const bold = cell.classList.contains("fw-bold");
    for (const look of [bold, true]) {
        cell.classList.toggle("fw-bold", look);
        if (lacks(cell) > 0.05) {
            throw new Error(`${where}: the quantity "400,000.00"${look ? " in bold" : ""} is ${lacks(cell).toFixed(2)} px too wide for its column`);
        }
    }
    cell.classList.toggle("fw-bold", bold);
    cell.click();
    const field = `.o_selected_row td[name=${cell.getAttribute("name")}] input`;
    await waitUntil(() => document.querySelector(field), { timeout: 5000 });
    await animationsEnd();
    const input = document.querySelector(field);
    const cut = input.scrollWidth - input.clientWidth;
    document.querySelector(".o_form_view .o_notebook .nav-link.active").click(); // a click beside the lines ends the edit; nothing has changed
    await waitUntil(() => !document.querySelector(".o_selected_row"), { timeout: 5000 });
    if (cut > 0) {
        throw new Error(`${where}: the quantity "${input.value}" in edit is ${cut} px too wide for its field`);
    }
}

/** Opens the menu's list with its rows in view: each group open, and without the menu's filter when that hides every row. Returns the number of rows,
    or nothing for a screen that has no list. */
async function openList(where, id) {
    const { action, menu: menus } = odoo.__WOWL_DEBUG__.root.env.services;
    const menu = menus.getMenu(id);
    const { target } = await action.loadAction(menu.actionID);
    if (target === "new") { // only a dialog
        return;
    }
    const before = action.currentController;
    await menus.selectMenu(id);
    await shows(where, () => { // a list that fails leaves another screen; a server action shows the action that it returns
        const shown = action.currentController?.action;
        return shown?.id === menu.actionID || (menu.actionModel === "ir.actions.server" && action.currentController !== before) ? undefined : String(shown?.name);
    });
    if (!action.currentController.action.views?.some(([, type]) => type === "list")) {
        return;
    }
    if (action.currentController.view.type !== "list") {
        await action.switchView("list");
    }
    const rows = () => document.querySelectorAll(".o_action_manager .o_content > .o_list_renderer:not(:has(.o_view_nocontent)) .o_data_row").length; // sample data is no row
    const closed = () => document.querySelector(".o_group_header.o_group_has_content:not(.o_group_open)");
    for (;;) {
        await shows(`${where}, list`, () => (document.querySelector(".o_list_view") ? undefined : action.currentController.view?.type));
        for (let group = closed(), left = 50; group && left; group = closed(), left--) {
            group.querySelector(".o_group_name").click();
            await waitUntil(() => closed() !== group, { timeout: 5000 });
        }
        const facets = () => document.querySelectorAll(".o_searchview_facet .o_facet_remove");
        const { length } = facets();
        if (rows() || !length) {
            return rows();
        }
        facets()[0].click();
        await waitUntil(() => facets().length < length, { timeout: 5000 });
    }
}

/** Each column of a list with the px it has and the px that its widest cell, its header and its total need: a change of a width compares them before and after. */
function columns(list) {
    const round = (px) => Math.round(px * 10) / 10;
    const totals = [...list.querySelectorAll("tfoot td")];
    const parts = [...list.querySelectorAll("thead th")].filter((head) => head.innerText.trim()).map((head) => {
        const { left } = head.getBoundingClientRect();
        const total = totals.find((cell) => Math.abs(cell.getBoundingClientRect().left - left) < 1); // the first total's cell spans columns
        const cells = [...list.querySelectorAll(".o_data_row")].map((line) => line.cells[head.cellIndex]).filter(Boolean);
        return `${head.innerText.trim()} ${round(widths(head)[1])} (${round(Math.max(...cells.map((cell) => widths(cell)[0])))}, ${round(widths(head)[0])}, ${total ? round(widths(total)[0]) : 0})`;
    });
    return `columns, has (cell, header, total need): ${parts.join("; ")}`;
}

/** The measurement of one list (run 8 T-2): every row, header and total. The log names the list with its cut names and its columns. */
async function measureList(where, id) {
    const rows = await openList(where, id);
    if (rows === undefined) {
        console.log(`no list: ${where}`);
        return;
    }
    if (!rows) {
        throw new Error(`${where}: the list has no row to measure`);
    }
    const lines = [...document.querySelectorAll(".o_list_view .o_data_row")];
    const names = lines.map(nameCell).filter((cell) => cell?.scrollWidth > cell?.clientWidth).length;
    const frame = document.querySelector(".o_list_view .o_list_renderer");
    console.log(`list measured: ${where}: ${rows} rows, ${names} cut names, ${frame.scrollWidth - frame.clientWidth} px past the side; ${columns(document.querySelector(".o_list_view"))}`);
    if (window.tecbaseScreen.whole && frame.scrollWidth > frame.clientWidth) { // run 8b T-13 (D10): the five apps' lists at 1440
        throw new Error(`${where}: the list passes the screen's side by ${frame.scrollWidth - frame.clientWidth} px`);
    }
    checkName(where);
    checkCells(where);
}

/** An app's Settings page (run 8 T-7): the open app in the list, a section for each block, each one a click away, and nothing cut or past a side. */
async function checkSettings(where, app) {
    const page = document.querySelector(".o_setting_container");
    const open = page?.querySelector(".o_tecbase_settings_app")?.innerText.trim();
    if (open !== app) {
        throw new Error(`${where}: the settings of "${open}", not of "${app}"`);
    }
    const titles = [...page.querySelectorAll(".app_settings_block h2")].filter((el) => el.checkVisibility());
    const sections = [...page.querySelectorAll(".o_tecbase_settings_side nav button")];
    const names = (els) => els.map((el) => el.firstChild.textContent.trim()).join(", "); // a section's number comes after its name
    if (!titles.length || names(titles) !== names(sections)) {
        throw new Error(`${where}: the sections are "${names(sections)}", the blocks "${names(titles)}"`);
    }
    const empty = titles.filter((title) => title.parentElement.querySelector("h2 ~ .o_settings_container").offsetHeight < 20);
    if (empty.length) {
        throw new Error(`${where}: an empty section: ${names(empty)}`);
    }
    for (const [i, section] of sections.entries()) {
        section.click();
        await new Promise(requestAnimationFrame);
        const { top, bottom } = titles[i].getBoundingClientRect();
        const frame = page.getBoundingClientRect();
        if (top < frame.top || bottom > frame.bottom) {
            throw new Error(`${where}: "${names([section])}" is not in view after a click on it`);
        }
        await waitUntil(() => section.getAttribute("aria-current") === "true", { timeout: 2000 });
    }
    if (page.scrollWidth > page.clientWidth + 1) {
        throw new Error(`${where}: the page is ${page.scrollWidth} px wide in ${page.clientWidth}`);
    }
    noCut(where, ".o_setting_container"); // on a phone too: a long account's name is whole (run 8b T-15)
    // A record's arrow stays beside a name that fits on its line; only a longer name puts it under the field (run 8b review F9).
    const font = document.createElement("canvas").getContext("2d");
    for (const field of page.querySelectorAll(".o_field_many2one_selection:has(.o_external_button)")) {
        const [input, button] = [field.querySelector("input"), field.querySelector(".o_external_button")];
        if (input?.checkVisibility() && input.value) {
            const { font: shape, paddingLeft, paddingRight } = getComputedStyle(input);
            font.font = shape;
            const needs = font.measureText(input.value).width + parseFloat(paddingLeft) + parseFloat(paddingRight) + button.offsetWidth + 24; // the gap, and some room
            if (needs < field.clientWidth && button.getBoundingClientRect().top >= input.getBoundingClientRect().bottom) {
                throw new Error(`${where}: the arrow of "${input.value}" is under its field, in a row of ${field.clientWidth} px that has room for both (${Math.round(needs)})`);
            }
        }
    }
    const texts = document.querySelector(".o_action_manager").innerText;
    if (/\bAI\b|artificial intelligence/i.test(texts)) {
        throw new Error(`${where}: a text promises an AI: "${texts.match(/.*(\bAI\b|artificial intelligence).*/i)[0]}"`);
    }
    const icons = [...page.querySelectorAll("img")].filter(({ src }) => src.includes("/static/description/"));
    if (icons.length) {
        throw new Error(`${where}: Odoo's icon ${icons[0].src}`);
    }
}

/** Types in the search of the Settings page. */
async function searchSettings(text, shown) {
    const input = document.querySelector(".o_tecbase_settings_search input");
    input.value = text;
    input.dispatchEvent(new Event("input", { bubbles: true }));
    await waitUntil(shown, { timeout: 5000 });
}

/** The Session Report (run 8b D7): the last closed session is chosen, another choice changes the report, and Export PDF answers with a PDF. */
async function checkSessionChoice(where) {
    const choice = document.querySelector(".o_tecbase_choice");
    const [first, other] = choice.options;
    if (!first.selected || !other) {
        throw new Error(`${where}: the last closed session is not chosen, or no other session is a choice (${choice.options.length} choices)`);
    }
    const heading = () => document.querySelector(".o_tecbase_panel .o_tecbase_mini th")?.innerText;
    const before = heading();
    choice.value = other.value;
    choice.dispatchEvent(new Event("change"));
    await loggedWait("session choice", () => heading() && heading() !== before, { timeout: 10000 }).catch(() => {
        throw new Error(`${where}: the choice of ${other.innerText} did not change the report (${before})`);
    });
    const response = await fetch(document.querySelector(".o_tecbase_panel_tools a").href);
    if (!response.ok || response.headers.get("content-type") !== "application/pdf") {
        throw new Error(`${where}: Export PDF answered ${response.status} ${response.headers.get("content-type")}`);
    }
    await check(`${where}, ${other.innerText}`, () => undefined);
}

/** A Dashboard view (run 8b D4): its figure cards and panels come, no value or panel is cut or past the screen's side, and a phone has the panels
    in one column. */
async function checkDashboard(where, { cards, panels }) {
    const counts = () => [document.querySelectorAll(".o_tecbase_figure[data-figure]").length, document.querySelectorAll(".o_tecbase_panel").length];
    await loggedWait("dashboard counts", () => counts().join() === [cards, panels].join(), { timeout: 10000 }).catch(() => {
        throw new Error(`${where}: ${counts().join(" cards and ")} panels, not ${cards} and ${panels}`);
    });
    await check(where, () => undefined);
    noCut(where, ".o_action_manager");
    const shown = [...document.querySelectorAll(".o_tecbase_panel")];
    const values = [...document.querySelectorAll(".o_tecbase_figure strong, .o_tecbase_bars em, .o_tecbase_lines dd, .o_tecbase_mini :is(th, td), .o_tecbase_column span")];
    // a table's cells past the side scroll in their panel (run 8b D8: the stock page on a phone)
    const cut = [...shown, ...values].filter((el) => (el.getBoundingClientRect().right > window.innerWidth + 1 && !el.closest(".o_tecbase_mini")) || (values.includes(el) && !el.closest(".o_tecbase_column") && el.scrollWidth > el.clientWidth + 1));
    if (cut.length) {
        throw new Error(`${where}: cut or past the side: ${cut.map((el) => el.innerText.trim().slice(0, 40)).join(", ")}`);
    }
    if (window.innerWidth < 768 && new Set(shown.map((el) => Math.round(el.getBoundingClientRect().left))).size > 1) {
        throw new Error(`${where}: the panels are not in one column on a phone`);
    }
}

/** A click on the view button of a type: a button on a wide screen, an item of the views' menu on a phone. */
async function viewButton(where, type, name) {
    const action = odoo.__WOWL_DEBUG__.root.env.services.action;
    const button = document.querySelector(`.o_switch_view.o_${type}`);
    if (button) {
        button.click();
    } else {
        document.querySelector(".o_cp_switch_buttons .btn").click();
        await loggedWait("views menu", () => document.querySelector(".o_cp_switch_buttons .dropdown-item, .o-dropdown--menu.o_cp_switch_buttons .dropdown-item"), { timeout: 5000 });
        [...document.querySelectorAll(".o-dropdown--menu .dropdown-item")].find((item) => item.innerText.trim() === name).click();
    }
    // A view that loads its data first (the Dashboard asks for its panels) comes later than one paint on a busy machine.
    await loggedWait("view type", () => action.currentController?.view?.type === type, { timeout: 10000 }).catch(() => {});
    await check(`${where}, ${name}`, () => (action.currentController?.view?.type === type ? undefined : action.currentController?.view?.type));
}

export function noCut(where, what) {
    const cut = cutFailures(document.querySelector(what));
    if (cut.length) {
        throw new Error(`${where}: ${cut.join("\n")}`);
    }
}

registry.category("web_tour.tours").add("tecbase_screens", {
    steps: () => {
        const dark = Boolean(document.querySelector("[href*='web.assets_web_dark'], [src*='web.assets_web_dark']"));
        const mode = dark ? "Dark" : "Light";
        const size = `${window.innerWidth}x${window.innerHeight}`;
        const wrong = [];
        return [
            {
                content: `the page is in the mode the test asks for (${mode})`,
                trigger: ".o_main_navbar",
                run() {
                    if (dark !== (window.tecbaseScreen?.mode === "dark")) {
                        throw new Error(`the test asks for "${window.tecbaseScreen?.mode}" but the page is in ${mode}`);
                    }
                },
            },
            ...(window.tecbaseScreen?.menus || []).map(({ id, name, title, button, click, chosen, measures, dashboard, addLine, effect }) => ({
                content: `${name} at ${size} in ${mode}`,
                trigger: ".o_main_navbar",
                timeout: 30000,
                async run() {
                    const where = `${name} at ${size} in ${mode}`;
                    const env = odoo.__WOWL_DEBUG__.root.env;
                    const before = env.services.action.currentController;
                    const menu = env.services.menu.getMenu(id);
                    let target;
                    try {
                        ({ target } = await env.services.action.loadAction(menu.actionID));
                        await env.services.menu.selectMenu(id);
                    } catch (error) {
                        throw new Error(`${where}: the screen did not open: ${error.message}`);
                    }
                    // A menu that opens only a dialog (Sales Details): check the dialog, and close it before the next menu.
                    if (target === "new") {
                        await check(where, () => (document.querySelector(DIALOG) ? undefined : "no dialog"), DIALOG);
                        document.querySelector(".modal .btn-close").click();
                        await waitUntil(() => !document.querySelector(".modal"), { timeout: 5000 });
                        return;
                    }
                    // A failed load can leave the page on another screen with no dialog yet: the menu's action must show.
                    await check(where, () => {
                        const shown = env.services.action.currentController?.action;
                        // A server action (Replenishment) shows the action it returns: a new screen is enough.
                        const server = menu.actionModel === "ir.actions.server" && env.services.action.currentController !== before;
                        return server || shown?.id === menu.actionID ? undefined : String(shown?.name);
                    });
                    if (!menu.children.length) { // CRM > Configuration has an action, but a menu with sub-menus opens none
                        checkTitle(where, env.services.menu.getMenu(menu.appID).name, title || menu.name);
                        checkTopBar(where);
                        checkNewButton(where, button);
                        const name = document.querySelector(".o_control_panel .o_last_breadcrumb_item");
                        if (window.innerWidth < 768 && name?.checkVisibility({ visibilityProperty: true })) { // run 8 F21: the title bar shows it whole
                            throw new Error(`${where}: the page's name shows beside the buttons too: "${name.innerText}"`);
                        }
                    }
                    // A report menu opens as a Dashboard (run 8b D4): Odoo's graph and pivot, those its action has, open by their buttons, and the Dashboard comes back.
                    if (dashboard) {
                        await checkDashboard(where, dashboard);
                        if (document.querySelector(".o_tecbase_choice")) {
                            await checkSessionChoice(where);
                        }
                        const { views = [] } = env.services.action.currentController?.action || {};
                        if (views.some(([, view]) => view === "dashboard")) { // not the tills' board: its panels stand above its till cards (run 8b T-5)
                            const list = document.querySelector(".o_tecbase_tabs") ? [["list", "List"]] : []; // the stock page: Odoo's list one click away (run 8b D8)
                            for (const [type, label] of [["graph", "Graph"], ["pivot", "Pivot"], ...list]) {
                                if (views.some(([, view]) => view === type)) {
                                    await viewButton(where, type, label);
                                }
                            }
                            await viewButton(where, "dashboard", "Dashboard");
                            await checkDashboard(`${where}, back`, dashboard);
                        }
                    }
                    if (window.innerWidth >= 1366) {
                        checkSides(where);
                        const { action: shown, view } = env.services.action.currentController || {};
                        if (view && view.type !== "list" && shown?.views?.some(([, type]) => type === "list")) { // the pipeline opens as a board
                            await env.services.action.switchView("list");
                            await check(`${where}, list`, () => undefined);
                        }
                        checkName(where);
                        checkCells(where);
                        checkFrame(where);
                    }
                    checkAddLine(where, addLine);
                    if (effect) {
                        checkEffect(where);
                    }
                    // A choice on the screen that has its own look: the Stock report's chosen warehouse, a ticked row, an open search menu.
                    if (click) {
                        await waitUntil(() => document.querySelector(click), { timeout: 5000 });
                        document.querySelector(click).click();
                        await waitUntil(() => document.querySelector(chosen), { timeout: 5000 });
                        await check(`${where}, ${chosen}`, () => undefined);
                        if (chosen === ".o_search_bar_menu .selected") {
                            checkTicks(where, ".o_search_bar_menu");
                        }
                    }
                    // The pivot view of the menu's action, too: its styles come from the lazy bundle (review round 1, F2).
                    const action = env.services.action.currentController?.action;
                    if (action?.views?.some(([, type]) => type === "pivot")) {
                        await env.services.action.switchView("pivot");
                        await check(`${where}, pivot`, () => {
                            const shown = env.services.action.currentController?.view?.type;
                            return shown === "pivot" ? undefined : shown;
                        });
                        if (measures) { // run 8 F47: the tick of its Measures menu
                            document.querySelector(".o_report_measures").click();
                            await waitUntil(() => document.querySelector(".o-dropdown--menu .selected"), { timeout: 5000 });
                            checkTicks(`${where}, Measures`, ".o-dropdown--menu");
                            document.querySelector(".o_report_measures").click();
                        }
                    }
                },
            })),
            // The Settings page of each app (run 8 T-7), then its search and its list of the apps.
            ...(window.tecbaseScreen?.settings || []).map(({ id, name, app }) => ({
                content: `${name} at ${size} in ${mode}`,
                trigger: ".o_main_navbar",
                timeout: 30000,
                async run() {
                    const where = `${name} at ${size} in ${mode}`;
                    const { action, menu } = odoo.__WOWL_DEBUG__.root.env.services;
                    await menu.selectMenu(id);
                    await check(where, () => (action.currentController?.action.id === menu.getMenu(id).actionID ? undefined : String(action.currentController?.action.name)));
                    await checkSettings(where, app);
                },
            })),
            ...(window.tecbaseScreen?.settings?.length ? [{
                content: `the search and the app list of the Settings page at ${size} in ${mode}`,
                trigger: ".o_tecbase_settings_side",
                timeout: 30000,
                async run() {
                    const where = `the search of the Settings page at ${size} in ${mode}`;
                    const heads = () => [...document.querySelectorAll(".settingSearchHeader")].filter((el) => el.checkVisibility());
                    await searchSettings("Recurring Revenues", () => heads().length);
                    if (heads().map((el) => el.innerText.trim()).join() !== "CRM" || !heads()[0].querySelector("img").src.endsWith("/img/apps/crm.svg")) {
                        throw new Error(`${where}: a setting of CRM is under "${heads().map((el) => el.innerText.trim())}"`);
                    }
                    await check(where, () => undefined);
                    // Run 8 F39: each app's icon is whole, the till's too, whose shop stays in view.
                    await searchSettings("currency", () => heads().some((el) => el.innerText.trim() === "Point of Sale"));
                    for (const icon of heads().map((el) => el.querySelector("img"))) {
                        icon.scrollIntoView({ block: "center" });
                        const { left, bottom, width } = icon.getBoundingClientRect();
                        if (document.elementFromPoint(left + width / 2, bottom - 1) !== icon) {
                            throw new Error(`${where}: the icon of "${icon.parentElement.innerText.trim()}" is covered at its lower side`);
                        }
                    }
                    await searchSettings("no such setting", () => document.querySelector(".settings .o_view_nocontent")?.checkVisibility());
                    await check(`${where}, no result`, () => undefined);
                    document.querySelector(".o_tecbase_settings_app").click();
                    await waitUntil(() => document.querySelector(".o_tecbase_settings_apps [data-key=crm]"), { timeout: 5000 });
                    await check(`the app list of the Settings page at ${size} in ${mode}`, () => undefined);
                    checkTicks(`the app list of the Settings page at ${size} in ${mode}`, ".o_tecbase_settings_apps"); // run 8 N11
                    document.querySelector(".o_tecbase_settings_apps [data-key=crm]").click();
                    await waitUntil(() => document.querySelector(".o_tecbase_settings_app").innerText.trim() === "CRM", { timeout: 5000 });
                    await waitUntil(() => document.querySelectorAll(".settings .app_settings_block").length === 1, { timeout: 2000 }); // the search is out
                    await animationsEnd();
                    await checkSettings(`the app list of the Settings page at ${size} in ${mode}`, "CRM");
                },
            }] : []),
            // The measurement of every list (run 8 T-2). One run names every wrong list: the failures wait for the last step.
            ...(window.tecbaseScreen?.lists || []).map(({ id, name }) => ({
                content: `${name} at ${size}`,
                trigger: ".o_main_navbar",
                timeout: 60000,
                async run() {
                    const where = `${name} at ${size}`;
                    await measureList(where, id).catch(({ message }) => {
                        wrong.push(message.startsWith(where) ? message : `${where}: ${message}`);
                        document.querySelector(".modal .btn-close")?.click(); // an error dialog covers the next list
                    });
                },
            })),
            {
                content: "every list is measured, and none is wrong",
                trigger: ".o_main_navbar",
                run() {
                    if (wrong.length) {
                        throw new Error(`${wrong.length} lists are wrong:\n${wrong.join("\n")}`);
                    }
                },
            },
            // A record's form, full page (run 4 D19: the quotation's "Tax Excl.").
            ...(window.tecbaseScreen?.records || []).map(({ name, model, id, edit, view }) => ({
                content: `${name} at ${size} in ${mode}`,
                trigger: ".o_main_navbar",
                timeout: 30000,
                async run() {
                    const where = `${name} at ${size} in ${mode}`;
                    const env = odoo.__WOWL_DEBUG__.root.env;
                    await env.services.action.doAction({ type: "ir.actions.act_window", res_model: model, res_id: id, views: [[view || false, "form"]] });
                    await check(where, () => {
                        const shown = env.services.action.currentController;
                        const { resModel, resId } = shown?.props || {};
                        return shown?.view?.type === "form" && resModel === model && resId === id ? undefined : `${shown?.view?.type} ${resModel} ${resId}`;
                    });
                    checkTitle(where, env.services.menu.getCurrentApp().name, env.services.action.currentController.displayName);
                    checkRecord(where, model);
                    checkCategory(where);
                    if (window.tecbaseScreen.brand) { // a tab holds its fields only while it is open
                        for (const tab of document.querySelectorAll(".o_form_view .o_notebook .nav-link:not(.active)")) {
                            tab.click();
                            await waitUntil(() => tab.classList.contains("active"), { timeout: 5000 });
                            await check(`${where}, ${tab.innerText.trim()}`, () => undefined);
                        }
                    }
                    if (edit && window.innerWidth >= 1366) {
                        await checkEdit(where);
                    }
                    // An order, an invoice or an expense in the Pop-up too (run 8a F40): its lines have less room than on the page. Without tecbase_form_dialog the row opens the page.
                    if (window.innerWidth >= 1366 && document.querySelector(PARTS)) {
                        await env.services.action.doAction({ type: "ir.actions.act_window", name, res_model: model, domain: [["id", "=", id]], views: [[false, "list"], [false, "form"]] });
                        await waitUntil(() => document.querySelector(".o_list_view .o_data_row .o_tecbase_name"), { timeout: 10000 });
                        document.querySelector(".o_list_view .o_data_row .o_tecbase_name").click();
                        await waitUntil(() => document.querySelector(`.o_form_view :is(${PARTS})`), { timeout: 10000 });
                        await animationsEnd();
                        await new Promise((resolve) => setTimeout(resolve, 300)); // the columns take their width again when the chatter is there
                        checkRecord(`${where}, from its list`, model);
                        checkCategory(`${where}, from its list`);
                        if (edit) {
                            await checkEdit(`${where}, from its list`);
                        }
                        const close = document.querySelector(".modal .btn-close");
                        if (close) {
                            close.click();
                            await waitUntil(() => !document.querySelector(".modal"), { timeout: 5000 });
                        }
                    }
                },
            })),
            // A dialog over a record's form (run 8a T-3): a wizard or a question. Its text, and no button or field that is cut.
            ...(window.tecbaseScreen?.dialogs || []).map(({ name, model, id, button }) => ({
                content: `${name} at ${size} in ${mode}`,
                trigger: ".o_main_navbar",
                timeout: 30000,
                async run() {
                    const where = `${name} at ${size} in ${mode}`;
                    await odoo.__WOWL_DEBUG__.root.env.services.action.doAction({ type: "ir.actions.act_window", res_model: model, res_id: id, views: [[false, "form"]] });
                    const more = ".o_statusbar_buttons .dropdown-toggle"; // the phone has the other buttons in a menu
                    await waitUntil(() => document.querySelector(`${button}, ${more}`), { timeout: 10000 });
                    await animationsEnd();
                    noCut(where, ".o_form_view");
                    if (!document.querySelector(button)) {
                        document.querySelector(more).click();
                        await waitUntil(() => document.querySelector(button), { timeout: 5000 });
                    }
                    document.querySelector(button).click();
                    await waitUntil(() => document.querySelector(".modal .modal-footer .btn"), { timeout: 10000 });
                    await check(where, () => undefined, ".modal");
                    noCut(where, ".modal");
                    document.querySelector(".modal :is(.btn-close, [data-icon=arrow_back])").click();
                    await waitUntil(() => !document.querySelector(".modal"), { timeout: 5000 });
                },
            })),
            // A record's report that is no view (run 7 T-2: stock's forecast, traceability and allocation reports).
            ...(window.tecbaseScreen?.reports || []).map(({ name, action, model, id }) => ({
                content: `${name} at ${size} in ${mode}`,
                trigger: ".o_main_navbar",
                timeout: 30000,
                async run() {
                    const { services } = odoo.__WOWL_DEBUG__.root.env;
                    await services.action.doAction(action, { additionalContext: { active_model: model, active_id: id, active_ids: [id] } });
                    await check(`${name} at ${size} in ${mode}`, () => {
                        const shown = services.action.currentController?.action;
                        return shown?.id === action ? undefined : String(shown?.name);
                    });
                },
            })),
        ];
    },
});
