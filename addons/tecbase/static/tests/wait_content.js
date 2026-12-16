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

/** One line for each button or field of `root` that is cut at a side (past the screen's edge, or the text of a button or a choice), and for a dialog or a record's sheet that can be moved sideways. */
export function cutFailures(root = document.body) {
    const wide = [...root.querySelectorAll(".modal-content, .o_form_sheet")]
        .filter((el) => el.scrollWidth > el.clientWidth + 1)
        .map((el) => `${el.className}: ${el.scrollWidth} px in ${el.clientWidth}`);
    const cut = [...root.querySelectorAll(".btn, .o_input")]
        .filter((el) => el.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && !el.closest(".o_list_renderer, .o-mail-Chatter-topbar, .o_input .o_input"))
        .filter((el) => {
            const { left, right, width } = el.getBoundingClientRect();
            return width && (left < -1 || right > window.innerWidth + 1 || (el.matches(".btn, .o_field_many2one input, .o_field_selection input") && el.scrollWidth > el.clientWidth + 1));
        })
        .map((el) => `${el.tagName.toLowerCase()}.${[...el.classList].slice(0, 3).join(".")} "${(el.innerText || el.value || "").trim().slice(0, 30)}" is cut`);
    return [...wide, ...cut];
}

/** Waits until every fade or other animation in `doc` has ended: a text is half drawn before that. An endless one (a spinner) is not waited for. */
export async function animationsEnd(doc = document) {
    const running = () => doc.getAnimations().filter((a) => a.playState === "running" && a.effect.getComputedTiming().endTime !== Infinity);
    for (let fades = running(); fades.length; fades = running()) {
        await Promise.allSettled(fades.map((a) => a.finished));
    }
}
