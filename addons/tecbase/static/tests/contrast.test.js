import { expect, getFixture, test } from "@odoo/hoot";
import { contrastFailures } from "@tecbase/../tests/contrast";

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
