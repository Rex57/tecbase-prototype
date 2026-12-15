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

/** Waits until every fade or other animation in `doc` has ended: a text is half drawn before that. An endless one (a spinner) is not waited for. */
export async function animationsEnd(doc = document) {
    const running = () => doc.getAnimations().filter((a) => a.playState === "running" && a.effect.getComputedTiming().endTime !== Infinity);
    for (let fades = running(); fades.length; fades = running()) {
        await Promise.allSettled(fades.map((a) => a.finished));
    }
}
