import { queryAllTexts, waitUntil } from "@odoo/hoot-dom";
import { registry } from "@web/core/registry";
import { check, checkBrand, checkTitle, loggedWait, noCut } from "@tecbase/../tests/tours/screens_tour";
import { animationsEnd } from "@tecbase/../tests/wait_content";

// The account pages (run 8 T-10): Profile and Notification settings of the user menu, what they store, and Odoo's own dialogs.
const SIDE = ".o_tecbase_account_side";
const MAIN = ".o_tecbase_account_main";
const PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==";

const fromMenu = (item) => [
    { content: "the user menu", trigger: ".o_user_menu", run: "click" },
    { content: item, trigger: `.o-dropdown--menu .dropdown-item:contains(/^${item}$/)`, run: "click" },
];
const onPage = (page) => ({
    content: `the page ${page}`,
    trigger: `${MAIN} .o_form_renderer`,
    async run() {
        const trail = () => queryAllTexts(".o_tecbase_title_bar li").join(" > ");
        await waitUntil(() => trail() === `Account settings > ${page}`, { timeout: 5000 });
        checkBrand(page);
    },
});
const back = [
    { content: "the way back names the screen before", trigger: `${SIDE} .o_back_button:contains(Back to Contacts)`, run: "click" },
    { content: "the screen before", trigger: ".o_tecbase_title_page:contains(Contacts)" },
];
const BAR = ".o_tecbase_save_bar";
const noBar = { content: "no bar without a change", trigger: `body:not(:has(${BAR})) ${MAIN}` };
const save = { content: "Save", trigger: `${BAR} .btn-primary:contains(/^Save$/)`, run: "click", expectUnloadPage: true };
const name = (value) => ({ content: `the name ${value}`, trigger: `${MAIN} .o_tecbase_field [name=name] input:value(${value})` });

registry.category("web_tour.tours").add("tecbase_profile", {
    steps: () => [
        { trigger: ".o_tecbase_title_page:contains(Contacts)" },
        ...fromMenu("Profile"),
        onPage("Profile"),
        { content: "to the other page by the side", trigger: `${SIDE} button:contains(Notifications)`, run: "click" },
        onPage("Notification settings"),
        ...back,
        ...fromMenu("Notification settings"),
        onPage("Notification settings"),
        noBar,
        // The choices, stored with Save
        { content: "messages go", trigger: `${MAIN} [name=notification_type] .o_select_menu_toggler`, run: "click" },
        { content: "to TecBase", trigger: ".o_select_menu_item:contains(In TecBase)", run: "click" },
        { content: "no sound", trigger: `${MAIN} select[name=sound]`, run: "select off" },
        { content: "no channel", trigger: `${MAIN} select[name=channels]`, run: "select no_notif" },
        save,
        onPage("Notification settings"),
        { content: "stored", trigger: `${MAIN}:has([name=notification_type] input:value(In TecBase)):has(select[name=sound]:value(off)) select[name=channels]:value(no_notif)` },
        noBar,
        // Discard
        { content: "to the Profile", trigger: `${SIDE} button:contains(Profile & appearance)`, run: "click" },
        onPage("Profile"),
        name("Pat Profile"),
        { content: "a wrong name", trigger: `${MAIN} .o_tecbase_field [name=name] input`, run: "edit Wrong Name" },
        { content: "Discard", trigger: `${BAR} .btn-secondary:contains(Discard)`, run: "click" },
        noBar,
        name("Pat Profile"),
        // The name, the picture and the language
        { content: "the new name", trigger: `${MAIN} .o_tecbase_field [name=name] input`, run: "edit Pat New Name" },
        {
            content: "a new picture",
            trigger: `${MAIN} .o_tecbase_identity input[type=file]:not(:visible)`,
            async run({ inputFiles }) {
                await inputFiles(`${MAIN} .o_tecbase_identity input[type=file]`, [new File([Uint8Array.from(atob(PNG), (c) => c.charCodeAt(0))], "pat.png", { type: "image/png" })]);
                await waitUntil(() => document.querySelector(".o_tecbase_picture img")?.src.startsWith("data:image/png"), { timeout: 5000 });
            },
        },
        { content: "the language", trigger: `${MAIN} [name=lang] .o_select_menu_toggler`, run: "click" },
        { content: "British English", trigger: ".o_select_menu_item:contains(English (UK))", run: "click" },
        save,
        onPage("Profile"),
        { content: "the new name at the side", trigger: `${SIDE} h2:contains(Pat New Name)` },
        { content: "the language is stored", trigger: `${MAIN} [name=lang] input:value(English (UK))` },
        // A change that is not saved, and the other page
        { content: "a phone number", trigger: `${MAIN} [name=private_phone] input`, run: "edit +60 12-345 6789" },
        { content: "to the other page", trigger: `${SIDE} button:contains(Notifications)`, run: "click" },
        onPage("Notification settings"),
        { content: "and back to the Profile", trigger: `${SIDE} button:contains(Profile & appearance)`, run: "click" },
        { content: "the number is there", trigger: `${MAIN} [name=private_phone] input:value(+60 12-345 6789)` },
        // Appearance
        { content: "Dark", trigger: `${MAIN} .o_tecbase_looks [data-look=dark]`, run: "click", expectUnloadPage: true },
        onPage("Profile"),
        {
            content: "Dark is on after the reload",
            trigger: `${MAIN} [data-look=dark] input:checked:not(:visible)`,
            run() {
                const ground = getComputedStyle(document.querySelector(SIDE)).backgroundColor;
                if (ground !== "rgb(23, 33, 48)") {
                    throw new Error(`the page is not dark: ${ground}`);
                }
            },
        },
        ...back, // after each reload too
    ],
});

