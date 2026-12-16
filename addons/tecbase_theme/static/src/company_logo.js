import { patch } from "@web/core/utils/patch";
import { ImageField } from "@web/views/fields/image/image_field";

// A company's picture is a logo: it keeps its corners (run 8a F15); a person's is round. The contact's form, list and cards know which it is.
patch(ImageField.prototype, {
    get imgClass() {
        const { record, name } = this.props;
        const logo = record.resModel === "res.partner" && name !== "parent_id" && record.data.is_company;
        return super.imgClass + (logo ? " o_tecbase_logo" : "");
    },
});
