import { expect, test } from "@odoo/hoot";
import { queryOne } from "@odoo/hoot-dom";
import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import { mountWithCleanup } from "@web/../tests/web_test_helpers";
import { BadgeTag } from "@web/core/tags_list/badge_tag";

defineMailModels();

// Run 8a D7. The same two tags in Dark: the value table (tecbase/static/tests/prototype_values.js).
const colours = () => {
    const { backgroundColor, color } = getComputedStyle(queryOne(".o_tag"));
    return [backgroundColor, color];
};

test("a red tag stays red", async () => {
    await mountWithCleanup(BadgeTag, { props: { text: "Urgent", color: 1 } });
    expect(colours()).toEqual(["rgb(254, 219, 213)", "rgb(107, 31, 21)"]);
});

test("a tag without a colour is the grey chip", async () => {
    await mountWithCleanup(BadgeTag, { props: { text: "Retail", color: 0 } });
    expect(colours()).toEqual(["rgb(240, 243, 246)", "rgb(19, 22, 27)"]);
});