const inDialog = (content, selector, run = "click") => ({ content, trigger: `.modal ${selector}`, run });
const brandStep = (content, selector) => ({ content, trigger: `.modal ${selector}`, run: () => checkBrand(content) });

registry.category("web_tour.tours").add("tecbase_profile_security", {
    steps: () => [
        { trigger: ".o_tecbase_title_page:contains(Contacts)" },
        ...fromMenu("Profile"),
        onPage("Profile"),
        // Two-factor authentication
        { content: "Enable 2FA", trigger: `${MAIN} button[name=action_totp_enable_wizard]`, run: "click" },
        brandStep("Odoo asks for the password first", "[name=password] input"),
        inDialog("the password", "[name=password] input", "edit pat_profile"),
        inDialog("confirm", "button:contains(Confirm Password)"),
        brandStep("the 2FA dialog", "[name=code] input"),
        inDialog("the code", "[name=code] input", "edit 123456"),
        inDialog("enable", "button:contains(Enable Two-Factor Authentication)"),
        { content: "2FA is on", trigger: `${MAIN} button[name=action_totp_disable]` },
        // An API key
        { content: "Create API Key", trigger: `${MAIN} button[name=api_key_wizard]:contains(Create API Key)`, run: "click" },
        brandStep("the key's name", "[name=name] input"),
        inDialog("a name", "[name=name] input", "edit Tour key"),
        inDialog("make it", "button[name=make_key]"),
        brandStep("the key", "#rpc_key_card:contains(TECBASE_API_KEY)"),
        inDialog("done", "button:contains(Done)"),
        { content: "the key is on the page", trigger: `body:not(:has(.modal)) ${MAIN} [name=api_key_ids]:contains(Tour key)` },
        // The devices
        { content: "Log out from all devices", trigger: `${MAIN} button[name=action_revoke_all_devices]`, run: "click", expectUnloadPage: true },
        onPage("Profile"),
        // The password
        { content: "Change password", trigger: `${MAIN} button[name=preference_change_password]`, run: "click" },
        brandStep("the new password", "[name=new_password] input"),
        inDialog("type it", "[name=new_password] input", "edit a new password 1"),
        inDialog("once more", "[name=confirm_password] input", "edit a new password 1"),
        { ...inDialog("change it", "button[name=change_password]"), expectUnloadPage: true },
        { content: "Odoo asks for the new password: the login page", trigger: "input[name=login]" },
    ],
});

registry.category("web_tour.tours").add("tecbase_profile_plain", {
    steps: () => [
        { trigger: ".o_main_navbar" },
        ...fromMenu("Profile"),
        onPage("Profile"),
        {
            content: "their own account alone",
            trigger: `${SIDE} h2:contains(Plain Profile)`,
            run() {
                const links = queryAllTexts(`${SIDE} nav button`).join();
                if (links !== "Profile & appearance,Notifications") {
                    throw new Error(`the side shows ${links}`);
                }
            },
        },
    ],
});

