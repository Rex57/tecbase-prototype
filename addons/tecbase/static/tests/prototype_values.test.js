import { expect, getFixture, test } from "@odoo/hoot";
import { VALUES, valueFailures } from "@tecbase/../tests/prototype_values";

const ROW = { part: "test button", selector: ".test-value", light: { "background-color": "#fff" }, dark: { "background-color": "#172130" } };

function button(css) {
    const box = document.createElement("div");
    box.innerHTML = `<style>.test-value { background: #ffffff; } ${css}</style><button class="test-value">Save</button>`;
    getFixture().appendChild(box);
    return box;
}

test("a part with the prototype's value passes, in its own mode only", () => {
    const box = button("");
    expect(valueFailures([ROW], "light", box)).toEqual([]);
    expect(valueFailures([ROW], "dark", box)).toEqual(["test button: background-color is rgb(255, 255, 255), the prototype's is #172130"]);
});

test("a part that is not on the page, or is hidden, fails with its name", () => {
    expect(valueFailures([ROW], "light", getFixture())).toEqual(["test button: not on the page (.test-value)"]);
    expect(valueFailures([ROW], "light", button(".test-value { display: none; }"))).toEqual(["test button: not on the page (.test-value)"]);
});

test("a state is read with its own rules, and leaves nothing behind", () => {
    const box = button(".test-value:hover { background: #f0f3f6; } .test-value:active { scale: .97; } .test-value:focus-visible { background: #205ad2; } .test-value:disabled { background: #e9edf3; }");
    const row = (state, same) => ({ part: "test button", selector: ".test-value", state, same });
    expect(valueFailures([
        row("hover", { "background-color": "#f0f3f6", scale: "none" }),
        row("pressed", { "background-color": "#f0f3f6", scale: "0.97" }), // the mouse is on a pressed button
        row("focus", { "background-color": "#205ad2" }),
        row("disabled", { "background-color": "#e9edf3" }),
        row(undefined, { "background-color": "#fff", scale: "none" }),
    ], "light", box)).toEqual([]);
    expect(valueFailures([row("pressed", { scale: "none" })], "light", box)).toEqual(["test button, pressed: scale is 0.97, the prototype's is none"]);
    expect(box.querySelector("button").outerHTML).toBe('<button class="test-value">Save</button>');
});

test("each row of the table names its part, its screen and its source, and gives a value in each mode", () => {
    for (const { part, screen, selector, source, same, light, dark } of VALUES) {
        expect(Boolean(part && screen && selector && source)).toBe(true, { message: part });
        expect(Boolean(same || (light && dark))).toBe(true, { message: part });
    }
});
