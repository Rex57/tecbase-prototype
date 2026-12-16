import { expect, test } from "@odoo/hoot";
import { queryOne } from "@odoo/hoot-dom";
import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import { contains, defineModels, fields, models, mountView } from "@web/../tests/web_test_helpers";

// Run 8a T-3: a field has the prototype's line at rest, and Odoo's error colour on that line when it is empty or wrong.
class Partner extends models.Model {
    _name = "partner";
    name = fields.Char({ required: true });
    age = fields.Integer();
    note = fields.Char();
    _records = [{ id: 1, name: "Siti", age: 30, note: "x" }];
}
defineMailModels();
defineModels([Partner]);

const LINE = "rgb(226, 231, 238)"; // #e2e7ee
const ERROR = "rgb(220, 53, 69)"; // Odoo's $danger
const line = (name) => getComputedStyle(queryOne(`.o_field_widget[name=${name}] input`)).borderBottomColor;

test("a required empty field and a wrong one show the error colour on their line", async () => {
    await mountView({
        type: "form",
        resModel: "partner",
        resId: 1,
        arch: `<form><sheet><group><field name="name"/><field name="age"/><field name="note"/></group></sheet></form>`,
    });
    expect(["name", "age", "note"].map(line)).toEqual([LINE, LINE, LINE]);
    await contains("[name=name] input").edit("");
    await contains(".o_form_button_save").click();
    expect("[name=name]").toHaveClass("o_field_invalid");
    expect(["name", "age", "note"].map(line)).toEqual([ERROR, LINE, LINE]);
    await contains("[name=age] input").edit("abc");
    await contains("[name=note] input").click(); // the mouse and the focus leave the wrong field
    expect("[name=age]").toHaveClass("o_field_invalid");
    expect(["name", "age"].map(line)).toEqual([ERROR, ERROR]);
});
