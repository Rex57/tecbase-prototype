// The contrast check of the screen tours (run 6, D4): visible text under WCAG AA fails.
// 4.5:1, or 3:1 for large text (24 px, or 18.66 px bold); disabled and hidden text are not checked. Also with the mouse
// on each item that a user points at (run 7 review 2).

const DISABLED = ":disabled, [disabled], [aria-disabled='true'], .disabled, .o_disabled";
const POINTED = ".btn, .dropdown-item, .o-dropdown-item, .list-group-item, .o_data_row, a"; // what a user points at
const HOVER = "tb-hover"; // stands for the mouse
const PRESSED = "tb-active"; // stands for the mouse button held down
const FOCUSED = "tb-focus-visible"; // stands for the keyboard's focus
const SAMPLE = ".o_view_sample_data"; // Odoo's faded made-up records behind an empty view's help: decoration, not content
const VISIBLE = { opacityProperty: true, visibilityProperty: true };
const canvas = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
const parsed = new Map();

/** Any CSS colour as [r, g, b, a] (a from 0 to 1), through a canvas: it reads rgb(), color(), oklch() alike. */
export function rgba(css) {
    if (!parsed.has(css)) {
        canvas.clearRect(0, 0, 1, 1);
        canvas.fillStyle = "#000";
        canvas.fillStyle = css;
        canvas.fillRect(0, 0, 1, 1);
        const [r, g, b, a] = canvas.getImageData(0, 0, 1, 1).data;
        parsed.set(css, [r, g, b, a / 255]);
    }
    return parsed.get(css);
}

/** The colour `top` gives when drawn over the opaque colour `under`. */
function over([r, g, b, a], under) {
    return [r * a + under[0] * (1 - a), g * a + under[1] * (1 - a), b * a + under[2] * (1 - a), 1];
}

/** The colours of node's inset shadows that fill it, the top one first: Bootstrap draws a table cell's state so. */
function fills(node, { boxShadow }) {
    if (!boxShadow.includes("inset")) {
        return [];
    }
    const { width, height } = node.getBoundingClientRect();
    return boxShadow.split(/,(?![^(]*\))/).flatMap((shadow) => {
        const [, colour, spread] = shadow.match(/^(.*\S) 0px 0px \S+ (\S+)px inset$/) || [];
        return colour && spread * 2 >= Math.min(width, height) ? [rgba(colour.trim())] : [];
    });
}

/** The opaque background behind el (its own and its ancestors' colours, from the page down); null under an image. */
function background(el) {
    const layers = [];
    for (let node = el; node; node = node.parentElement) {
        const style = getComputedStyle(node);
        layers.push(...fills(node, style)); // they lie over the node's own background
        if (layers.some((layer) => layer[3] === 1)) {
            break;
        }
        if (style.backgroundImage !== "none") {
            return null;
        }
        layers.push(rgba(style.backgroundColor));
        if (layers.at(-1)[3] === 1) {
            break;
        }
    }
    return layers.reverse().reduce((under, layer) => over(layer, under), [255, 255, 255, 1]);
}

