import { expect, getFixture, test } from "@odoo/hoot";
import { enableTransitions } from "@odoo/hoot-mock";
import { contrastFailures, hoverFailures } from "@tecbase/../tests/contrast";

/** One text on a background, in the test's fixture. */
function text(style, { bg = "#ffffff", disabled = false } = {}) {
    const box = document.createElement("div");
    box.style.background = bg;
    box.innerHTML = disabled ? `<button disabled style="${style}">Tax Excl.</button>` : `<span style="${style}">Tax Excl.</span>`;
    getFixture().appendChild(box);
    return box;
}

test("dark text on a dark background fails, with the element and both colours", () => {
    const box = text("color: #1f2937", { bg: "#111827" });
    const failures = contrastFailures(box);
    expect(failures).toHaveLength(1);
    expect(failures[0]).toMatch(/span/);
    expect(failures[0]).toMatch(/Tax Excl\./);
    expect(failures[0]).toMatch(/rgb\(31, 41, 55\)/);
    expect(failures[0]).toMatch(/rgb\(17, 24, 39\)/);
});

test("the same text on a light background passes", () => {
    expect(contrastFailures(text("color: #1f2937", { bg: "#ffffff" }))).toEqual([]);
});

test("a background from an ancestor counts, through a transparent box", () => {
    const outer = document.createElement("div");
    outer.style.background = "#111827";
    outer.appendChild(text("color: #1f2937", { bg: "transparent" }));
    getFixture().appendChild(outer);
    expect(contrastFailures(outer)).toHaveLength(1);
});

test("disabled text is not checked", () => {
    expect(contrastFailures(text("color: #1f2937", { bg: "#111827", disabled: true }))).toEqual([]);
});

test("the sample data of an empty view is not checked", () => {
    const box = text("color: #1f2937; opacity: .1", { bg: "#111827" });
    box.classList.add("o_view_sample_data");
    expect(contrastFailures(box)).toEqual([]);
});

test("a zero-width space is no text", () => {
    const box = text("color: #a0a0a0");
    box.firstChild.textContent = "\u200b";
    expect(contrastFailures(box)).toEqual([]);
});

test("hidden text is not checked", () => {
    expect(contrastFailures(text("color: #1f2937; display: none", { bg: "#111827" }))).toEqual([]);
});

// #949494 on white is 3.03:1; #a0a0a0 on white is 2.63:1 (WCAG relative luminance).
test("large text passes at 3:1 and fails below it", () => {
    for (const size of ["font-size: 24px", "font-size: 18.66px; font-weight: 700"]) {
        expect(contrastFailures(text(`color: #949494; ${size}`))).toEqual([]);
        expect(contrastFailures(text(`color: #a0a0a0; ${size}`))).toHaveLength(1);
    }
});

// #767676 at opacity .5 on white draws as #bbbbbb, 1.88:1 (review F8).
test("the opacity of the text and of its ancestors counts", () => {
    expect(contrastFailures(text("color: #767676; opacity: .5"))).toHaveLength(1);
    const box = text("color: #767676");
    box.style.opacity = ".5";
    expect(contrastFailures(box)).toHaveLength(1);
});

test("normal text needs 4.5:1: 3:1 fails", () => {
    expect(contrastFailures(text("color: #949494; font-size: 14px"))).toHaveLength(1);
    // #767676 on white is 4.54:1
    expect(contrastFailures(text("color: #767676; font-size: 14px"))).toEqual([]);
});

/** A white button whose text gets this colour under the mouse, with a fade. */
function button(hover, { wrap = (rule) => rule } = {}) {
    const box = document.createElement("div");
    box.innerHTML = `<style>.test-item { background: #ffffff; color: #1f2937; transition: color 1s; } ${wrap(`.test-item:hover { color: ${hover}; }`)}</style><button class="btn test-item">Active</button>`;
    getFixture().appendChild(box);
    return box;
}

test("an item whose text is under the bar with the mouse on it fails", () => {
    const box = button("#a0a0a0");
    expect(contrastFailures(box)).toEqual([]);
    const failures = hoverFailures(box);
    expect(failures).toHaveLength(1);
    expect(failures[0]).toMatch(/^hover on button\.btn\.test-item: .*"Active": rgb\(160, 160, 160\)/);
});

test("a fade to the hover colour counts with its last colour, and leaves none behind", () => {
    enableTransitions(); // Hoot turns them off
    const box = button("#a0a0a0");
    expect(contrastFailures(box)).toEqual([]);
    expect(hoverFailures(box)).toHaveLength(1);
    expect(getComputedStyle(box.querySelector("button")).color).toBe("rgb(31, 41, 55)");
});

test("a :hover rule inside @media counts", () => {
    expect(hoverFailures(button("#a0a0a0", { wrap: (rule) => `@media (min-width: 1px) { ${rule} }` }))).toHaveLength(1);
});

test("an item that stays readable with the mouse on it passes", () => {
    expect(hoverFailures(button("#111827"))).toEqual([]);
});

test("the hover of an ancestor counts", () => {
    const box = button("#111827");
    box.className = "test-row";
    box.firstChild.textContent += ".test-row:hover .test-item { color: #a0a0a0; }";
    expect(hoverFailures(box)).toHaveLength(1);
});

test("no class and no style stay after the hover check", () => {
    const styles = document.querySelectorAll("style").length;
    const box = button("#a0a0a0");
    hoverFailures(box);
    expect(document.querySelectorAll(".tb-hover")).toHaveLength(0);
    expect(document.querySelectorAll("style")).toHaveLength(styles + 1);
    expect(getComputedStyle(box.querySelector("button")).color).toBe("rgb(31, 41, 55)");
});

// Bootstrap's table cell: its state is an inset shadow over the cell's own background.
test("an inset shadow that fills the cell is its background", () => {
    const cell = (shadow) => text(`display: block; color: #e7edf6; background: #172130; box-shadow: ${shadow}`);
    expect(contrastFailures(cell("inset 0 0 0 9999px #c6d2e8"))).toHaveLength(1);
    expect(contrastFailures(cell("inset 0 0 0 9999px #243f68"))).toEqual([]);
    expect(contrastFailures(cell("inset 0 0 0 1px #c6d2e8"))).toEqual([]); // a border, not a background
});

// Odoo's dropdown.scss: the background of the item under the mouse shows only with the class that Odoo gives it.
test("a menu item is measured with the focus class, and keeps it only when it had it", () => {
    const box = button("#1f2937");
    const [style, item] = box.children;
    style.textContent += ".test-item.btn:hover { background: #1f2937; } .test-item.btn:not(.focus) { background: #ffffff !important; }";
    expect(hoverFailures(box)).toEqual([]);
    item.classList.add("o-navigable");
    expect(hoverFailures(box)).toHaveLength(1);
    expect(item).not.toHaveClass("focus");
    item.classList.add("focus");
    hoverFailures(box);
    expect(item).toHaveClass("focus");
});

test("two rows that differ only inside are two kinds", () => {
    const box = button("#111827");
    box.innerHTML = `<style>.o_data_row:hover { background: #c6d2e8; } .test-late { color: #b42318; } .test-today { color: #b54708; }</style>
        <div class="o_data_row"><b class="test-none">Open</b></div><div class="o_data_row"><b class="test-late">Late</b></div><div class="o_data_row"><b class="test-today">Today</b></div>`;
    expect(hoverFailures(box)).toHaveLength(2);
});
