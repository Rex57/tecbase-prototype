import { registry } from "@web/core/registry";

// Run 4 D19: in the pop-up's 380 px side chatter, the Followers button sits on the row of the other chatter buttons.
registry.category("web_tour.tours").add("tecbase_chatter_row", {
    steps: () => [
        { content: "a lead of the pipeline", trigger: ".o_kanban_record:contains(Row Lead)", run: "click" },
        {
            content: "Followers on the row of Send message",
            trigger: ".o_tecbase_popup .o-mail-Form-chatter.o-aside .o-mail-Followers-button",
            run() {
                const top = (selector) => document.querySelector(`.o_tecbase_popup .o-mail-Chatter-topbar ${selector}`).getBoundingClientRect().top;
                const [send, followers] = [top(".o-mail-Chatter-sendMessage"), top(".o-mail-Followers-button")];
                if (Math.abs(send - followers) > 1) {
                    throw new Error(`Followers at ${followers} px, Send message at ${send} px: not one row`);
                }
                const topbar = document.querySelector(".o_tecbase_popup .o-mail-Chatter-topbar");
                if (topbar.scrollWidth > topbar.clientWidth) {
                    throw new Error(`the button row is cut: ${topbar.scrollWidth} px in ${topbar.clientWidth} px`);
                }
            },
        },
    ],
});
