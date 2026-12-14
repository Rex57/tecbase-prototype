// The contrast check of the screen tours (run 6, D4): visible text under WCAG AA fails.
// 4.5:1, or 3:1 for large text (24 px, or 18.66 px bold); disabled and hidden text are not checked.

const DISABLED = ":disabled, [disabled], [aria-disabled='true'], .disabled, .o_disabled";
const SAMPLE = ".o_view_sample_data"; // Odoo's faded made-up records behind an empty view's help: decoration, not content
const canvas = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
const parsed = new Map();

/** Any CSS colour as [r, g, b, a] (a from 0 to 1), through a canvas: it reads rgb(), color(), oklch() alike. */
function rgba(css) {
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

/** The opaque background behind el (its own and its ancestors' colours, from the page down); null under an image. */
function background(el) {
    const layers = [];
    for (let node = el; node; node = node.parentElement) {
        const style = getComputedStyle(node);
        if (style.backgroundImage !== "none") {
            return null;
        }
        const colour = rgba(style.backgroundColor);
        if (colour[3] > 0) {
            layers.push(colour);
            if (colour[3] === 1) {
                break;
            }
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
    const classes = [...el.classList].slice(0, 3).map((c) => "." + c).join("");
    return el.tagName.toLowerCase() + (el.id ? "#" + el.id : "") + classes;
}

/** One line for each visible text in root whose contrast is under the WCAG AA bar. */
export function contrastFailures(root = document.body) {
    const failures = [];
    for (const el of [root, ...root.querySelectorAll("*")]) {
        const own = [...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE).map((n) => n.textContent).join("").replace(/\u200b/g, "").trim(); // a zero-width space draws nothing
        if (!own || el.closest(DISABLED) || el.closest(SAMPLE) || !el.checkVisibility({ opacityProperty: true, visibilityProperty: true })) {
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
