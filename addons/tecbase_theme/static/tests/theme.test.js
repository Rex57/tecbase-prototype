import { expect, getFixture, test } from "@odoo/hoot";

test("DM Sans is the web client's text font", () => {
    expect(getComputedStyle(getFixture()).fontFamily).toMatch(/^"DM Sans"/);
});

test("the primary colour is the TecBase blue", () => {
    expect(getComputedStyle(document.body).getPropertyValue("--primary").trim().toLowerCase()).toBe("#205ad2");
});
