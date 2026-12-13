/** True when the screen has text or a chart. */
export function hasContent(screen) {
    const content = screen?.querySelector(".o_content") || screen;
    return Boolean(content?.innerText.trim() || content?.querySelector("canvas"));
}

/** Waits up to `timeout` ms for `getScreen()` to have content; returns whether it did. */
export async function waitForContent(getScreen, timeout = 5000) {
    const end = Date.now() + timeout;
    while (!hasContent(getScreen())) {
        if (Date.now() >= end) {
            return false;
        }
        await new Promise((resolve) => setTimeout(resolve, 50));
    }
    return true;
}