function luminance([r, g, b]) {
    const [R, G, B] = [r, g, b].map((v) => {
        v /= 255;
        return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * R + 0.7152 * G + 0.0722 * B;
}

const css = ([r, g, b]) => `rgb(${Math.round(r)}, ${Math.round(g)}, ${Math.round(b)})`;

function describe(el) {
    const classes = [...el.classList].filter((c) => c !== HOVER).slice(0, 3).map((c) => "." + c).join("");
    return el.tagName.toLowerCase() + (el.id ? "#" + el.id : "") + classes;
}

/** One line for each visible text in root whose contrast is under the WCAG AA bar. */
export function contrastFailures(root = document.body) {
    const failures = [];
    for (const el of [root, ...root.querySelectorAll("*")]) {
        const own = [...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE).map((n) => n.textContent).join("").replace(/\u200b/g, "").trim(); // a zero-width space draws nothing
        if (!own || el.closest(DISABLED) || el.closest(SAMPLE) || !el.checkVisibility(VISIBLE)) {
            continue;
        }
        const style = getComputedStyle(el);
        const bg = background(el);
        if (!bg) {
            continue; // text over a picture or a gradient: no single colour to measure
        }
        const [r, g, b, a] = rgba(style.color);
        let alpha = a; // the text's opacity: its colour's alpha times the opacity of el and each ancestor
        for (let node = el; node; node = node.parentElement) {
            alpha *= parseFloat(getComputedStyle(node).opacity);
        }
        const fg = over([r, g, b, alpha], bg);
        const [light, dark] = [luminance(fg), luminance(bg)].sort((a, b) => b - a);
        const ratio = (light + 0.05) / (dark + 0.05);
        const size = parseFloat(style.fontSize);
        const large = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700);
        const needed = large ? 3 : 4.5;
        if (ratio < needed) {
            failures.push(`${describe(el)} "${own.slice(0, 40)}": ${css(fg)} on ${css(bg)} is ${ratio.toFixed(2)}:1, needs ${needed}:1`);
        }
    }
    return failures;
}

const ready = new WeakSet(); // the style sheets whose state rules match the classes too
const STATE = /(?<!\\):(hover|active|focus-visible)(?![\w-])/g;

/** Lets each :hover, :active and :focus-visible rule match its class too. ":is(:hover, .x)" weighs as much as ":hover", so the cascade stays. */
function statesByClass(rules) {
    for (const rule of rules) {
        if (rule.selectorText?.match(STATE)) {
            rule.selectorText = rule.selectorText.replace(STATE, ":is(:$1, .tb-$1)");
        }
        statesByClass(rule.cssRules || []); // @media and the like
    }
}

/** The states can be given by class in doc, with no fade; returns the function that ends it. */
function stateClasses(doc) {
    for (const sheet of doc.styleSheets) {
        if (!ready.has(sheet) && (!sheet.href || sheet.href.startsWith(location.origin))) { // another site's rules cannot be read
            statesByClass(sheet.cssRules);
            ready.add(sheet);
        }
    }
    const still = doc.createElement("style"); // no colour in the middle of a fade
    still.textContent = "*, ::before, ::after { transition: none !important; }";
    doc.head.append(still);
    return () => {
        getComputedStyle(doc.body).color; // the colours without the state are back before the fades are
        still.remove();
    };
}

/** el and its ancestors: the mouse is on them too. */
function lineage(el) {
    const line = [];
    for (let node = el; node; node = node.parentElement) {
        line.push(node);
    }
    return line;
}

/** Runs read() with el at rest (no state), or in the state "hover", "pressed", "focus", "typing", "checked" or "disabled". */
export function inState(el, state, read) {
    const end = stateClasses(el.ownerDocument);
    const classes = { hover: [HOVER], pressed: [HOVER, PRESSED] }[state] || [];
    const property = ["checked", "disabled"].includes(state) && state;
    const before = property && el[property];
    const entry = state === "hover" && el.closest(".o-navigable:not(.focus)"); // Odoo's menus give the item under the mouse this class
    entry && entry.classList.add("focus");
    lineage(el).forEach((node) => node.classList.add(...classes));
    el.classList.toggle(FOCUSED, state === "focus");
    if (property) {
        el[property] = true;
    }
    if (state === "typing") {
        el.focus();
    }
    try {
        read();
    } finally {
        if (property) {
            el[property] = before;
        }
        if (state === "typing") {
            el.blur();
        }
        el.classList.remove(FOCUSED);
        lineage(el).forEach((node) => node.classList.remove(...classes));
        entry && entry.classList.remove("focus");
        end();
    }
}

/** One line for each text under the bar in an item of root that has the mouse on it; one item of each kind. */
export function hoverFailures(root = document.body) {
    const end = stateClasses(root.ownerDocument);
    const failures = [];
    const kinds = new Set();
    for (const item of root.querySelectorAll(POINTED)) {
        const style = getComputedStyle(item);
        if (item.closest(DISABLED) || style.pointerEvents === "none" || !item.checkVisibility(VISIBLE)) {
            continue;
        }
        const inside = new Set(Array.from(item.querySelectorAll("*"), (el) => el.getAttribute("class")));
        const kind = [item.tagName, item.className, background(item), style.color, ...inside].join("|");
        if (kinds.has(kind)) {
            continue;
        }
        kinds.add(kind);
        const under = lineage(item);
        const entry = item.closest(".o-navigable:not(.focus)"); // Odoo's menus give the item under the mouse this class
        entry?.classList.add("focus");
        under.forEach((node) => node.classList.add(HOVER));
        failures.push(...contrastFailures(item).map((failure) => `hover on ${describe(item)}: ${failure}`));
        under.forEach((node) => node.classList.remove(HOVER));
        entry?.classList.remove("focus");
    }
    end();
    return failures;
}
