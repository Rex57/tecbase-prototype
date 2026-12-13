import { expect, getFixture, test } from "@odoo/hoot";
import { waitForContent } from "@tecbase/../tests/wait_content";

function screen() {
    const box = document.createElement("div");
    getFixture().appendChild(box);
    return box;
}

test("a screen that stays empty fails after the wait", async () => {
    const box = screen();
    expect(await waitForContent(() => box, 300)).toBe(false);
});

test("a screen with content after 1 s passes", async () => {
    const box = screen();
    setTimeout(() => (box.innerHTML = "<div class='o_content'>Quotations</div>"), 1000);
    expect(await waitForContent(() => box)).toBe(true);
});