/** The bar with Save after a change (run 8 D20): whole, over nothing at the page's end, also with the keyboard in the last field; Discard takes it away. */
async function checkBar(where, main) {
    if (document.querySelector(BAR)) {
        throw new Error(`${where}: the bar shows without a change`);
    }
    const channels = main.querySelector("select[name=channels]");
    const name = main.querySelector(".o_tecbase_field [name=name] input");
    if (channels) {
        channels.value = "no_notif";
        channels.dispatchEvent(new Event("change", { bubbles: true }));
    } else {
        name.value += "x";
        name.dispatchEvent(new InputEvent("input", { bubbles: true }));
    }
    await waitUntil(() => document.querySelector(BAR), { timeout: 3000 });
    await check(`${where}, the bar`, () => undefined);
    const last = [...main.querySelectorAll("input, select, button, textarea")].filter((el) => !el.closest(BAR) && el.checkVisibility()).at(-1);
    main.scrollTop = 0;
    last.focus();
    const bar = document.querySelector(BAR).getBoundingClientRect();
    const buttons = [...document.querySelectorAll(`${BAR} button`)].map((el) => el.getBoundingClientRect());
    if (bar.left < 0 || bar.right > window.innerWidth || bar.bottom > window.innerHeight || buttons.some(({ left, right }) => left < bar.left || right > bar.right)) {
        throw new Error(`${where}: the bar goes from ${bar.left} to ${bar.right}, and ends at ${bar.bottom}`);
    }
    if (last.getBoundingClientRect().bottom > bar.top) {
        throw new Error(`${where}: the bar covers the last field, which has the keyboard`);
    }
    main.scrollTop = main.scrollHeight;
    const end = Math.max(...[...main.querySelectorAll(".o_tecbase_section, .o_tecbase_row")].map((el) => el.getBoundingClientRect().bottom));
    if (end > bar.top) {
        throw new Error(`${where}: the page ends at ${end}, under the bar at ${bar.top}`);
    }
    if (name) { // run 8 F43: the message of a refused save leaves both buttons free
        name.value = "";
        name.dispatchEvent(new InputEvent("input", { bubbles: true }));
        document.querySelector(`${BAR} .btn-primary`).click();
        await waitUntil(() => document.querySelector(".o_notification"), { timeout: 3000 });
        await animationsEnd();
        const covered = [...document.querySelectorAll(`${BAR} button`)].filter((el) => {
            const { left, top, width, height } = el.getBoundingClientRect();
            return document.elementFromPoint(left + width / 2, top + height / 2)?.closest("button") !== el;
        });
        if (covered.length) {
            throw new Error(`${where}: the message covers ${covered.map((el) => el.innerText)}`);
        }
        document.querySelector(".o_notification_close").click();
    }
    document.querySelector(`${BAR} .o_form_button_cancel`).click();
    await waitUntil(() => !document.querySelector(BAR), { timeout: 3000 });
}

registry.category("web_tour.tours").add("tecbase_profile_screens", {
    steps: () => [
        { trigger: ".o_main_navbar" },
        // Run 8b T-14: the Overview last, opened from the head of the side (Account settings), as a user does
        ...[["profile", "Profile"], ["notifications", "Notification settings"], ["overview", "Overview"]].map(([page, title]) => ({
            content: title,
            trigger: ".o_main_navbar",
            timeout: 30000,
            async run() {
                const where = `${title} at ${window.innerWidth} in ${window.tecbaseScreen.mode}`;
                const { action } = odoo.__WOWL_DEBUG__.root.env.services;
                if (page === "overview") {
                    document.querySelector(`${SIDE} .o_tecbase_account_head`).click();
                } else {
                    await action.doAction(`tecbase_theme.action_${page}`);
                }
                await loggedWait("account page", () => document.querySelector(`${MAIN} .o_tecbase_section, ${MAIN} .o_tecbase_row, ${MAIN} .o_tecbase_account_card`), { timeout: 10000 });
                await check(where, () => (action.currentController.displayName === title ? undefined : action.currentController.displayName));
                checkTitle(where, "Account settings", title);
                noCut(where, MAIN);
                const [link, way] = ["[aria-current]", ".o_back_button"].map((selector) => document.querySelector(`${SIDE} ${selector}`).getBoundingClientRect()); // run 8 F35
                if (link.left < 0 || link.right > window.innerWidth || way.left < 0 || (window.innerWidth < 992 && way.right > link.left)) {
                    throw new Error(`${where}: the marked link of the side goes from ${link.left} to ${link.right}, the way back from ${way.left} to ${way.right}`);
                }
                if (window.innerWidth < 992) { // run 8 F40: no piece of the strip beside the arrow, as it opens and at its end
                    const strip = document.querySelector(SIDE);
                    const cut = [...strip.querySelectorAll("strong, nav button")].filter((el) => el.getBoundingClientRect().left < way.right && el.getBoundingClientRect().right > way.right);
                    if (cut.length) {
                        throw new Error(`${where}: the back arrow covers a part of ${cut.map((el) => el.innerText)}`);
                    }
                    strip.scrollLeft = strip.scrollWidth;
                    for (let x = 1; x < way.right; x += 2) {
                        if (!document.elementFromPoint(x, (way.top + way.bottom) / 2).closest(".o_back_button")) {
                            throw new Error(`${where}: the strip shows at ${x} px, left of the back arrow`);
                        }
                    }
                }
                const main = document.querySelector(MAIN);
                if (main.scrollWidth > main.clientWidth + 1) {
                    throw new Error(`${where}: the page is ${main.scrollWidth} px wide in ${main.clientWidth}`);
                }
                if (page !== "overview") { // the Overview has no field
                    await checkBar(where, main);
                }
            },
        })),
    ],
});
